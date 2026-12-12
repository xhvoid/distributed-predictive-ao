"""Decisive test: helper gain with finer main-WFS sampling, the measured GeMS frozen-flow decay, and short leads.

Run with the donor Python, -B. No random draws; population LMMSE with a matched (oracle) estimator.

Builds on ../coherence-scaling/vk_fourier_lmmse.py and vk_layers.py (same von Karman prior, same boundary-integral
slope operators, same noise law, same piston-removed target and gain metric) and changes three things:

  1. Main-WFS sampling and telescope diameter are parameters (the pilot fixes 8 x 8 on 39 m).
  2. The comoving lifetime is calibrated to Guesalaga et al. (2014, arXiv:1402.6934, Fig. 16): the correlation-peak
     energy of 0.5 m subaperture slopes decays at r(v) = 0.157 v + 0.365 per second (v in m/s).
       'gems_flat'   : every spatial frequency decays as exp(-r dt)                      (pessimistic bracket)
       'gems_scaled' : tau(f) follows the capped von Karman local-turnover closure; tau_L0 is set so that the
                       comoving correlation of a 0.5 m G-tilt falls to 1/2 at dt = 0.5 / r (favourable bracket:
                       larger scales live longer)
       'gems_scaled_x4': the same with every lifetime multiplied by 4               (generous sensitivity)
       'frozen'      : no decay (ceiling)
  3. The forecast lead is swept from an operational 3 ms to 500 ms. Main and helper exposure ages are separate lists;
     helper ages are chosen so that transported helper footprints land in the entry region at every lead.

The helper increment is computed by a Schur complement on the main-only factorisation, so very small gains are not
lost in the difference of two large numbers.
"""
import argparse
import json
import math
import os
from pathlib import Path
import platform
import sys
import time

THREADS = os.environ.get('DECISIVE_THREADS', '4')
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[name] = THREADS

import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import cholesky, solve_triangular
from scipy.optimize import brentq
from scipy.spatial.distance import cdist
from scipy.special import j1, roots_legendre

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'coherence-scaling'))
import vk_fourier_lmmse as base
from vk_fourier_lmmse import cc, profile, Lookup, Radial, lag_key, tau_shape
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[name] = THREADS  # the base module pins one thread; results do not depend on the thread count
from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry

EXPOSURE = profile['exposure_s']
WAVELENGTH_NM = 500.
R0_GROUND = base.R0_M                 # pilot ground layer: 65% of r0 = 0.13 m
L0 = 25.
WIND = np.array([0., 10.])            # northbound, m/s
SPEED = 10.
HELPER_D = profile['helper_aperture_m']
HELPER_R = HELPER_D / 2
REGIONS = ('whole', 'physical_entry')
GEMS_SLOPE_PER_M, GEMS_OFFSET_PER_S = 0.157, 0.365
CHUNK = 24_000_000                    # entries per distance block


# ----------------------------------------------------------------------------- lifetimes and tables

def unit_psd(f):
    return 0.023 * (WAVELENGTH_NM / (2 * np.pi)) ** 2 * (f ** 2 + L0 ** -2) ** (-11 / 6)


def gems_rate(v):
    return GEMS_SLOPE_PER_M * v + GEMS_OFFSET_PER_S


def tilt_density(f, d=HELPER_D):
    """One-axis G-tilt variance density of a filled disk of diameter d (von Karman), arbitrary units."""
    x = np.pi * d * f
    return f ** 3 * (f ** 2 + L0 ** -2) ** (-11 / 6) * (2 * j1(x) / x) ** 2


def tilt_correlation(f, tau, dt):
    s = tilt_density(f)
    return float((s * np.exp(-dt / tau)).sum() / s.sum())


def calibrate(f, shape, rate):
    """tau_L0 such that the comoving 0.5 m tilt correlation is 1/2 at dt = 0.5 / rate."""
    t_half = 0.5 / rate
    return math.exp(brentq(lambda x: tilt_correlation(f, math.exp(x) * shape, t_half) - 0.5, math.log(1e-3), math.log(1e4)))


def tables(radial, lags, rho):
    """(n_lags, n_r) covariance tables; rho(lag_array[:,None], f[None,:]) -> comoving correlation."""
    lag = np.asarray(lags)[:, None]
    weights = (2 * np.pi * radial.f * unit_psd(radial.f) * R0_GROUND ** (-5 / 3) * radial.df * radial.taper)[None, :]
    return (weights * rho(lag, radial.f[None, :])) @ radial.j0


# ----------------------------------------------------------------------------- operators

def chord_operator(u0, u1, w0, w1, n, R):
    """Mean d/du over the square [u0,u1] x [w0,w1] clipped by a disk of radius R (base.chord_operator, R explicit)."""
    def chord(w):
        half = np.sqrt(np.maximum(R * R - np.square(w), 0.))
        return np.minimum(u1, half) - np.maximum(u0, -half)

    grid = np.linspace(max(w0, -R), min(w1, R), 4001)
    values = chord(grid)
    inside = np.nonzero(values > 0)[0]
    a, b = inside[0], inside[-1]
    wa = grid[a] if a == 0 else brentq(chord, grid[a - 1], grid[a])
    wb = grid[b] if b == len(grid) - 1 else brentq(chord, grid[b], grid[b + 1])
    breaks = {wa, wb}
    for u in (u0, u1):
        if abs(u) < R:
            for k in (math.sqrt(R ** 2 - u ** 2), -math.sqrt(R ** 2 - u ** 2)):
                if wa < k < wb:
                    breaks.add(k)
    breaks = sorted(breaks)
    z, q = roots_legendre(n)
    w = np.concatenate([lo + (hi - lo) * (z + 1) / 2 for lo, hi in zip(breaks, breaks[1:])])
    qw = np.concatenate([q * (hi - lo) / 2 for lo, hi in zip(breaks, breaks[1:])])
    s = np.sqrt(np.maximum(R ** 2 - w ** 2, 0))
    u_right, u_left = np.minimum(u1, s), np.maximum(u0, -s)
    area = qw @ (u_right - u_left)
    return np.r_[u_right, u_left], np.r_[w, w], np.r_[qw, -qw] / area


def main_operator(D, n_across, n_nodes):
    """Points (P,2), sparse weights (rows,P), sigma (rows); noise law of fixed_sector_pilot.instrument."""
    samples = 8 * n_across + 1
    geometry = build_shack_hartmann_geometry(
        telescope_diameter_m=D, pupil_shape=(samples, samples), n_lenslets_across=n_across,
        min_fill_fraction=profile['min_lenslet_fill_fraction'])
    pitch, R = D / n_across, D / 2
    pts, data, indices, indptr = [], [], [], [0]
    start = 0
    for cx, cy in np.asarray(geometry.subaperture_centers_m):
        x0, x1, y0, y1 = cx - pitch / 2, cx + pitch / 2, cy - pitch / 2, cy + pitch / 2
        for axis in (0, 1):
            if axis == 0:
                u, w, wt = chord_operator(x0, x1, y0, y1, n_nodes, R)
                p = np.column_stack((u, w))
            else:
                u, w, wt = chord_operator(y0, y1, x0, x1, n_nodes, R)
                p = np.column_stack((w, u))
            pts.append(p)
            data.append(wt)
            indices.append(np.arange(start, start + len(p)))
            start += len(p)
            indptr.append(start)
    xy = np.concatenate(pts)
    W = sparse.csr_matrix((np.concatenate(data), np.concatenate(indices), indptr), shape=(len(pts), len(xy)))
    pupil = geometry.pupil_mask
    counts = np.array([np.count_nonzero(mask) for mask in geometry.subaperture_masks])
    electrons = profile['helper_detected_electrons_per_exposure'] * (D / HELPER_D) ** 2 * counts / np.count_nonzero(pupil)
    sigma = np.repeat(1e9 * np.deg2rad(profile['centroid_spot_rms_arcsec'] / 3600) / np.sqrt(electrons), 2)
    return xy, W, sigma, {'lenslets': len(counts), 'pitch_m': pitch, 'median_electrons': float(np.median(electrons)),
                          'median_sigma_nm_per_m': float(np.median(sigma)), 'points': len(xy)}


def helper_operator(centres, n_theta):
    theta = 2 * np.pi * (np.arange(n_theta) + 0.5) / n_theta
    ring = HELPER_R * np.column_stack((np.cos(theta), np.sin(theta)))
    factor = (2 * np.pi / n_theta) / (np.pi * HELPER_R)
    W1 = factor * np.vstack((np.cos(theta), np.sin(theta)))
    xy = (centres[:, None, :] + ring[None]).reshape(-1, 2)
    W = sparse.csr_matrix(np.kron(np.eye(len(centres)), W1))
    electrons = profile['helper_detected_electrons_per_exposure']
    sigma = 1e9 * np.deg2rad(profile['centroid_spot_rms_arcsec'] / 3600) / math.sqrt(electrons)
    return xy, W, np.full(W.shape[0], sigma)


def pupil_region(R, entry_shift, region, panels):
    """vk_layers.pupil_region with R explicit: nodes in pupil coordinates, entry crescent for a northbound shift."""
    u, v = cc.gaussian_nodes(panels)
    s = entry_shift
    kink = math.acos(min(1, s / (2 * R)))
    edges = [-np.pi / 2, -kink, kink, np.pi / 2] if region == 'physical_entry' else [-np.pi / 2, np.pi / 2]
    parts, weights = [], []
    for left, right in zip(edges, edges[1:]):
        if right <= left:
            continue
        n = max(1, round(panels * (right - left) / np.pi))
        xfrac, wtheta = cc.gaussian_nodes(n)
        theta = left + (right - left) * xfrac
        x, half = R * np.sin(theta), R * np.cos(theta)
        height = np.minimum(s, 2 * half) if region == 'physical_entry' else 2 * half
        y = -half[:, None] + height[:, None] * u
        parts.append(np.stack(np.broadcast_arrays(x[:, None], y), axis=-1).reshape(-1, 2))
        weights.append((wtheta[:, None] * (right - left) * half[:, None] * height[:, None] * v).ravel())
    w = np.concatenate(weights)
    return np.concatenate(parts), w / w.sum()


# ----------------------------------------------------------------------------- covariance blocks

def point_block(r_grid, PA, PB, WB, model_rows):
    """[C_m(PA, PB) @ WB^T for m]; model_rows is a list of radial tables (one per model). WB may be None."""
    nB = PB.shape[0] if WB is None else WB.shape[0]
    out = [np.empty((len(PA), nB)) for _ in model_rows]
    step = max(1, CHUNK // len(PB))
    for s in range(0, len(PA), step):
        lk = Lookup(r_grid, cdist(PA[s:s + step], PB))
        for m, row in enumerate(model_rows):
            c = lk(row)
            out[m][s:s + step] = c if WB is None else (WB @ c.T).T
    return out


def block(r_grid, WA, PA, WB, PB, model_rows):
    return [WA @ t for t in point_block(r_grid, PA, PB, WB, model_rows)]


def solve_case(case, radial, models, log):
    """Returns nested results[model][lead][helper_set][region]."""
    D, R = case['D'], case['D'] / 2
    Pm, Wm, sm, info = main_operator(D, case['n_across'], case['n_nodes'])
    log(f"  main operator: {info}")
    ages_m = case['main_ages']
    sets = {}
    for name, hs in case['helpers'].items():
        Ph, Wh, sh = helper_operator(np.asarray(hs['centres'], float), case['n_theta'])
        sets[name] = {'P': Ph, 'W': Wh, 'sigma': sh, 'ages': hs['ages']}
    leads = case['leads']
    lags = sorted({lag_key(abs(a - b)) for a in ages_m for b in ages_m}
                  | {lag_key(abs(a - b)) for s in sets.values() for a in s['ages'] for b in list(s['ages']) + list(ages_m)}
                  | {lag_key(a + l) for l in leads for a in list(ages_m) + [x for s in sets.values() for x in s['ages']]}
                  | {0.})
    index = {lag: i for i, lag in enumerate(lags)}
    names = list(models)
    T = [tables(radial, lags, models[k]) for k in names]         # per model: (n_lags, n_r)
    r = radial.r

    def rows(lag):
        return [t[index[lag_key(lag)]] for t in T]

    def pos(P, age):                                             # frozen transport to the issue time
        return P + WIND * (age + EXPOSURE / 2)

    nm, nA = Wm.shape[0], len(ages_m)
    N = nm * nA
    MM = [np.zeros((N, N)) for _ in names]
    t0 = time.time()
    for i, a in enumerate(ages_m):
        for j in range(i, nA):
            blks = block(r, Wm, pos(Pm, a), Wm, pos(Pm, ages_m[j]), rows(abs(a - ages_m[j])))
            for m, blk in enumerate(blks):
                MM[m][i * nm:(i + 1) * nm, j * nm:(j + 1) * nm] = blk
                MM[m][j * nm:(j + 1) * nm, i * nm:(i + 1) * nm] = blk.T
    log(f"  MM {N}x{N} for {len(names)} models: {time.time() - t0:.0f}s")

    for name, s in sets.items():
        nh, nH = s['W'].shape[0], len(s['ages'])
        s['HM'] = [np.zeros((nh * nH, N)) for _ in names]
        s['HH'] = [np.zeros((nh * nH, nh * nH)) for _ in names]
        for i, a in enumerate(s['ages']):
            for j, b in enumerate(ages_m):
                for m, blk in enumerate(block(r, s['W'], pos(s['P'], a), Wm, pos(Pm, b), rows(abs(a - b)))):
                    s['HM'][m][i * nh:(i + 1) * nh, j * nm:(j + 1) * nm] = blk
            for j in range(i, nH):
                b = s['ages'][j]
                for m, blk in enumerate(block(r, s['W'], pos(s['P'], a), s['W'], pos(s['P'], b), rows(abs(a - b)))):
                    s['HH'][m][i * nh:(i + 1) * nh, j * nh:(j + 1) * nh] = blk
                    s['HH'][m][j * nh:(j + 1) * nh, i * nh:(i + 1) * nh] = blk.T
    log(f"  helper blocks: {time.time() - t0:.0f}s")

    # targets and cross-covariances per lead
    lead_data = {}
    for lead in leads:
        pts = {reg: pupil_region(R, SPEED * lead, reg, case['panels']) for reg in REGIONS}
        Xp = np.concatenate([pts[reg][0] for reg in REGIONS])
        off = np.cumsum([0] + [len(pts[reg][1]) for reg in REGIONS])
        cols = {reg: slice(int(off[k]), int(off[k + 1])) for k, reg in enumerate(REGIONS)}
        wts = {reg: pts[reg][1] for reg in REGIONS}
        X = Xp - WIND * lead
        MX = [np.zeros((N, len(X))) for _ in names]
        for i, a in enumerate(ages_m):
            for m, blk in enumerate(block(r, Wm, pos(Pm, a), None, X, rows(a + lead))):
                MX[m][i * nm:(i + 1) * nm] = blk
        HX = {}
        for name, s in sets.items():
            nh = s['W'].shape[0]
            HX[name] = [np.zeros((nh * len(s['ages']), len(X))) for _ in names]
            for i, a in enumerate(s['ages']):
                for m, blk in enumerate(block(r, s['W'], pos(s['P'], a), None, X, rows(a + lead))):
                    HX[name][m][i * nh:(i + 1) * nh] = blk
        table0 = T[0][index[0.]]
        Xw, pw = Xp[cols['whole']], wts['whole']
        pist = pw @ point_block(r, Xw, Xw, None, [table0])[0] @ pw
        ref = {reg: float(table0[0] - 2 * wts[reg] @ (point_block(r, Xp[cols[reg]], Xw, None, [table0])[0] @ pw) + pist)
               for reg in REGIONS}
        lead_data[lead] = (cols, wts, MX, HX, ref)
    log(f"  target blocks: {time.time() - t0:.0f}s")

    def centred(cross, cols, wts):
        return cross - (cross[:, cols['whole']] @ wts['whole'])[:, None]

    results = {}
    noise_m = np.tile(sm, nA) ** 2
    for m, mname in enumerate(names):
        C = MM[m]
        C[np.diag_indices_from(C)] += noise_m
        L = cholesky(C, lower=True, overwrite_a=True, check_finite=False)
        MM[m] = None
        schur = {}
        for name, s in sets.items():
            A = solve_triangular(L, s['HM'][m].T, lower=True, check_finite=False)
            S = s['HH'][m] + np.diag(np.tile(s['sigma'], len(s['ages'])) ** 2) - A.T @ A
            schur[name] = (A, cholesky(S, lower=True))
        results[mname] = {}
        for lead in leads:
            cols, wts, MX, HX, ref = lead_data[lead]
            G = solve_triangular(L, centred(MX[m], cols, wts), lower=True, check_finite=False)
            main = {reg: float((G[:, cols[reg]] ** 2).sum(0) @ wts[reg]) for reg in REGIONS}
            entry = {}
            for name in sets:
                A, LS = schur[name]
                Z = solve_triangular(LS, centred(HX[name][m], cols, wts) - A.T @ G, lower=True)
                entry[name] = {}
                for reg in REGIONS:
                    inc = float((Z[:, cols[reg]] ** 2).sum(0) @ wts[reg])
                    main_mse = ref[reg] - main[reg]
                    entry[name][reg] = {
                        'reference_nm2': ref[reg], 'main_mse_nm2': main_mse, 'helper_reduction_nm2': inc,
                        'main_rmse_nm': math.sqrt(main_mse), 'augmented_rmse_nm': math.sqrt(main_mse - inc),
                        'main_skill': main[reg] / ref[reg], 'gain_over_main_percent': 100 * inc / main_mse}
            results[mname][f'{lead * 1e3:g}ms'] = entry
            del G
        del L
        log(f"  solved {mname}: {time.time() - t0:.0f}s")
    return {'main_wfs': info, 'results': results}


# ----------------------------------------------------------------------------- cases

def elt_case(n_across, n_nodes, main_ages=None, helper_ages=None, leads=None, panels=10):
    main_ages = main_ages or [0, 0.05, 0.25, 0.5, 1, 2]
    helper_ages = helper_ages or [0, 0.05, 0.25, 0.5, 1, 2, 4.1, 4.3, 4.5, 4.7, 4.9, 5.1]
    return {'D': 39., 'n_across': n_across, 'n_nodes': n_nodes, 'n_theta': 16, 'panels': panels,
            'main_ages': main_ages, 'leads': leads or [0.003, 0.01, 0.05, 0.1, 0.5],
            'helpers': {'65m_sector': {'centres': cc.sector_centres(65.).tolist(), 'ages': helper_ages},
                        '20.2m_sector': {'centres': cc.sector_centres(20.2).tolist(), 'ages': helper_ages}}}


def vlt_case(n_nodes=4):
    """8 m telescope, 0.5 m main lenslets (GeMS-like sampling); eight helpers on a crosswind line, 1 m apart."""
    x = np.arange(8) - 3.5
    line = lambda y: np.column_stack((x, np.full(8, y))).tolist()
    ages = [0, 0.05, 0.25, 0.5, 0.7, 0.9, 1.1, 1.2, 1.3, 1.4, 1.6]
    return {'D': 8., 'n_across': 16, 'n_nodes': n_nodes, 'n_theta': 16, 'panels': 10,
            'main_ages': [0, 0.05, 0.25, 0.5], 'leads': [0.003, 0.01, 0.05, 0.1, 0.5],
            'helpers': {'line_0.7m_outside_edge': {'centres': line(-4.7), 'ages': ages},
                        'line_16m_from_centre': {'centres': line(-16.), 'ages': ages}}}


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--only', default='', help='comma list: validate, elt8, elt16, elt32, vlt, conv, elt32s, elt48s')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    only = set(filter(None, args.only.split(',')))
    wanted = lambda k: not only or k in only

    t0 = time.time()
    log = lambda msg: print(f'[{time.time() - t0:6.0f}s] {msg}', flush=True)
    radial = Radial(8., 5e-4, rmax=340.)
    f = radial.f
    shape = tau_shape(f, L0, 'local', True)
    rate = gems_rate(SPEED)
    tau_g = calibrate(f, shape, rate)
    log(f'radial ready; GeMS rate {rate:.3f}/s at {SPEED:g} m/s -> tau_L0 = {tau_g:.3f} s')

    def closure(tau_L0):
        tau = tau_L0 * shape
        return lambda lag, ff: np.exp(-lag / tau[None, :])

    models = {'frozen': lambda lag, ff: np.ones((lag.shape[0], ff.shape[1])),
              'gems_scaled_x4': closure(4 * tau_g),
              'gems_scaled': closure(tau_g),
              'gems_flat': lambda lag, ff: np.exp(-rate * lag) * np.ones_like(ff)}

    wl = np.array([25., 10., 5., 2., 1.])
    calibration = {
        'source': 'Guesalaga et al. 2014, arXiv:1402.6934, Fig. 16: decay slope = -0.157 v - 0.365 per second',
        'wind_mps': SPEED, 'rate_per_s': rate, 'half_time_s': 0.5 / rate, 'half_distance_m': SPEED * 0.5 / rate,
        'tau_L0_s': tau_g,
        'tau_s_at_wavelength_m': {f'{w:g}': float(tau_g * tau_shape(1 / np.array([w]), L0, 'local', True)[0]) for w in wl},
        'tilt_0p5m_comoving_correlation': {
            f'{dt:g}s': {'gems_scaled': tilt_correlation(f, tau_g * shape, dt),
                         'gems_scaled_x4': tilt_correlation(f, 4 * tau_g * shape, dt),
                         'gems_flat': math.exp(-rate * dt), 'linear_fit': max(0., 1 - rate * dt)}
            for dt in (0.1, 0.25, 0.5, 1., 2., 4.6)}}
    log(json.dumps(calibration['tau_s_at_wavelength_m']))

    out = {'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__},
           'scene': {'layer': 'single ground layer, pilot strength', 'r0_m': R0_GROUND, 'L0_m': L0, 'wind_mps': WIND.tolist(),
                     'helper_aperture_m': HELPER_D, 'exposure_s': EXPOSURE, 'estimator': 'matched population LMMSE'},
           'metric': 'gain_over_main_percent = helper_reduction / main-only MSE of the piston-removed OPD target',
           'calibration': calibration, 'cases': {}}

    if wanted('validate'):
        # same ages for both arms, 8 x 8, 6 nodes, lead 500 ms: must reproduce vk_layers.json (coarse quadrature)
        ages = list(base.AGES)
        case = elt_case(8, 6, main_ages=ages, helper_ages=ages, leads=[0.5])
        tau8 = 8. * shape
        res = solve_case(case, radial, {'frozen': models['frozen'], 'tau8_local': lambda lag, ff: np.exp(-lag / tau8[None, :])}, log)
        stored = json.loads((HERE.parent / 'coherence-scaling/vk_layers.json').read_text())['validation']
        val = {}
        for mname in ('frozen', 'tau8_local'):
            for mine, theirs in (('65m_sector', '65m_common'), ('20.2m_sector', '20.2m_common')):
                got = res['results'][mname]['500ms'][mine]['physical_entry']['gain_over_main_percent']
                want = stored[f'{mname},{theirs}']['this_engine_coarse_quadrature']
                val[f'{mname},{mine}'] = {'this_script': got, 'vk_layers_json': want, 'difference_pp': got - want}
                log(f'  validate {mname},{mine}: {got:.6f} vs {want:.6f}')
        out['validation'] = val
        assert max(abs(v['difference_pp']) for v in val.values()) < 1e-6

    plan = [('elt8', lambda: elt_case(8, 6)), ('elt16', lambda: elt_case(16, 4)), ('elt32', lambda: elt_case(32, 3)),
            ('vlt', lambda: vlt_case()), ('conv', lambda: elt_case(16, 7, panels=14)),
            # finer sampling with a shorter main history (memory); run only when named in --only
            ('elt32s', lambda: elt_case(32, 3, main_ages=[0, 0.05, 0.5])),
            ('elt48s', lambda: elt_case(48, 3, main_ages=[0, 0.05, 0.5]))]
    for key, make in plan:
        if not wanted(key) or (key.endswith('s') and key not in only):
            continue
        log(f'case {key}')
        case = make()
        res = solve_case(case, radial, models, log)
        out['cases'][key] = {'config': case, **res}

    out['runtime_s'] = time.time() - t0
    with args.output.open('x') as fh:
        json.dump(out, fh, indent=1, allow_nan=False)
        fh.write('\n')
    log('written')


if __name__ == '__main__':
    run()
