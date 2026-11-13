"""ESO ten-layer LMMSE with the main Shack-Hartmann sampling as a parameter (8x8, 16x16, 32x32 lenslets).

Donor Python -B, one BLAS thread per process, no random draws apart from the stored sounding directions.

Question: how does the 500 ms forecast gain of the helper telescopes change when the main WFS is refined?
The model is the one of vk_layers.py (independent von Karman layers, per-mode OU lifetimes, exact mean-gradient
lenslet rows, population LMMSE, matched estimator). Only the main WFS changes:
  * `experiments/fixed_sector_pilot.json` is read, never edited. An overridden copy of the profile sets
    main_lenslets_across = N and main_pupil_samples = 8 N + 1 (65 -> 129 -> 257, eight pupil samples per lenslet).
  * Valid lenslets come from the donor geometry with the pilot's min_lenslet_fill_fraction.
  * Slope noise is the pilot rule, fixed_sector_pilot.instrument(profile, True): a fixed photon flux density, so
    the electrons per lenslet scale with its area and the slope noise grows as N.
History ages, helpers, target regions, piston removal and the gain metric are unchanged, and the main WFS keeps
the full ten-age history at every sampling (no thinning).

The algebra is identical to vk_layers.layer_blocks + vk_layers.evaluate for a matched estimator; the assembly is
reorganised so that 32x32 (16,080 main rows) fits in memory and time:
  * a main-main block depends on the two ages only through their difference, so each of the 40 distinct age
    differences is assembled once (instead of 55 age pairs) and summed over layers before the full matrix is built;
  * lenslets whose square lies inside the pupil are translated copies of one template, so their mutual covariances
    depend only on the slope axes and the lattice offset: they are evaluated once per offset and copied. Lenslets
    clipped by the pupil edge are evaluated row by row. `--direct` switches the shortcut off;
  * lenslet weights are applied as a sparse matrix, and the radial-table index is computed in closed form and
    corrected to the exact searchsorted cell, so the interpolation is the one of vk_fourier_lmmse.Lookup;
  * the main-only Cholesky factor is reused for every helper set through the Schur complement
    (explained variance = |L^-1 D_m|^2 + R^T S^-1 R), instead of one factorisation per helper set.
`--selfcheck` (pilot sampling only) compares the assembled blocks and the scores of one case with
vk_layers.layer_blocks / vk_layers.evaluate, and the aligned frozen result with the stored vk_layers.json.

Wind-direction cases: `aligned` (every layer moves with the ground wind) and the first `--draws` draws of the
`sounding_ground_north` ensemble of vk_wind_draws.py (upper-layer directions of one Antofagasta sounding, ground
wind from the north). One worker process handles one wind case.
"""
import argparse
import copy
import hashlib
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[name] = '1'

import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve, cholesky, solve_triangular
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vk_fourier_lmmse as base
import vk_layers as vl
from vk_layers import AGES, EXPOSURE, LAGS, LEAD, L0_PHASE, REGIONS, Radial, cc, instrument, lag_key
from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry

TAUS = [8., 32., math.inf]
TAU_KEYS = ['8', '32', 'frozen']
SETS = ['65m_common', '65m_steered', '20.2m_common']
N_THETA = 16
PILOT_LENSLETS, PILOT_NODES, PILOT_PANELS = 8, 6, 10
SAMPLES_PER_LENSLET = 8
LOOKUP_ELEMENTS = 50_000


def main_profile(lenslets):
    """Overridden copy of the pilot profile; the JSON file and vk_fourier_lmmse.profile stay untouched."""
    prof = copy.deepcopy(base.profile)
    prof['main_lenslets_across'] = lenslets
    prof['main_pupil_samples'] = SAMPLES_PER_LENSLET * lenslets + 1
    if lenslets == base.profile['main_lenslets_across']:
        assert prof == base.profile
    return prof


def main_operator(prof, n_nodes):
    """vk_fourier_lmmse.main_operator for an arbitrary profile; weights are returned sparse."""
    geometry = build_shack_hartmann_geometry(
        telescope_diameter_m=prof['main_aperture_m'], pupil_shape=(prof['main_pupil_samples'],) * 2,
        n_lenslets_across=prof['main_lenslets_across'], min_fill_fraction=prof['min_lenslet_fill_fraction'])
    pitch = prof['main_aperture_m'] / prof['main_lenslets_across']
    centres = np.asarray(geometry.subaperture_centers_m)
    points, data, indices, indptr = [], [], [], [0]
    count = 0
    for cx, cy in centres:
        x0, x1, y0, y1 = cx - pitch / 2, cx + pitch / 2, cy - pitch / 2, cy + pitch / 2
        u, w, wt = base.chord_operator(x0, x1, y0, y1, n_nodes)      # x-slope: u = x, w = y
        rows = [(np.column_stack((u, w)), wt)]
        u, w, wt = base.chord_operator(y0, y1, x0, x1, n_nodes)      # y-slope: u = y, w = x
        rows.append((np.column_stack((w, u)), wt))
        for pts, wt in rows:
            points.append(pts)
            data.append(wt)
            indices.append(np.arange(count, count + len(pts)))
            count += len(pts)
            indptr.append(count)
    W = sparse.csr_matrix((np.concatenate(data), np.concatenate(indices), indptr), shape=(len(points), count))
    sigma = instrument(prof, True)[2]
    assert len(sigma) == W.shape[0]
    return np.concatenate(points), W, sigma, geometry.geometry_hash, lattice(prof, centres, points, data)


def lattice(prof, centres, points, weights):
    """Translation structure of the main rows. A lenslet whose square lies inside the pupil is 'interior': its two
    rows are translated copies of one template, so a covariance between two interior rows depends only on the
    slope axes and on the lattice offset of the lenslets. The other lenslets ('edge') are clipped by the pupil."""
    n = prof['main_lenslets_across']
    pitch = prof['main_aperture_m'] / n
    cell = np.rint(centres / pitch + (n - 1) / 2).astype(int)
    assert np.abs(centres - (cell - (n - 1) / 2) * pitch).max() < 1e-9
    corner = np.abs(centres) + pitch / 2
    interior = np.hypot(corner[:, 0], corner[:, 1]) < base.RADIUS - 1e-9
    first = int(np.argmax(interior))
    template = [points[2 * first + s] - centres[first] for s in (0, 1)]
    template_w = [weights[2 * first + s] for s in (0, 1)]
    for l in np.nonzero(interior)[0]:
        for s in (0, 1):
            assert points[2 * l + s].shape == template[s].shape
            assert np.abs(points[2 * l + s] - centres[l] - template[s]).max() < 1e-9
            assert np.abs(weights[2 * l + s] - template_w[s]).max() < 1e-9 * np.abs(template_w[s]).max()
    row_interior = np.repeat(interior, 2)
    start = np.cumsum([0] + [len(p) for p in points])
    point_interior = np.concatenate([np.full(len(p), row_interior[i]) for i, p in enumerate(points)])
    return {'n': n, 'pitch': pitch, 'template': template, 'template_w': template_w,
            'I': np.nonzero(row_interior)[0], 'E': np.nonzero(~row_interior)[0],
            'PI': np.nonzero(point_interior)[0], 'PE': np.nonzero(~point_interior)[0],
            'cell': np.repeat(cell, 2, axis=0), 'axis': np.tile([0, 1], len(centres)),
            'interior_lenslets': int(interior.sum()), 'edge_lenslets': int((~interior).sum()), 'row_start': start}


class FastLookup:
    """Same cell and same float32 fraction as vk_fourier_lmmse.Lookup (bit-identical values), without the binary
    search: every boundary of the radial grid is a multiple of 2 mm, so a 2 mm cell map gives the grid cell up to
    one step, and the two comparisons below settle it exactly."""

    def __init__(self, r):
        self.r = r
        self.step = np.diff(r)
        self.last = len(r) - 2
        fine = np.arange(int(r[-1] * 500) + 2) / 500.
        self.cellmap = np.clip(np.searchsorted(r, fine, side='right') - 1, 0, self.last).astype(np.intp)

    def __call__(self, d, tables, slopes, out):
        """d: distances (any 2-D shape); tables, slopes: one 1-D array per model; out[m] receives d's shape."""
        x = d.ravel()
        idx = self.cellmap.take((x * 500.).astype(np.intp))
        idx -= x < self.r.take(idx)
        idx += x >= self.r.take(idx + 1)
        np.clip(idx, 0, self.last, out=idx)
        frac = ((x - self.r.take(idx)) / self.step.take(idx)).astype(np.float32)
        for m in range(len(tables)):
            out[m] = (tables[m].take(idx) + frac * slopes[m].take(idx)).reshape(d.shape)


def right_weights(block, W):
    """block @ W.T for a sparse W. Every operator here gives each boundary point to exactly one row, in order, so
    the product is a weighted sum over consecutive columns."""
    if W.nnz == W.shape[1] and np.array_equal(W.indices, np.arange(W.nnz)) and np.all(np.diff(W.indptr) > 0):
        return np.add.reduceat(block * W.data, W.indptr[:-1], axis=1)
    return (W @ block.T).T


def weighted_cov(lookup, A, WA, B, WB, tables, slopes):
    """WA @ cov(A, B) @ WB.T for every model; returns (n_models, rows_A, rows_B). WA, WB sparse CSR or None.
    Distances are processed in cache-sized pieces (large temporaries cost more in page faults than in arithmetic)."""
    n_models = len(tables)
    nb = B.shape[0] if WB is None else WB.shape[0]
    half = np.empty((n_models, A.shape[0], nb))
    piece = max(1, LOOKUP_ELEMENTS // B.shape[0])
    values = np.empty((n_models, min(piece, A.shape[0]), B.shape[0]))
    for lo in range(0, A.shape[0], piece):
        hi = min(A.shape[0], lo + piece)
        lookup(cdist(A[lo:hi], B), tables, slopes, values[:, :hi - lo])
        for m in range(n_models):
            half[m, lo:hi] = values[m, :hi - lo] if WB is None else right_weights(values[m, :hi - lo], WB)
    if WA is None:
        return half
    return np.stack([WA @ half[m] for m in range(n_models)])


def build_case(setup, layers, unit, r_grid, direct=False):
    """Summed signal covariances of all layers for one wind case.
    Returns the main-main blocks per age difference, the main-target cross term, and the helper blocks.
    direct=True evaluates every main-main entry by quadrature; the default uses the lattice structure for
    interior lenslets, which is the same sum up to rounding."""
    Pm, Wm = setup['Pm'], setup['Wm']
    ring, Wh1 = vl.helper_ring(N_THETA)
    Xp, _, _ = vl.targets(setup['spec'])
    lookup = FastLookup(r_grid)
    lag_index = {lag: i for i, lag in enumerate(LAGS)}
    nM, nm, nA = unit.shape[0], Wm.shape[0], len(AGES)
    diffs = sorted({lag_key(AGES[j] - AGES[i]) for i in range(nA) for j in range(i, nA)})
    lat = setup['lattice']
    if direct:
        MMd = {d: np.zeros((nM, nm, nm)) for d in diffs}
    else:
        N = lat['n']
        I, E, PI, PE = lat['I'], lat['E'], lat['PI'], lat['PE']
        WE, WI = Wm[E][:, PE].tocsr(), Wm[I][:, PI].tocsr()
        k = np.arange(-(N - 1), N)
        offsets = lat['pitch'] * np.stack(np.meshgrid(k, k, indexing='ij'), axis=-1).reshape(-1, 2)
        t_pts = np.concatenate(lat['template'])
        n0 = len(lat['template'][0])
        t_w = sparse.csr_matrix(np.block([[lat['template_w'][0][None], np.zeros((1, len(t_pts) - n0))],
                                          [np.zeros((1, n0)), lat['template_w'][1][None]]]))
        a_pts = [(offsets[:, None, :] + lat['template'][s][None]).reshape(-1, 2) for s in (0, 1)]
        a_w = [sparse.kron(sparse.identity(len(offsets)), lat['template_w'][s][None], format='csr') for s in (0, 1)]
        # K[m, axis of the row, axis of the column, offset x, offset y]; edge rows against all rows; interior against edge
        MMd = {d: {'K': np.zeros((nM, 2, 2, 2 * N - 1, 2 * N - 1)), 'EA': np.zeros((nM, len(E), nm)),
                   'IE': np.zeros((nM, len(I), len(E)))} for d in diffs}
    MX = np.zeros((nM, nA * nm, len(Xp)))
    helpers = vl.helper_sets(SETS)
    H = {name: {'HM': np.zeros((nM, nA * 2 * len(c), nA * nm)), 'HH': np.zeros((nM, nA * 2 * len(c), nA * 2 * len(c))),
                'HX': np.zeros((nM, nA * 2 * len(c), len(Xp)))} for name, (c, _) in helpers.items()}
    for alt, vx, vy, fraction in layers:
        v = np.array([vx, vy])
        tables = unit * fraction                                                   # (n_models, n_lags, n_r)
        slopes = np.diff(tables, axis=2)
        tables = [[np.ascontiguousarray(tables[m, li]) for m in range(nM)] for li in range(len(LAGS))]
        slopes = [[np.ascontiguousarray(slopes[m, li]) for m in range(nM)] for li in range(len(LAGS))]
        X = Xp - v * LEAD
        times = [-(a + EXPOSURE / 2) for a in AGES]
        for d in diffs:
            li = lag_index[lag_key(abs(d))]
            # rows at age a, columns at age a + d: a point observed at age a sits at P + v * a in the layer frame,
            # so the separation is P_i - P_j - v * d
            if direct:
                MMd[d] += weighted_cov(lookup, Pm - v * d, Wm, Pm, Wm, tables[li], slopes[li])
                continue
            for s in (0, 1):
                MMd[d]['K'][:, s] += weighted_cov(lookup, a_pts[s] - v * d, a_w[s], t_pts, t_w, tables[li], slopes[li]
                                                  ).reshape(nM, 2 * N - 1, 2 * N - 1, 2).transpose(0, 3, 1, 2)
            if len(E):
                MMd[d]['EA'] += weighted_cov(lookup, Pm[PE] - v * d, WE, Pm, Wm, tables[li], slopes[li])
                MMd[d]['IE'] += weighted_cov(lookup, Pm[PI] - v * d, WI, Pm[PE], WE, tables[li], slopes[li])
        for i, a in enumerate(AGES):
            li = lag_index[lag_key(a + LEAD)]
            MX[:, i * nm:(i + 1) * nm] += weighted_cov(lookup, Pm - v * times[i], Wm, X, None, tables[li], slopes[li])
        for name, (centres, thetas) in helpers.items():
            Ph = (centres[:, None, :] + alt * thetas[:, None, :] + ring[None]).reshape(-1, 2)
            Wh = sparse.csr_matrix(np.kron(np.eye(len(centres)), Wh1))
            nh = Wh.shape[0]
            blocks = H[name]
            for i, a in enumerate(AGES):
                Pi = Ph - v * times[i]
                for j, b in enumerate(AGES):
                    li = lag_index[lag_key(abs(a - b))]
                    blocks['HM'][:, i * nh:(i + 1) * nh, j * nm:(j + 1) * nm] += weighted_cov(
                        lookup, Pi, Wh, Pm - v * times[j], Wm, tables[li], slopes[li])
                    if j >= i:
                        blk = weighted_cov(lookup, Pi, Wh, Ph - v * times[j], Wh, tables[li], slopes[li])
                        blocks['HH'][:, i * nh:(i + 1) * nh, j * nh:(j + 1) * nh] += blk
                        if j > i:
                            blocks['HH'][:, j * nh:(j + 1) * nh, i * nh:(i + 1) * nh] += blk.transpose(0, 2, 1)
                li = lag_index[lag_key(a + LEAD)]
                blocks['HX'][:, i * nh:(i + 1) * nh] += weighted_cov(lookup, Pi, Wh, X, None, tables[li], slopes[li])
    return MMd, MX, H


def main_block(setup, block, m):
    """(rows at age a) x (rows at age a + d) main-main block of model m."""
    if isinstance(block, np.ndarray):
        return block[m]
    lat = setup['lattice']
    I, E, cell, axis, N = lat['I'], lat['E'], lat['cell'], lat['axis'], lat['n']
    nm = len(I) + len(E)
    out = np.empty((nm, nm))
    out[np.ix_(I, I)] = block['K'][m][axis[I][:, None], axis[I][None, :],
                                      cell[I, 0][:, None] - cell[I, 0][None, :] + N - 1,
                                      cell[I, 1][:, None] - cell[I, 1][None, :] + N - 1]
    out[E] = block['EA'][m]
    out[np.ix_(I, E)] = block['IE'][m]
    return out


def full_main(setup, MMd, m, order='F'):
    nA = len(AGES)
    nm = setup['Wm'].shape[0]
    C = np.empty((nA * nm, nA * nm), order=order)
    for d in MMd:
        blk = main_block(setup, MMd[d], m)
        for i in range(nA):
            for j in range(i, nA):
                if lag_key(AGES[j] - AGES[i]) == d:
                    C[i * nm:(i + 1) * nm, j * nm:(j + 1) * nm] = blk
                    if j > i:
                        C[j * nm:(j + 1) * nm, i * nm:(i + 1) * nm] = blk.T
    return C


def score(setup, MMd, MX, H, m, ref):
    """Matched-estimator population scores for model m. Same quantities as vk_layers.evaluate(spec, b, b, ref)."""
    _, cols, wts = vl.targets(setup['spec'])
    nA = len(AGES)
    sh = float(instrument(base.profile, False)[2][0])

    def centred(cross):
        return cross - (cross[:, cols['whole']] @ wts['whole'])[:, None]

    C = full_main(setup, MMd, m)
    C[np.diag_indices_from(C)] += np.tile(setup['sm'], nA) ** 2
    L = cholesky(C, lower=True, overwrite_a=True, check_finite=False)
    del C
    G = solve_triangular(L, centred(MX[m]), lower=True, check_finite=False)
    main_cols = (G ** 2).sum(0)
    main = {reg: float(main_cols[cols[reg]] @ wts[reg]) for reg in REGIONS}
    out = {'main_only': {reg: {'reference_rms_nm': math.sqrt(ref[reg]), 'main_skill': main[reg] / ref[reg],
                               'main_residual_rms_nm': math.sqrt(ref[reg] - main[reg])} for reg in REGIONS}}
    for name in SETS:
        blocks = H[name]
        B = solve_triangular(L, blocks['HM'][m].T, lower=True, check_finite=False)
        S = blocks['HH'][m] + sh ** 2 * np.eye(B.shape[1]) - B.T @ B
        R = centred(blocks['HX'][m]) - B.T @ G
        extra_cols = (R * cho_solve(cho_factor(S, lower=True), R)).sum(0)
        out[name] = {}
        for reg in REGIONS:
            extra = float(extra_cols[cols[reg]] @ wts[reg])
            out[name][reg] = {'gain_over_main_percent': 100 * extra / (ref[reg] - main[reg]),
                              'augmented_residual_rms_nm': math.sqrt(ref[reg] - main[reg] - extra)}
    return out


_SETUP = {}


def get_setup(lenslets, n_nodes, panels, entry_shift):
    key = (lenslets, n_nodes, panels, entry_shift)
    if key not in _SETUP:
        Pm, Wm, sm, geometry_hash, lat = main_operator(main_profile(lenslets), n_nodes)
        _SETUP[key] = {'Pm': Pm, 'Wm': Wm, 'sm': sm, 'geometry_hash': geometry_hash, 'lattice': lat,
                       'spec': {'n_nodes': n_nodes, 'n_theta': N_THETA, 'panels': panels, 'sets': SETS, 'entry_shift': entry_shift}}
    return _SETUP[key]


def case_task(args):
    tag, config, layers, unit, r_grid, ref, direct = args
    t0 = time.time()
    setup = get_setup(*config)
    MMd, MX, H = build_case(setup, layers, unit, r_grid, direct)
    t_build = time.time() - t0
    result = {}
    for m, key in enumerate(TAU_KEYS):
        result[key] = score(setup, MMd, MX, H, m, ref)
    info = {'build_s': t_build, 'score_s': time.time() - t0 - t_build,
            'worker_peak_rss_mb': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024}
    return tag, result, info


def selfcheck(config, layers, unit, r_grid, ref):
    """Pilot sampling only: this script's assembly and scoring against vk_layers on a reduced scene
    (ground layer plus the 5 km layer of the aligned case, frozen and tau_L0 = 8 s)."""
    setup = get_setup(*config)
    Pm_old, Wm_old, sm_old = base.main_operator(config[1])
    operator_diff = float(max(np.abs(setup['Pm'] - Pm_old).max(), np.abs(setup['Wm'].toarray() - Wm_old).max(),
                              np.abs(setup['sm'] - sm_old).max()))
    pick_layers = [layers[0], layers[4]]
    sub = unit[[0, 2]]
    MMd, MX, H = build_case(setup, pick_layers, sub, r_grid)
    MMd_direct = build_case(setup, pick_layers, sub, r_grid, direct=True)[0]
    old = [vl.layer_blocks(setup['spec'], l[:3], r_grid, sub * l[3]) for l in pick_layers]
    worst, gain_diff = 0., 0.
    for m in range(2):
        b = vl.combine([vl.pick(o, m) for o in old])
        scale = np.abs(b['MM']).max()
        worst = max(worst, np.abs(full_main(setup, MMd, m) - b['MM']).max() / scale, np.abs(MX[m] - b['MX']).max() / scale,
                    np.abs(full_main(setup, MMd_direct, m) - b['MM']).max() / scale)
        for name in SETS:
            worst = max(worst, *(np.abs(H[name][k][m] - b['sets'][name][k]).max() / scale for k in ('HM', 'HH', 'HX')))
        res_old = vl.evaluate(setup['spec'], b, b, ref)
        res_new = score(setup, MMd, MX, H, m, ref)
        for name in SETS:
            for reg in REGIONS:
                gain_diff = max(gain_diff, abs(res_new[name][reg]['gain_over_main_percent'] - res_old[name][reg]['gain_over_main_percent']))
    return {'scene': 'ground layer + 5 km layer, aligned, models tau_L0 = 8 s and frozen; main-main blocks from the '
                     'lattice assembly and from the direct assembly',
            'operator_max_abs_difference': operator_diff,
            'block_max_abs_difference_over_max_covariance': float(worst),
            'gain_max_abs_difference_pp_vs_vk_layers_evaluate': float(gain_diff)}


def run():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', type=Path, help='New JSON file (existing files are protected)')
    parser.add_argument('--lenslets', type=int, required=True, help='main lenslets across the 39 m pupil')
    parser.add_argument('--nodes', type=int, required=True, help='Gauss-Legendre chord nodes per lenslet panel')
    parser.add_argument('--panels', type=int, default=PILOT_PANELS, help='target quadrature panels')
    parser.add_argument('--draws', type=int, default=4, help='draws of sounding_ground_north (0: aligned only)')
    parser.add_argument('--no-aligned', action='store_true', help='skip the aligned case')
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--direct', action='store_true',
                        help='evaluate every main-main covariance by quadrature (no lattice shortcut), for checking')
    parser.add_argument('--selfcheck', action='store_true', help='pilot sampling: compare with vk_layers before the runs')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    pilot_run = (args.lenslets, args.nodes, args.panels) == (PILOT_LENSLETS, PILOT_NODES, PILOT_PANELS)
    if args.selfcheck and not pilot_run:
        parser.error('--selfcheck needs the pilot sampling and quadrature (8 lenslets, 6 nodes, 10 panels)')

    donor = Path(cc.shwfs_ao.__file__).resolve().parents[2]
    revision = subprocess.check_output(['git', '-C', donor, 'rev-parse', 'HEAD'], text=True).strip()
    assert revision == base.profile['donor_commit']
    assert not subprocess.check_output(['git', '-C', donor, 'status', '--porcelain', '--', 'src/shwfs_ao'])
    from shwfs_ao.io.turbulence_profiles import eso_elt_turbulence_profile

    t0 = time.time()
    prof = eso_elt_turbulence_profile(wind_directions_deg=[90.] * 10)
    assert prof.r0_m == 0.13 and prof.outer_scale_m == L0_PHASE
    eso = prof.layers
    ground_speed = eso[0].wind_speed_m_per_s
    config = (args.lenslets, args.nodes, args.panels, ground_speed * LEAD)
    setup = get_setup(*config)
    main_prof = main_profile(args.lenslets)
    print(f'main WFS {args.lenslets}x{args.lenslets}: {setup["Wm"].shape[0] // 2} valid lenslets '
          f'({setup["lattice"]["interior_lenslets"]} interior), '
          f'{setup["Wm"].shape[0] * len(AGES)} main rows, {len(setup["Pm"])} boundary points ({time.time() - t0:.0f}s)', flush=True)

    radial = Radial(8., 5e-4, rmax=340.)
    f = radial.f
    unit = np.array([vl.tables(radial, prof.r0_m, L0_PHASE, vl.lifetime(f, tau, L0_PHASE, closure='local')) for tau in TAUS])
    ref = vl.reference(setup['spec'], radial.r, unit[-1, LAGS.index(0.)])

    cases, directions = {}, {}
    if not args.no_aligned:
        cases['aligned'] = [(l.altitude_m, *l.wind_m_per_s, l.cn2_fraction) for l in eso]
        directions['aligned'] = [90.] * 10
    winds = json.loads((HERE / 'igra_winds.json').read_text())
    met = np.array(winds['draws']['from_deg'])[:args.draws]
    assert len(met) == args.draws
    for d in range(args.draws):
        layers = [(0., 0., ground_speed, eso[0].cn2_fraction)]
        for k in range(1, 10):
            a = math.radians(90. - met[d, k - 1])       # same convention as vk_wind_draws.py, sounding_ground_north
            s = eso[k].wind_speed_m_per_s
            layers.append((eso[k].altitude_m, s * math.cos(a), s * math.sin(a), eso[k].cn2_fraction))
        cases[f'sounding_ground_north|{d}'] = layers
        directions[f'sounding_ground_north|{d}'] = [90.] + np.mod(90. - met[d], 360).round(1).tolist()
    span = max(np.hypot(l[1], l[2]) for layers in cases.values() for l in layers) * (max(AGES) + LEAD + EXPOSURE) + 2 * 65.5 + 39.
    assert span < radial.r[-1], span

    check = None
    if args.selfcheck:
        check = selfcheck(config, cases['aligned'], unit, radial.r, ref)
        print('selfcheck', check, flush=True)

    jobs = [(tag, config, layers, unit, radial.r, ref, args.direct) for tag, layers in cases.items()]
    print(f'{len(jobs)} wind cases, tables ready ({time.time() - t0:.0f}s)', flush=True)
    results, timing = {}, {}
    with mp.get_context('spawn').Pool(min(args.workers, len(jobs)), maxtasksperchild=1) as pool:
        for tag, result, info in pool.imap_unordered(case_task, jobs, chunksize=1):
            results[tag], timing[tag] = result, info
            g = result['frozen']
            print(f'  {tag}: frozen entry gain 65m {g["65m_common"]["physical_entry"]["gain_over_main_percent"]:.2f}%, '
                  f'steered {g["65m_steered"]["physical_entry"]["gain_over_main_percent"]:.2f}%, '
                  f'20.2m {g["20.2m_common"]["physical_entry"]["gain_over_main_percent"]:.2f}%; main residual '
                  f'{g["main_only"]["physical_entry"]["main_residual_rms_nm"]:.0f} nm; build {info["build_s"]:.0f}s score '
                  f'{info["score_s"]:.0f}s rss {info["worker_peak_rss_mb"]:.0f} MB ({time.time() - t0:.0f}s)', flush=True)

    draws = [results[f'sounding_ground_north|{d}'] for d in range(args.draws)]

    def stats(values):
        v = np.array(values)
        return {'median': float(np.median(v)), 'mean': float(v.mean()), 'min': float(v.min()), 'max': float(v.max())}

    summary = None
    if draws:
        summary = {key: {**{name: {reg: {'gain_over_main_percent': stats([d[key][name][reg]['gain_over_main_percent'] for d in draws]),
                                         'augmented_residual_rms_nm': stats([d[key][name][reg]['augmented_residual_rms_nm'] for d in draws])}
                                   for reg in REGIONS} for name in SETS},
                         'main_only': {reg: {q: stats([d[key]['main_only'][reg][q] for d in draws])
                                             for q in ('main_skill', 'main_residual_rms_nm')} for reg in REGIONS}}
                   for key in TAU_KEYS}

    reproduction = None
    if pilot_run and 'aligned' in results:
        stored = json.loads((HERE / 'vk_layers.json').read_text())['eso_ten_layer']['scenarios']['aligned']['all_layers_same_tau']
        reproduction = {'reference': 'vk_layers.json, eso_ten_layer / scenarios / aligned / all_layers_same_tau', 'rows': {}}
        worst = 0.
        for key in TAU_KEYS:
            for name in SETS:
                for reg in REGIONS:
                    old, new = stored[key][name][reg], results['aligned'][key]
                    row = {'gain_stored': old['gain_over_main_percent'], 'gain_this_script': new[name][reg]['gain_over_main_percent'],
                           'main_skill_stored': old['main_skill'], 'main_skill_this_script': new['main_only'][reg]['main_skill']}
                    worst = max(worst, abs(row['gain_stored'] - row['gain_this_script']),
                                abs(row['main_skill_stored'] - row['main_skill_this_script']))
                    reproduction['rows'][f'{key},{name},{reg}'] = row
        reproduction['max_abs_difference'] = worst
        if draws:
            stored_draws = json.loads((HERE / 'vk_wind_draws.json').read_text())['per_draw']['sounding_ground_north']
            reproduction['max_abs_gain_difference_pp_vs_vk_wind_draws_json'] = max(
                abs(stored_draws[d][key][name][reg] - draws[d][key][name][reg]['gain_over_main_percent'])
                for d in range(args.draws) for key in TAU_KEYS for name in SETS for reg in REGIONS)
        print(f'reproduction of stored 8x8 results: max abs difference {worst:.2e}', flush=True)
        assert worst < 1e-6, worst

    sm = setup['sm']
    sources = [Path(__file__).resolve(), HERE / 'vk_layers.py', HERE / 'vk_fourier_lmmse.py', Path(cc.__file__).resolve(),
               cc.PROFILE, cc.ROOT / 'experiments/fixed_sector_pilot.py', HERE / 'igra_winds.json']
    output = {
        'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
                     'executable': sys.executable, 'optics_donor': str(donor), 'donor_commit': revision,
                     'platform': platform.platform(), 'cpu_count': os.cpu_count()},
        'source_sha256': {str(p.relative_to(cc.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        'random_draws': 'none; wind directions are the stored sounding draws of igra_winds.json',
        'native_threads_per_process': 1, 'workers': min(args.workers, len(jobs)),
        'runtime_s': time.time() - t0,
        'peak_rss_mb': {'parent': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,
                        'largest_worker': max(t['worker_peak_rss_mb'] for t in timing.values())},
        'main_wfs': {'lenslets_across': args.lenslets, 'pupil_samples': main_prof['main_pupil_samples'],
                     'lenslet_pitch_m': main_prof['main_aperture_m'] / args.lenslets,
                     'min_lenslet_fill_fraction': main_prof['min_lenslet_fill_fraction'],
                     'valid_lenslets': int(len(sm) // 2), 'interior_lenslets': setup['lattice']['interior_lenslets'],
                     'edge_lenslets': setup['lattice']['edge_lenslets'], 'rows_per_age': int(len(sm)), 'main_rows': int(len(sm) * len(AGES)),
                     'geometry_hash': setup['geometry_hash'],
                     'slope_noise_rms_nm_per_m_range': [float(sm.min()), float(sm.max())],
                     'noise_rule': 'fixed_sector_pilot.instrument(profile copy, True): fixed photon flux density, '
                                   'electrons per lenslet proportional to its illuminated area',
                     'profile_override': {'main_lenslets_across': args.lenslets, 'main_pupil_samples': main_prof['main_pupil_samples']}},
        'helper_noise_rms_nm_per_m': float(instrument(base.profile, False)[2][0]),
        'quadrature': {'main_chord_nodes_per_panel': args.nodes, 'main_boundary_points': int(len(setup['Pm'])),
                       'main_main_assembly': 'direct' if args.direct else 'lattice for interior lenslets, direct for edge lenslets',
                       'helper_boundary_points': N_THETA, 'target_panels': args.panels,
                       'target_points': int(len(vl.targets(setup['spec'])[0])),
                       'radial_table': {'fmax_cycles_per_m': 8., 'df_cycles_per_m': 5e-4, 'rmax_m': float(radial.r[-1])}},
        'ages_s': AGES, 'main_history': 'full: the main WFS and the helpers share all ten ages', 'lead_s': LEAD,
        'profile': 'donor eso_elt_drm_ten_layer; published fractions, heights and speeds; r0 = 0.13 m, L0 = 25 m',
        'layers': [{'altitude_m': l.altitude_m, 'cn2_fraction': l.cn2_fraction, 'wind_speed_mps': l.wind_speed_m_per_s} for l in eso],
        'lifetime': 'all layers share tau_L0; local closure, capped, velocity outer scale 25 m', 'tau_L0_s': [8., 32., None],
        'helper_sets': {'65m_common': 'eight 0.5 m helpers at 65 m, on axis', '65m_steered': 'same, pointed 4 mrad radially inward',
                        '20.2m_common': 'eight 0.5 m helpers at 20.2 m, on axis'},
        'entry_region': f'crescent entering in 500 ms under the {ground_speed:g} m/s ground wind',
        'metric': 'gain_over_main_percent = (main MSE - augmented MSE) / main MSE; rms values are piston-removed OPD in nm; '
                  'main_skill = 1 - main MSE / reference variance',
        'wind_directions_sim_deg_ccw_from_x': directions,
        'sounding_dates': winds['draws']['dates'][:args.draws],
        'selfcheck_vs_vk_layers': check,
        'reproduction_of_stored_8x8': reproduction,
        'timing': timing,
        'aligned': results.get('aligned'),
        'sounding_ground_north': {'per_draw': draws, 'summary': summary},
        'limitations': [
            'Matched estimator: the predictor knows the true spectrum, winds and lifetimes of every layer.',
            'The spectrum is truncated at 8 cycles/m (cosine taper from 6); the lenslet rows are exact mean gradients, so '
            'no aliasing or spot-shape effects of a real Shack-Hartmann are modelled.',
            'Main slope noise follows the pilot photon rule only (no read noise, no spot elongation); it grows with the lenslet count.',
            'Wind directions are synthetic (aligned) or morning soundings from a coastal station 130 km away; few draws.',
            'History stops at 4.2 s and is shared by main WFS and helpers; all layers share one tau_L0 closure.',
            'The helpers are unchanged: eight 0.5 m apertures with the pilot noise.',
        ],
    }
    with args.output.open('x') as fh:
        json.dump(output, fh, indent=1, allow_nan=False)
        fh.write('\n')


if __name__ == '__main__':
    run()
