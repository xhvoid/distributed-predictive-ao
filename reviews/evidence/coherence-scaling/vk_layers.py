"""Multi-layer von Karman LMMSE with general comoving lifetimes and mismatch scoring.

Donor Python -B, one BLAS thread per process, no random draws.

Extends vk_fourier_lmmse.py in three directions.
  1. Mismatch: the estimator is built from an assumed covariance model and scored under a different true one,
     MSE = C_tt - 2 tr(K C_yt) + tr(K C_yy K^T). Main-only and augmented estimators use the same assumed model.
  2. General lifetimes: rho_f(dt) = exp(-(dt/tau(f))^beta) * exp(-2 pi^2 f^2 sigma_w^2 dt^2), with
     tau(f) = tau_L0 * min(1, (f L0v)^(-p)) or a von Karman closure, a velocity outer scale L0v separate from
     the optical L0, and sigma_w the per-axis rms of an unknown constant wind-velocity error (m/s).
  3. Layers: independent von Karman layers, each with altitude, Cn2 fraction, wind vector and lifetime.
     A ray from pupil point x toward sky angle theta crosses layer l at x + h_l theta (the donor's convention in
     shwfs_ao.backends.native.layered_atmosphere). The 10-layer study loads the donor's packaged ESO E-ELT DRM
     profile (r0 = 0.13 m, L0 = 25 m). ESO publishes no wind directions; two declared synthetic sets are used.

Sections of the output JSON: validation, requirement_surface, wind_jitter, mismatch, eso_ten_layer.
"""
import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[name] = '1'

import numpy as np
import scipy
from scipy.interpolate import PchipInterpolator
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import brentq
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vk_fourier_lmmse as base
from vk_fourier_lmmse import cc, profile, instrument, Lookup, Radial, lag_key, tau_shape, vk_covariance

AGES = list(base.AGES)
LEAD = base.LEAD
EXPOSURE = base.EXPOSURE
RADIUS = base.RADIUS
REGIONS = base.REGIONS
WAVELENGTH_NM = base.WAVELENGTH_NM
R0_PILOT_GROUND = base.R0_M           # 65% of r0 = 0.13 m in one ground layer
L0_PHASE = 25.
STEER_RAD = 0.004
GOAL = 5.0
LAGS = sorted({lag_key(abs(a - b)) for a in AGES for b in AGES} | {lag_key(a + LEAD) for a in AGES})


# ----------------------------------------------------------------------------- covariance tables (parent)

def unit_psd(f, L0):
    """Two-sided 2D OPD PSD for r0 = 1 m, nm^2 m^2."""
    return 0.023 * (WAVELENGTH_NM / (2 * np.pi)) ** 2 * (f ** 2 + L0 ** -2) ** (-11 / 6)


def lifetime(f, tau_L0, L0v, p=None, closure=None):
    if math.isinf(tau_L0):
        return np.full(f.shape, np.inf)
    if closure is not None:
        return tau_L0 * tau_shape(f, L0v, closure, True)
    return tau_L0 * np.minimum(1., (f * L0v) ** (-p))


def tables(radial, r0, L0, tau=None, beta=1., sigma_w=0.):
    """(n_lags, n_r) covariance tables for every lag in LAGS."""
    lags = np.asarray(LAGS)[:, None]
    f = radial.f[None, :]
    rho = np.ones((len(LAGS), len(radial.f)))
    if tau is not None and np.all(np.isfinite(tau)):
        rho = rho * np.exp(-(lags / tau[None, :]) ** beta)
    if sigma_w:
        rho = rho * np.exp(-2 * np.pi ** 2 * f ** 2 * sigma_w ** 2 * lags ** 2)
    weights = (2 * np.pi * radial.f * unit_psd(radial.f, L0) * r0 ** (-5 / 3) * radial.df * radial.taper)[None, :] * rho
    return weights @ radial.j0


# ----------------------------------------------------------------------------- geometry (workers)

_CACHE = {}


def main_rows(n_nodes):
    if ('main', n_nodes) not in _CACHE:
        _CACHE[('main', n_nodes)] = base.main_operator(n_nodes)
    return _CACHE[('main', n_nodes)]


def helper_ring(n_theta):
    theta = 2 * np.pi * (np.arange(n_theta) + 0.5) / n_theta
    ring = base.HELPER_RADIUS * np.column_stack((np.cos(theta), np.sin(theta)))
    factor = (2 * np.pi / n_theta) / (np.pi * base.HELPER_RADIUS)
    return ring, factor * np.vstack((np.cos(theta), np.sin(theta)))


def pupil_region(entry_shift, region, panels):
    """Quadrature nodes in pupil coordinates; the entry crescent is for a northbound shift `entry_shift`."""
    u, v = cc.gaussian_nodes(panels)
    s = entry_shift
    kink = math.acos(min(1, s / (2 * RADIUS)))
    edges = [-np.pi / 2, -kink, kink, np.pi / 2] if region == 'physical_entry' else [-np.pi / 2, np.pi / 2]
    parts, weights = [], []
    for left, right in zip(edges, edges[1:]):
        if right <= left:
            continue
        n = max(1, round(panels * (right - left) / np.pi))
        xfrac, wtheta = cc.gaussian_nodes(n)
        theta = left + (right - left) * xfrac
        x, half = RADIUS * np.sin(theta), RADIUS * np.cos(theta)
        height = np.minimum(s, 2 * half) if region == 'physical_entry' else 2 * half
        y = -half[:, None] + height[:, None] * u
        parts.append(np.stack(np.broadcast_arrays(x[:, None], y), axis=-1).reshape(-1, 2))
        weights.append((wtheta[:, None] * (right - left) * half[:, None] * height[:, None] * v).ravel())
    w = np.concatenate(weights)
    return np.concatenate(parts), w / w.sum()


def targets(spec):
    key = ('targets', spec['entry_shift'], spec['panels'])
    if key not in _CACHE:
        pts = {reg: pupil_region(spec['entry_shift'], reg, spec['panels']) for reg in REGIONS}
        X = np.concatenate([pts[reg][0] for reg in REGIONS])
        offsets = np.cumsum([0] + [len(pts[reg][1]) for reg in REGIONS])
        cols = {reg: slice(int(offsets[i]), int(offsets[i + 1])) for i, reg in enumerate(REGIONS)}
        _CACHE[key] = (X, cols, {reg: pts[reg][1] for reg in REGIONS})
    return _CACHE[key]


def helper_sets(names):
    out = {}
    for name in names:
        radius, mode = name.split('_')
        centres = cc.sector_centres(float(radius.rstrip('m')))
        if mode == 'steered':
            thetas = -STEER_RAD * centres / np.linalg.norm(centres, axis=1, keepdims=True)
        else:
            thetas = np.zeros_like(centres)
        out[name] = (centres, thetas)
    return out


def layer_blocks(spec, layer, r_grid, model_tables):
    """Signal covariance blocks of one layer for every model; `model_tables` is (n_models, n_lags, n_r), already
    scaled to the layer strength."""
    alt, vx, vy = layer
    v = np.array([vx, vy])
    Pm, Wm, _ = main_rows(spec['n_nodes'])
    ring, Wh1 = helper_ring(spec['n_theta'])
    Xp, _, _ = targets(spec)
    X = Xp - v * LEAD
    times = [-(a + EXPOSURE / 2) for a in AGES]
    main_pts = [Pm - v * t for t in times]
    lag_index = {lag: i for i, lag in enumerate(LAGS)}
    nM, nm, nA = len(model_tables), Wm.shape[0], len(AGES)
    MM = np.zeros((nM, nA * nm, nA * nm))
    MX = np.zeros((nM, nA * nm, len(X)))
    for i, a in enumerate(AGES):
        for j in range(i, nA):
            lk = Lookup(r_grid, cdist(main_pts[i], main_pts[j]))
            li = lag_index[lag_key(abs(a - AGES[j]))]
            for m in range(nM):
                blk = Wm @ lk(model_tables[m, li]) @ Wm.T
                MM[m, i * nm:(i + 1) * nm, j * nm:(j + 1) * nm] = blk
                MM[m, j * nm:(j + 1) * nm, i * nm:(i + 1) * nm] = blk.T
        lk = Lookup(r_grid, cdist(main_pts[i], X))
        li = lag_index[lag_key(a + LEAD)]
        for m in range(nM):
            MX[m, i * nm:(i + 1) * nm] = Wm @ lk(model_tables[m, li])
    sets = {}
    for name, (centres, thetas) in helper_sets(spec['sets']).items():
        Ph = (centres[:, None, :] + alt * thetas[:, None, :] + ring[None]).reshape(-1, 2)
        Wh = np.kron(np.eye(len(centres)), Wh1)
        nh = Wh.shape[0]
        help_pts = [Ph - v * t for t in times]
        HM = np.zeros((nM, nA * nh, nA * nm))
        HH = np.zeros((nM, nA * nh, nA * nh))
        HX = np.zeros((nM, nA * nh, len(X)))
        for i, a in enumerate(AGES):
            for j, b in enumerate(AGES):
                li = lag_index[lag_key(abs(a - b))]
                lk = Lookup(r_grid, cdist(help_pts[i], main_pts[j]))
                for m in range(nM):
                    HM[m, i * nh:(i + 1) * nh, j * nm:(j + 1) * nm] = Wh @ lk(model_tables[m, li]) @ Wm.T
                if j >= i:
                    lk = Lookup(r_grid, cdist(help_pts[i], help_pts[j]))
                    for m in range(nM):
                        blk = Wh @ lk(model_tables[m, li]) @ Wh.T
                        HH[m, i * nh:(i + 1) * nh, j * nh:(j + 1) * nh] = blk
                        HH[m, j * nh:(j + 1) * nh, i * nh:(i + 1) * nh] = blk.T
            lk = Lookup(r_grid, cdist(help_pts[i], X))
            li = lag_index[lag_key(a + LEAD)]
            for m in range(nM):
                HX[m, i * nh:(i + 1) * nh] = Wh @ lk(model_tables[m, li])
        sets[name] = {'HM': HM, 'HH': HH, 'HX': HX}
    return {'MM': MM, 'MX': MX, 'sets': sets}


def pick(blocks, m):
    return {'MM': blocks['MM'][m], 'MX': blocks['MX'][m],
            'sets': {k: {kk: vv[m] for kk, vv in s.items()} for k, s in blocks['sets'].items()}}


def combine(parts):
    """Sum single-model blocks of independent layers."""
    out = {'MM': sum(p['MM'] for p in parts), 'MX': sum(p['MX'] for p in parts), 'sets': {}}
    for name in parts[0]['sets']:
        out['sets'][name] = {k: sum(p['sets'][name][k] for p in parts) for k in ('HM', 'HH', 'HX')}
    return out


def scale(block, factor):
    return {'MM': factor * block['MM'], 'MX': factor * block['MX'],
            'sets': {k: {kk: factor * vv for kk, vv in s.items()} for k, s in block['sets'].items()}}


def reference(spec, r_grid, table0):
    """Variance of the piston-removed target per region (independent of wind and of the layer split)."""
    Xp, cols, wts = targets(spec)
    Xw, pw = Xp[cols['whole']], wts['whole']
    pist = pw @ Lookup(r_grid, cdist(Xw, Xw))(table0) @ pw
    return {reg: float(table0[0] - 2 * wts[reg] @ (Lookup(r_grid, cdist(Xp[cols[reg]], Xw))(table0) @ pw) + pist)
            for reg in REGIONS}


def evaluate(spec, assumed, truth, ref):
    """Population MSE of the LMMSE built from `assumed` when the data follow `truth`."""
    _, cols, wts = targets(spec)
    _, _, sm = main_rows(spec['n_nodes'])
    sh = float(instrument(profile, False)[2][0])
    nA = len(AGES)

    def centred(cross):
        piston = cross[:, cols['whole']] @ wts['whole']
        return {reg: cross[:, cols[reg]] - piston[:, None] for reg in REGIONS}

    def explained(CA, CT, DA, DT):
        factor = cho_factor(CA, lower=True)
        out = {}
        for reg in REGIONS:
            K = cho_solve(factor, DA[reg])
            out[reg] = float((2 * (K * DT[reg]).sum(0) - (K * (CT @ K)).sum(0)) @ wts[reg])
        return out

    noise_m = np.tile(sm, nA) ** 2
    CAm = assumed['MM'] + np.diag(noise_m)
    CTm = truth['MM'] + np.diag(noise_m)
    main = explained(CAm, CTm, centred(assumed['MX']), centred(truth['MX']))
    out = {}
    for name in assumed['sets']:
        A, T = assumed['sets'][name], truth['sets'][name]
        noise_h = np.full(A['HH'].shape[0], sh ** 2)
        CA = np.block([[CAm, A['HM'].T], [A['HM'], A['HH'] + np.diag(noise_h)]])
        CT = np.block([[CTm, T['HM'].T], [T['HM'], T['HH'] + np.diag(noise_h)]])
        aug = explained(CA, CT, centred(np.vstack([assumed['MX'], A['HX']])), centred(np.vstack([truth['MX'], T['HX']])))
        out[name] = {reg: {'reference_nm2': ref[reg], 'main_mse_nm2': ref[reg] - main[reg],
                           'augmented_mse_nm2': ref[reg] - aug[reg], 'main_skill': main[reg] / ref[reg],
                           'gain_over_main_percent': 100 * (aug[reg] - main[reg]) / (ref[reg] - main[reg])}
                     for reg in REGIONS}
    return out


def task(args):
    """Worker entry. mode 'score': matched scores for every model; mode 'blocks': return raw blocks."""
    tag, mode, spec, layer, r_grid, model_tables = args
    blocks = layer_blocks(spec, layer, r_grid, model_tables)
    if mode == 'blocks':
        return tag, blocks
    ref = reference(spec, r_grid, model_tables[0, LAGS.index(0.)])
    results = []
    for m in range(len(model_tables)):
        b = pick(blocks, m)
        results.append(evaluate(spec, b, b, ref))
    return tag, results


# ----------------------------------------------------------------------------- driver helpers

def gain(result, name, reg='physical_entry'):
    return result[name][reg]['gain_over_main_percent']


def crossing(taus, gains, goal=GOAL):
    """tau at which the gain reaches `goal`, by monotone interpolation in log tau."""
    taus, gains = np.asarray(taus, float), np.asarray(gains, float)
    if not (gains.min() < goal <= gains.max()):
        return None
    curve = PchipInterpolator(np.log(taus), gains)
    i = int(np.argmax(gains >= goal))
    return float(math.exp(brentq(lambda x: curve(x) - goal, math.log(taus[i - 1]), math.log(taus[i]))))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New JSON file (existing files are protected)')
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--only', default='', help='comma list of sections, for testing')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    only = set(filter(None, args.only.split(',')))

    def wanted(section):
        return not only or section in only

    donor = Path(cc.shwfs_ao.__file__).resolve().parents[2]
    revision = subprocess.check_output(['git', '-C', donor, 'rev-parse', 'HEAD'], text=True).strip()
    assert revision == profile['donor_commit']
    assert not subprocess.check_output(['git', '-C', donor, 'status', '--porcelain', '--', 'src/shwfs_ao'])
    from shwfs_ao.io.turbulence_profiles import eso_elt_turbulence_profile

    t0 = time.time()
    radial = Radial(8., 5e-4, rmax=340.)
    r = radial.r
    f = radial.f
    frozen25 = tables(radial, 1., L0_PHASE)[LAGS.index(0.)]
    probe = np.array([0., 1., 30., 100., 200., 330.])
    val_table = float(np.max(np.abs(np.interp(probe, r, frozen25) * R0_PILOT_GROUND ** (-5 / 3)
                                    - vk_covariance(probe, L0_PHASE))) / vk_covariance([0.], L0_PHASE)[0])
    print(f'radial ready {time.time() - t0:.0f}s; table error {val_table:.2e}', flush=True)

    fine = {'n_nodes': 8, 'n_theta': 16, 'panels': 16}
    coarse = {'n_nodes': 6, 'n_theta': 16, 'panels': 10}
    pilot_sets = ['65m_common', '20.2m_common']
    pilot_layer = (0., 0., 10.)
    pilot = dict(coarse, sets=pilot_sets, entry_shift=10. * LEAD)

    def closure_tau(tau_L0, closure='local', L0v=L0_PHASE):
        return lifetime(f, tau_L0, L0v, closure=closure)

    jobs, meta = [], {}

    def submit(tag, mode, spec, layer, model_tables, info=None):
        jobs.append((tag, mode, spec, layer, r, np.asarray(model_tables)))
        meta[tag] = info

    # ---- validation against vk_fourier_lmmse.json (single pilot ground layer)
    if wanted('validation'):
        vt = [tables(radial, R0_PILOT_GROUND, L0_PHASE), tables(radial, R0_PILOT_GROUND, L0_PHASE, closure_tau(8.))]
        submit('val_fine', 'score', dict(fine, sets=pilot_sets, entry_shift=5.), pilot_layer, vt)
        submit('val_coarse', 'score', pilot, pilot_layer, vt)
        # two co-moving half-strength layers must equal one layer
        half = [t * 0.5 for t in vt]
        submit('val_split_a', 'blocks', pilot, pilot_layer, half)
        submit('val_split_b', 'blocks', pilot, pilot_layer, half)

    # ---- requirement surface: tau_L0 for a 5% exterior entry gain
    surface_taus = [2 ** (k / 2) for k in range(0, 17)]          # 1 ... 256 s
    surface = [{'p': p, 'beta': b, 'L0v': L0v} for p in (2 / 3, 1.) for b in (1., 2.) for L0v in (25., 50.)]
    surface.append({'closure': 'local', 'beta': 1., 'L0v': 25.})
    if wanted('requirement_surface'):
        for k, combo in enumerate(surface):
            mt = [tables(radial, R0_PILOT_GROUND, L0_PHASE,
                         lifetime(f, tau, combo['L0v'], p=combo.get('p'), closure=combo.get('closure')), combo['beta'])
                  for tau in surface_taus]
            submit(f'surface_{k}', 'score', pilot, pilot_layer, mt, combo)

    # ---- unknown wind-velocity error
    jitter = [(tau, s) for tau in (math.inf, 32.) for s in (0., 0.1, 0.25, 0.5, 1.)]
    if wanted('wind_jitter'):
        submit('jitter', 'score', pilot, pilot_layer,
               [tables(radial, R0_PILOT_GROUND, L0_PHASE, closure_tau(tau), 1., s) for tau, s in jitter])

    # ---- mismatch
    mm_taus = [4., 8., 16., 32., 64., math.inf]
    mm_models = [('L0=25', tau) for tau in mm_taus] + [(f'L0={L0:g}', tau) for L0 in (10., 50.) for tau in (32., math.inf)]
    wind_cases = {'speed_9': (0., 9.), 'speed_11': (0., 11.),
                  'dir_5deg': (10 * math.sin(math.radians(5)), 10 * math.cos(math.radians(5))),
                  'dir_10deg': (10 * math.sin(math.radians(10)), 10 * math.cos(math.radians(10)))}
    if wanted('mismatch'):
        mt = [tables(radial, R0_PILOT_GROUND, float(tag.split('=')[1]),
                     lifetime(f, tau, float(tag.split('=')[1]), closure='local')) for tag, tau in mm_models]
        submit('mm_nominal', 'blocks', pilot, pilot_layer, mt)
        wt = [tables(radial, R0_PILOT_GROUND, L0_PHASE, closure_tau(tau)) for tau in (32., math.inf)]
        for name, wind in wind_cases.items():
            submit(f'mm_{name}', 'blocks', pilot, (0., *wind), wt)

    # ---- ESO ten-layer
    eso_taus = [2., 4., 8., 16., 32., 64., math.inf]
    eso_sets = ['65m_common', '65m_steered', '20.2m_common']
    wind_sets = {'aligned': [90.] * 10, 'veering': [90. + 10. * k for k in range(10)]}
    eso_layers = {}
    if wanted('eso_ten_layer'):
        eso_unit = np.array([tables(radial, 0.13, L0_PHASE, closure_tau(tau)) for tau in eso_taus])
        for wname, dirs in wind_sets.items():
            prof = eso_elt_turbulence_profile(wind_directions_deg=dirs)
            assert prof.r0_m == 0.13 and prof.outer_scale_m == L0_PHASE
            eso_layers[wname] = [{'altitude_m': l.altitude_m, 'cn2_fraction': l.cn2_fraction,
                                  'wind_xy_mps': list(l.wind_m_per_s)} for l in prof.layers]
            spec = dict(coarse, sets=eso_sets, entry_shift=prof.layers[0].wind_speed_m_per_s * LEAD)
            for k, l in enumerate(prof.layers):
                if wname == 'veering' and k == 0:
                    continue  # identical to the aligned ground layer
                submit(f'eso_{wname}_{k}', 'blocks', spec, (l.altitude_m, *l.wind_m_per_s), eso_unit * l.cn2_fraction)
        eso_spec = dict(coarse, sets=eso_sets, entry_shift=12.1 * LEAD)

    # largest jobs first
    jobs.sort(key=lambda j: -j[5].shape[0])
    print(f'{len(jobs)} jobs, tables ready {time.time() - t0:.0f}s', flush=True)

    out = {}
    ref_pilot = reference(pilot, r, frozen25 * R0_PILOT_GROUND ** (-5 / 3))
    eso_ground, eso_upper = {}, {w: None for w in wind_sets}
    raw = {}
    with mp.get_context('spawn').Pool(args.workers) as pool:
        for tag, result in pool.imap_unordered(task, jobs, chunksize=1):
            print(f'  done {tag} ({time.time() - t0:.0f}s)', flush=True)
            if tag.startswith('eso_'):
                _, wname, k = tag.split('_')
                parts = [pick(result, m) for m in range(len(eso_taus))]
                if k == '0':
                    eso_ground = parts
                else:
                    prev = eso_upper[wname]
                    eso_upper[wname] = parts if prev is None else [combine([a, b]) for a, b in zip(prev, parts)]
            else:
                raw[tag] = result

    # ---- assemble sections
    if wanted('validation'):
        stored = json.loads((HERE / 'vk_fourier_lmmse.json').read_text())['sweep_tau_L0_s']['L0=25']
        old = {'frozen': stored['frozen'], 'tau8_local': stored['local,capped']['8']}
        section = {'radial_table_vs_closed_form_to_330m_over_B0': val_table}
        for label, m in (('frozen', 0), ('tau8_local', 1)):
            for name, old_name in (('65m_common', '65m'), ('20.2m_common', '20.2m')):
                section[f'{label},{name}'] = {
                    'vk_fourier_lmmse': old[label][old_name]['physical_entry']['gain_over_main_percent'],
                    'this_engine_same_quadrature': gain(raw['val_fine'][m], name),
                    'this_engine_coarse_quadrature': gain(raw['val_coarse'][m], name)}
        whole = evaluate(pilot, *(2 * [pick(raw['val_split_a'], 0)]), ref_pilot)  # half strength alone, for contrast
        both = combine([pick(raw['val_split_a'], 0), pick(raw['val_split_b'], 0)])
        section['two_half_layers_vs_one'] = {'sum_of_halves': gain(evaluate(pilot, both, both, ref_pilot), '65m_common'),
                                             'single_layer': gain(raw['val_coarse'][0], '65m_common')}
        del whole
        out['validation'] = section

    if wanted('requirement_surface'):
        rows = []
        for k, combo in enumerate(surface):
            res = raw[f'surface_{k}']
            row = dict(combo)
            for name in pilot_sets:
                gains = [gain(x, name) for x in res]
                root = crossing(surface_taus, gains)
                row[name] = {'entry_gain_percent_by_tau_L0': dict(zip([f'{t:.4g}' for t in surface_taus], gains)),
                             'tau_L0_s_for_5pct': root}
                if root is not None:
                    tau_at = lifetime(1 / np.array([25., 10., 5.]), root, combo['L0v'], p=combo.get('p'), closure=combo.get('closure'))
                    row[name]['implied_tau_s_at_wavelength'] = dict(zip(['25m', '10m', '5m'], map(float, tau_at)))
            rows.append(row)
        out['requirement_surface'] = {'tau_L0_grid_s': surface_taus, 'definition':
                                      'tau(f) = tau_L0 min(1, (f L0v)^-p); rho = exp(-(dt/tau)^beta); optical L0 = 25 m', 'rows': rows}

    if wanted('wind_jitter'):
        out['wind_jitter'] = {'definition': 'unknown constant wind-velocity error, rms sigma_w per axis; estimator knows sigma_w',
                              'rows': [{'tau_L0_s': None if math.isinf(tau) else tau, 'sigma_w_mps': s,
                                        **{name: {reg: res[name][reg]['gain_over_main_percent'] for reg in REGIONS} for name in pilot_sets}}
                                       for (tau, s), res in zip(jitter, raw['jitter'])]}

    if wanted('mismatch'):
        nominal = {key: pick(raw['mm_nominal'], m) for m, key in enumerate(mm_models)}

        def cell(assumed, truth, ref):
            res = evaluate(pilot, assumed, truth, ref)
            return {name: {reg: {k: res[name][reg][k] for k in ('main_mse_nm2', 'augmented_mse_nm2', 'gain_over_main_percent')}
                           for reg in REGIONS} for name in pilot_sets}

        def lab(tau):
            return 'frozen' if math.isinf(tau) else f'{tau:g}'

        section = {'convention': 'rows: assumed model; columns: true model; main-only and augmented share the assumed model',
                   'lifetime': {lab(a): {lab(t): cell(nominal[('L0=25', a)], nominal[('L0=25', t)], ref_pilot) for t in mm_taus}
                                for a in mm_taus}}
        section['outer_scale'] = {}
        for L0 in (10., 50.):
            ref_L0 = reference(pilot, r, tables(radial, R0_PILOT_GROUND, L0)[LAGS.index(0.)])
            for tau in (32., math.inf):
                truth = nominal[(f'L0={L0:g}', tau)]
                section['outer_scale'][f'true_L0={L0:g},tau={lab(tau)}'] = {
                    'assumed_L0=25': cell(nominal[('L0=25', tau)], truth, ref_L0), 'oracle': cell(truth, truth, ref_L0)}
        section['r0'] = {}
        for factor in (0.8, 1.25):
            strength = factor ** (-5 / 3)
            ref_s = {k: v * strength for k, v in ref_pilot.items()}
            for tau in (32., math.inf):
                truth = scale(nominal[('L0=25', tau)], strength)
                section['r0'][f'true_r0=x{factor:g},tau={lab(tau)}'] = {
                    'assumed_nominal': cell(nominal[('L0=25', tau)], truth, ref_s), 'oracle': cell(truth, truth, ref_s)}
        section['wind'] = {}
        for name in wind_cases:
            for m, tau in enumerate((32., math.inf)):
                truth = pick(raw[f'mm_{name}'], m)
                section['wind'][f'true_{name},tau={lab(tau)}'] = {
                    'assumed_10mps_north': cell(nominal[('L0=25', tau)], truth, ref_pilot), 'oracle': cell(truth, truth, ref_pilot)}
        out['mismatch'] = section

    if wanted('eso_ten_layer'):
        ref_eso = reference(eso_spec, r, frozen25 * 0.13 ** (-5 / 3))
        frozen_i = len(eso_taus) - 1

        def summarise(block):
            res = evaluate(eso_spec, block, block, ref_eso)
            return {name: {reg: {k: res[name][reg][k] for k in ('main_skill', 'main_mse_nm2', 'augmented_mse_nm2', 'gain_over_main_percent')}
                           for reg in REGIONS} for name in eso_sets}

        section = {'profile': 'donor shwfs_ao eso_elt_drm_ten_layer (ESO E-ELT DRM technical data), r0 = 0.13 m, L0 = 25 m',
                   'layers': eso_layers, 'wind_directions': 'synthetic: ESO publishes speeds only. aligned = all layers northbound; '
                   'veering = direction turns 10 deg per layer index', 'steered': 'helpers point 4 mrad radially inward; main on axis',
                   'lifetime_closure': 'local, capped, velocity outer scale 25 m', 'tau_L0_s': [None if math.isinf(t) else t for t in eso_taus],
                   'entry_region': 'crescent entering in 500 ms under the 12.1 m/s ground wind', 'scenarios': {}}
        for wname in wind_sets:
            upper = eso_upper[wname]
            sc = {'all_layers_same_tau': {}, 'ground_tau_upper_frozen': {}, 'ground_frozen_upper_tau': {}}
            for m, tau in enumerate(eso_taus):
                key = 'frozen' if math.isinf(tau) else f'{tau:g}'
                sc['all_layers_same_tau'][key] = summarise(combine([eso_ground[m], upper[m]]))
                if m != frozen_i:
                    sc['ground_tau_upper_frozen'][key] = summarise(combine([eso_ground[m], upper[frozen_i]]))
                    sc['ground_frozen_upper_tau'][key] = summarise(combine([eso_ground[frozen_i], upper[m]]))
            section['scenarios'][wname] = sc
            print(f'  scored eso {wname} ({time.time() - t0:.0f}s)', flush=True)
        out['eso_ten_layer'] = section

    sources = [Path(__file__).resolve(), Path(base.__file__).resolve(), Path(cc.__file__).resolve(), cc.PROFILE]
    header = {
        'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
                     'executable': sys.executable, 'optics_donor': str(donor), 'donor_commit': revision},
        'source_sha256': {str(p.relative_to(cc.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        'random_draws': 0, 'runtime_s': time.time() - t0, 'ages_s': AGES, 'lead_s': LEAD,
        'pilot_scene': {'r0_ground_m': R0_PILOT_GROUND, 'L0_m': L0_PHASE, 'wind_north_mps': 10., 'single_layer': True},
        'quadrature': {'production': coarse, 'reference': fine},
        'metric': 'gain_over_main_percent = (main MSE - augmented MSE) / main MSE; negative means the helpers hurt',
    }
    with args.output.open('x') as fh:
        json.dump({**header, **out}, fh, indent=1, allow_nan=False)
        fh.write('\n')


if __name__ == '__main__':
    run()
