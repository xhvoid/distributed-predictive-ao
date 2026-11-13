"""Population LMMSE with a von Karman phase prior and a comoving lifetime for every spatial frequency.

Donor Python -B, one BLAS thread, no random draws.

What changes relative to the v5 adjudication (`../adjudication-v5/coherence_check.py`):
  * Spatial prior: isotropic von Karman OPD, Phi(f) = (lambda/2 pi)^2 0.023 r0^(-5/3) (f^2 + 1/L0^2)^(-11/6),
    f in cycles/m, for the L01 ground layer (65% of r0 = 0.13 m at 500 nm, so r0 = 0.168 m).
    The two spline bands and their 120/250 nm amplitudes are gone.
  * Time: every Fourier mode is an independent OU process in the frame moving with the wind,
    rho_f(dt) = exp(-dt / tau(f)). So Cov(phi(x,t), phi(x',t')) = int Phi(f) rho_f(|t-t'|) J0(2 pi f |d|) 2 pi f df,
    with d the separation after frozen transport.
  * tau(f) comes from a von Karman velocity spectrum E(k) ~ k^4 (k^2 + k0^2)^(-17/6), k0 = 2 pi / L0, through
    one of three closures (local turnover, cumulative strain, sweeping), normalised to tau_L0 at f = 1/L0.
    By default tau is capped at tau_L0 for f < 1/L0: nothing outlives the energy-containing eddies.
  * Slopes: a von Karman screen has no point gradient, so each lenslet slope is the exact mean gradient
    over its region, written as a boundary integral. Main lenslets are the donor's 52 valid 4.875 m squares
    clipped by the 39 m disk; helpers are 0.5 m disks.
Unchanged: geometry, wind, ages, exposure, photon noise per row, 500 ms target, regions, global piston
removal, population-limit scoring and the gain metric (helper increment / main-only residual).
"""
import argparse
import hashlib
import json
import math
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
from scipy.integrate import cumulative_trapezoid
from scipy.linalg import cholesky, solve_triangular
from scipy.optimize import brentq
from scipy.spatial.distance import cdist
from scipy.special import gamma, j0, kv, roots_legendre

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'adjudication-v5'))
import coherence_check as cc  # pilot profile, sector layout, ages, quadrature helpers
from fixed_sector_pilot import instrument
from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry

profile = cc.profile
RADIUS = cc.radius
SPEED = cc.speed
EXPOSURE = profile['exposure_s']
AGES = list(cc.long_ages)
LEAD = 0.5
REGIONS = cc.regions
WAVELENGTH_NM = 500.
R0_TOTAL_M, GROUND_FRACTION = 0.13, 0.65
R0_M = R0_TOTAL_M * GROUND_FRACTION ** (-3 / 5)
HELPER_RADIUS = profile['helper_aperture_m'] / 2
RADII = (20.2, 65.)

L0_GRID = (10., 25., 50.)
CLOSURES = ('local', 'strain', 'sweeping')
TAU_GRID = (1., 2., 4., 8., 16., 32., 64., 128., math.inf)
ROOT_GOAL_PERCENT = 5.0


# ----------------------------------------------------------------------------- spectra and lifetimes

def psd(f, L0):
    """Two-sided 2D OPD power spectral density, nm^2 m^2, f in cycles/m."""
    c = 0.023 * R0_M ** (-5 / 3) * (WAVELENGTH_NM / (2 * np.pi)) ** 2
    return c * (f ** 2 + L0 ** -2) ** (-11 / 6)


def vk_covariance(r, L0):
    """Closed-form von Karman covariance (Gradshteyn 6.565.4), for validation."""
    c = 0.023 * R0_M ** (-5 / 3) * (WAVELENGTH_NM / (2 * np.pi)) ** 2
    f0, nu = 1 / L0, 5 / 6
    r = np.asarray(r, float)
    out = np.full(r.shape, 6 * np.pi / 5 * c * f0 ** (-5 / 3))
    pos = r > 0
    out[pos] = 2 * np.pi * c * (np.pi * r[pos]) ** nu * f0 ** (-nu) * kv(nu, 2 * np.pi * f0 * r[pos]) / gamma(11 / 6)
    return out


def tau_shape(f, L0, closure, cap=True):
    """tau(f) / tau(1/L0) for a von Karman velocity spectrum; capped at 1 below f = 1/L0."""
    k0 = 2 * np.pi / L0
    kk = np.linspace(0, 2 * np.pi * max(f.max(), 1 / L0) * 1.001, 2_000_001)[1:]
    energy = kk ** 4 * (kk ** 2 + k0 ** 2) ** (-17 / 6)
    np.seterr(divide='ignore')
    if closure == 'local':
        tau = (kk ** 3 * energy) ** -0.5
    elif closure == 'strain':
        tau = cumulative_trapezoid(kk ** 2 * energy, kk, initial=0) ** -0.5
    elif closure == 'sweeping':
        tau = 1 / (kk * np.sqrt(cumulative_trapezoid(energy, kk, initial=0)))
    else:
        raise ValueError(closure)
    good = np.isfinite(tau)
    log_tau = np.interp(np.log(2 * np.pi * np.r_[f, 1 / L0]), np.log(kk[good]), np.log(tau[good]))
    shape = np.exp(log_tau[:-1] - log_tau[-1])
    return np.minimum(shape, 1.) if cap else shape


# ----------------------------------------------------------------------------- radial covariance tables

class Radial:
    """B_dt(r) on a fixed r grid for every lag, by a midpoint Hankel sum with a cosine taper at fmax."""

    def __init__(self, fmax, df, rmax):
        self.f = (np.arange(int(round(fmax / df))) + 0.5) * df
        taper_start = 0.75 * fmax
        self.taper = np.where(self.f < taper_start, 1.,
                              0.5 * (1 + np.cos(np.pi * (self.f - taper_start) / (fmax - taper_start))))
        self.df = df
        self.r = np.unique(np.r_[np.arange(0, 2, 0.002), np.arange(2, 20, 0.02), np.arange(20, rmax + 0.1, 0.1)])
        self.j0 = np.empty((len(self.f), len(self.r)))
        for start in range(0, len(self.r), 256):
            stop = min(len(self.r), start + 256)
            self.j0[:, start:stop] = j0(2 * np.pi * np.outer(self.f, self.r[start:stop]))

    def tables(self, L0, shape, tau_L0, lags):
        base = 2 * np.pi * self.f * psd(self.f, L0) * self.df * self.taper
        if math.isinf(tau_L0):
            table = base @ self.j0
            return {lag: table for lag in lags}
        lags = list(lags)
        weights = base[None, :] * np.exp(-np.asarray(lags)[:, None] / (tau_L0 * shape[None, :]))
        values = weights @ self.j0
        return dict(zip(lags, values))


def lag_key(x):
    return round(float(x), 9)


# ----------------------------------------------------------------------------- measurement operators

def chord_operator(u0, u1, w0, w1, n):
    """Mean d/du over the square [u0,u1]x[w0,w1] clipped by the main disk, as chord-end differences."""
    def half(w):
        return math.sqrt(max(RADIUS * RADIUS - w * w, 0.))

    def chord(w):
        return min(u1, half(w)) - max(u0, -half(w))

    grid = np.linspace(max(w0, -RADIUS), min(w1, RADIUS), 4001)
    values = np.array([chord(w) for w in grid])
    inside = np.nonzero(values > 0)[0]
    a, b = inside[0], inside[-1]
    wa = grid[a] if a == 0 else brentq(chord, grid[a - 1], grid[a])
    wb = grid[b] if b == len(grid) - 1 else brentq(chord, grid[b], grid[b + 1])
    breaks = {wa, wb}
    for u in (u0, u1):
        if abs(u) < RADIUS:
            for k in (math.sqrt(RADIUS ** 2 - u ** 2), -math.sqrt(RADIUS ** 2 - u ** 2)):
                if wa < k < wb:
                    breaks.add(k)
    breaks = sorted(breaks)
    z, q = roots_legendre(n)
    w = np.concatenate([lo + (hi - lo) * (z + 1) / 2 for lo, hi in zip(breaks, breaks[1:])])
    qw = np.concatenate([q * (hi - lo) / 2 for lo, hi in zip(breaks, breaks[1:])])
    s = np.sqrt(np.maximum(RADIUS ** 2 - w ** 2, 0))
    u_right, u_left = np.minimum(u1, s), np.maximum(u0, -s)
    area = qw @ (u_right - u_left)
    return np.r_[u_right, u_left], np.r_[w, w], np.r_[qw, -qw] / area


def main_operator(n):
    """Rows in donor order (lenslet x, lenslet y, ...); returns points (P,2), weights (rows,P), sigma (rows)."""
    geometry = build_shack_hartmann_geometry(
        telescope_diameter_m=profile['main_aperture_m'], pupil_shape=(profile['main_pupil_samples'],) * 2,
        n_lenslets_across=profile['main_lenslets_across'], min_fill_fraction=profile['min_lenslet_fill_fraction'])
    pitch = profile['main_aperture_m'] / profile['main_lenslets_across']
    centres = np.asarray(geometry.subaperture_centers_m)
    rows = []
    for cx, cy in centres:
        x0, x1, y0, y1 = cx - pitch / 2, cx + pitch / 2, cy - pitch / 2, cy + pitch / 2
        u, w, wt = chord_operator(x0, x1, y0, y1, n)          # x-slope: u = x, w = y
        rows.append((np.column_stack((u, w)), wt))
        u, w, wt = chord_operator(y0, y1, x0, x1, n)          # y-slope: u = y, w = x
        rows.append((np.column_stack((w, u)), wt))
    xy = np.concatenate([pts for pts, _ in rows])
    W = np.zeros((len(rows), len(xy)))
    start = 0
    for i, (pts, wt) in enumerate(rows):
        W[i, start:start + len(pts)] = wt
        start += len(pts)
    sigma = instrument(profile, True)[2]
    assert len(sigma) == len(rows)
    return xy, W, sigma


def helper_operator(r, n_theta):
    theta = 2 * np.pi * (np.arange(n_theta) + 0.5) / n_theta
    ring = HELPER_RADIUS * np.column_stack((np.cos(theta), np.sin(theta)))
    factor = (2 * np.pi / n_theta) / (np.pi * HELPER_RADIUS)
    centres = cc.sector_centres(r)
    xy = np.concatenate([c + ring for c in centres])
    W = np.zeros((2 * len(centres), len(xy)))
    for i in range(len(centres)):
        W[2 * i, i * n_theta:(i + 1) * n_theta] = factor * np.cos(theta)
        W[2 * i + 1, i * n_theta:(i + 1) * n_theta] = factor * np.sin(theta)
    sigma = np.repeat(instrument(profile, False)[2][:1], 2 * len(centres))
    return xy, W, sigma


def target_points(lead, region, panels):
    """Same nodes and weights as coherence_check.spatial_samples, returned as points."""
    u, v = cc.gaussian_nodes(panels)
    s = SPEED * lead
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
        y = -half[:, None] + height[:, None] * u - s
        parts.append(np.stack(np.broadcast_arrays(x[:, None], y), axis=-1).reshape(-1, 2))
        weights.append((wtheta[:, None] * (right - left) * half[:, None] * height[:, None] * v).ravel())
    w = np.concatenate(weights)
    return np.concatenate(parts), w / w.sum()


def shift(age):
    # Exposure ends at -age; frozen transport to issue time uses the shutter midpoint.
    return np.array([0., SPEED * (age + EXPOSURE / 2)])


# ----------------------------------------------------------------------------- LMMSE engine

class Lookup:
    """Linear interpolation on the radial grid with precomputed indices; reusable for every lifetime model."""

    def __init__(self, r, distances):
        idx = np.clip(np.searchsorted(r, distances, side='right') - 1, 0, len(r) - 2)
        self.idx = idx.astype(np.int32)
        self.frac = ((distances - r[idx]) / (r[idx + 1] - r[idx])).astype(np.float32)

    def __call__(self, table):
        return table[self.idx] + self.frac * np.diff(table)[self.idx]


class Engine:
    def __init__(self, radial, n_nodes=8, n_theta=16, panels=16, cache=True):
        self.radial = radial
        self.Pm, self.Wm, self.sm = main_operator(n_nodes)
        self.helpers = {r: helper_operator(r, n_theta) for r in RADII}
        self.targets = {reg: target_points(LEAD, reg, panels) for reg in REGIONS}
        self.X = np.concatenate([self.targets[reg][0] for reg in REGIONS])
        offsets = np.cumsum([0] + [len(self.targets[reg][1]) for reg in REGIONS])
        self.cols = {reg: slice(offsets[i], offsets[i + 1]) for i, reg in enumerate(REGIONS)}
        self.lags = sorted({lag_key(abs(a - b)) for a in AGES for b in AGES} | {lag_key(a + LEAD) for a in AGES})
        self.n_age = len(AGES)
        self.cache = {} if cache else None

    def lookup(self, key, A, B):
        if self.cache is not None and key in self.cache:
            return self.cache[key]
        lk = Lookup(self.radial.r, cdist(A, B))
        if self.cache is not None:
            self.cache[key] = lk
        return lk

    def reference(self, table0):
        Xw, pw = self.targets['whole']
        pist_var = pw @ self.lookup(('ref', 'whole'), Xw, Xw)(table0) @ pw
        out = {}
        for reg in REGIONS:
            X, w = self.targets[reg]
            cross = self.lookup(('ref', reg), X, Xw)(table0) @ pw
            out[reg] = float(table0[0] - 2 * w @ cross + pist_var)
        return out

    def score(self, tables, radii=RADII):
        """Returns {radius: {region: metrics}} for one lifetime model."""
        nm, n_age = self.Wm.shape[0], self.n_age
        ref = self.reference(tables[lag_key(0)])
        # main-main and main-target blocks are shared by all helper layouts
        MM = np.zeros((n_age * nm, n_age * nm))
        MX = np.zeros((n_age * nm, len(self.X)))
        for i, a in enumerate(AGES):
            Pa = self.Pm + shift(a)
            for j in range(i, n_age):
                b = AGES[j]
                lk = self.lookup(('mm', i, j), Pa, self.Pm + shift(b))
                blk = self.Wm @ lk(tables[lag_key(abs(a - b))]) @ self.Wm.T
                MM[i * nm:(i + 1) * nm, j * nm:(j + 1) * nm] = blk
                MM[j * nm:(j + 1) * nm, i * nm:(i + 1) * nm] = blk.T
            MX[i * nm:(i + 1) * nm] = self.Wm @ self.lookup(('mx', i), Pa, self.X)(tables[lag_key(a + LEAD)])
        results = {}
        for r in radii:
            Ph, Wh, sh = self.helpers[r]
            nh = Wh.shape[0]
            HM = np.zeros((n_age * nh, n_age * nm))
            HH = np.zeros((n_age * nh, n_age * nh))
            HX = np.zeros((n_age * nh, len(self.X)))
            for i, a in enumerate(AGES):
                Pa = Ph + shift(a)
                for j, b in enumerate(AGES):
                    table = tables[lag_key(abs(a - b))]
                    lk = self.lookup(('hm', r, i, j), Pa, self.Pm + shift(b))
                    HM[i * nh:(i + 1) * nh, j * nm:(j + 1) * nm] = Wh @ lk(table) @ self.Wm.T
                    if j >= i:
                        blk = Wh @ self.lookup(('hh', r, i, j), Pa, Ph + shift(b))(table) @ Wh.T
                        HH[i * nh:(i + 1) * nh, j * nh:(j + 1) * nh] = blk
                        HH[j * nh:(j + 1) * nh, i * nh:(i + 1) * nh] = blk.T
                HX[i * nh:(i + 1) * nh] = Wh @ self.lookup(('hx', r, i), Pa, self.X)(tables[lag_key(a + LEAD)])
            C = np.block([[MM, HM.T], [HM, HH]])
            C[np.diag_indices_from(C)] += np.r_[np.tile(self.sm, n_age), np.tile(sh, n_age)] ** 2
            L = cholesky(C, lower=True)
            G = solve_triangular(L, np.vstack([MX, HX]), lower=True)
            pw = self.targets['whole'][1]
            g_piston = G[:, self.cols['whole']] @ pw
            n_main = n_age * nm
            out = {}
            for reg in REGIONS:
                w = self.targets[reg][1]
                D = G[:, self.cols[reg]] - g_piston[:, None]
                sq = D ** 2
                main = float(sq[:n_main].sum(0) @ w)
                aug = float(sq.sum(0) @ w)
                out[reg] = {'reference_nm2': ref[reg], 'main_skill': main / ref[reg], 'augmented_skill': aug / ref[reg],
                            'gain_over_main_percent': 100 * (aug - main) / (ref[reg] - main)}
            results[f'{r:g}m'] = out
        return results


# ----------------------------------------------------------------------------- validation

def validate(radial, engine):
    out = {}
    # 1. Hankel table against the closed form at L0 = 25 m, frozen.
    L0 = 25.
    table = radial.tables(L0, None, math.inf, [0.])[0.]
    probe = np.array([0., 0.1, 0.5, 2., 10., 50., 100., 150.])
    numeric = np.interp(probe, radial.r, table)
    exact = vk_covariance(probe, L0)
    out['hankel_vs_closed_form_L0_25'] = {'r_m': probe.tolist(), 'numeric_nm2': numeric.tolist(), 'exact_nm2': exact.tolist(),
                                         'max_abs_error_over_B0': float(np.max(np.abs(numeric - exact)) / exact[0])}
    D_num = 2 * (np.interp([0.], radial.r, table)[0] - np.interp(0.5, radial.r, table))
    D_exact = 2 * (exact[0] - vk_covariance([0.5], L0)[0])
    out['structure_function_0p5m_rel_error'] = float(D_num / D_exact - 1)
    # 2. Operators reproduce a pure tilt exactly.
    g = np.array([3.7, -1.9])
    tilt_main = engine.Wm @ (engine.Pm @ g)
    Ph, Wh, _ = engine.helpers[65.]
    tilt_helper = Wh @ (Ph @ g)
    out['tilt_exactness_max_error'] = float(max(np.abs(tilt_main - np.tile(g, len(tilt_main) // 2)).max(),
                                                np.abs(tilt_helper - np.tile(g, len(tilt_helper) // 2)).max()))
    # 3. Helper G-tilt for pure Kolmogorov against Tyler's one-axis coefficient 0.170. Slope weights sum to
    #    zero, so W B W^T = -W D W^T / 2 with the structure function D, which is finite without an outer scale.
    c = 0.023 * R0_M ** (-5 / 3) * (WAVELENGTH_NM / (2 * np.pi)) ** 2
    log_f = np.linspace(np.log(1e-7), np.log(50.), 40001)
    f = np.exp(log_f)
    df_log = np.gradient(log_f) * f
    tail = 2 * 2 * np.pi * c * 0.6 * 50. ** (-5 / 3)  # f > 50: J0 averages out

    def structure(rs, spectrum):
        return np.array([2 * np.sum(df_log * 2 * np.pi * f * spectrum * (1 - j0(2 * np.pi * f * r))) + (tail if r > 0 else 0.)
                         for r in rs])

    P1, W1 = Ph[:16], Wh[:2, :16]
    d = cdist(P1, P1)
    uniq = np.unique(np.round(d, 12))
    var_k = np.diag(-0.5 * W1 @ np.interp(d, uniq, structure(uniq, c * f ** (-11 / 3))) @ W1.T)
    D = profile['helper_aperture_m']
    tyler = 0.170 * (WAVELENGTH_NM * 1e-9 / D) ** 2 * (D / R0_M) ** (5 / 3) * 1e18  # (nm/m)^2
    out['helper_gtilt_kolmogorov_coefficient'] = (0.170 * var_k / tyler).tolist()
    out['structure_function_vs_6p88_law'] = {f'{r:g}m': float(v / (6.88 * (r / R0_M) ** (5 / 3) * (WAVELENGTH_NM / (2 * np.pi)) ** 2))
                                             for r, v in zip((0.1, 0.5, 2.), structure((0.1, 0.5, 2.), c * f ** (-11 / 3)))}
    tab25 = radial.tables(25., None, math.inf, [0.])[0.]
    var25 = np.diag(W1 @ np.interp(d, radial.r, tab25) @ W1.T)
    var25_full = np.diag(-0.5 * W1 @ np.interp(d, uniq, structure(uniq, psd(f, 25.))) @ W1.T)
    out['helper_slope_rms_nm_per_m_L0_25'] = np.sqrt(var25).tolist()
    out['helper_slope_variance_fmax_truncation_ratio'] = (var25 / var25_full).tolist()
    Pm, Wm = engine.Pm, engine.Wm
    main_var = np.diag(Wm @ np.interp(cdist(Pm, Pm), radial.r, tab25) @ Wm.T)
    out['main_slope_rms_nm_per_m_L0_25_range'] = [float(np.sqrt(main_var.min())), float(np.sqrt(main_var.max()))]
    out['helper_noise_rms_nm_per_m'] = float(instrument(profile, False)[2][0])
    out['main_noise_rms_nm_per_m_range'] = [float(engine.sm.min()), float(engine.sm.max())]
    return out


def convergence(radial, base_engine, shape_cache):
    """One representative case recomputed with finer operator and target quadrature."""
    L0, closure, tau = 25., 'local', 8.
    tables = radial.tables(L0, shape_cache[(L0, closure, True)], tau, base_engine.lags)
    ref = base_engine.score(tables, (65.,))['65m']
    fine = Engine(radial, n_nodes=14, n_theta=32, panels=20, cache=False)
    fin = fine.score(tables, (65.,))['65m']
    return {'case': {'L0_m': L0, 'closure': closure, 'tau_L0_s': tau, 'radius_m': 65.},
            'base': {'n_nodes': 8, 'n_theta': 16, 'panels': 16, **{reg: ref[reg]['gain_over_main_percent'] for reg in REGIONS}},
            'fine': {'n_nodes': 14, 'n_theta': 32, 'panels': 20, **{reg: fin[reg]['gain_over_main_percent'] for reg in REGIONS}}}


# ----------------------------------------------------------------------------- driver

def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New JSON file (existing files are protected)')
    parser.add_argument('--fmax', type=float, default=8.)
    parser.add_argument('--df', type=float, default=5e-4)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    donor = Path(cc.shwfs_ao.__file__).resolve().parents[2]
    revision = subprocess.check_output(['git', '-C', donor, 'rev-parse', 'HEAD'], text=True).strip()
    assert revision == profile['donor_commit']
    assert not subprocess.check_output(['git', '-C', donor, 'status', '--porcelain', '--', 'src/shwfs_ao'])

    t_start = time.time()
    radial = Radial(args.fmax, args.df, rmax=160.)
    engine = Engine(radial)
    all_points = [engine.Pm + shift(a) for a in AGES] + [h[0] + shift(a) for h in engine.helpers.values() for a in AGES]
    rmax_needed = max(cdist(np.concatenate(all_points), np.concatenate(all_points + [engine.X])).max(), 0)
    assert rmax_needed < radial.r[-1], rmax_needed
    print(f'setup {time.time() - t_start:.1f}s, max separation {rmax_needed:.1f} m', flush=True)

    shapes = {(L0, c, cap): tau_shape(radial.f, L0, c, cap) for L0 in L0_GRID for c in CLOSURES for cap in (True, False)}
    implied = {}
    for (L0, c, cap), shape in shapes.items():
        probe = tau_shape(1 / np.array([L0, 10., 5., 2.]), L0, c, cap)
        implied[f'L0={L0:g},{c},{"capped" if cap else "uncapped"}'] = dict(zip(['L0', '10m', '5m', '2m'], probe.tolist()))

    validation = validate(radial, engine)
    print('validation', json.dumps(validation)[:400], flush=True)

    sweep = {}
    for L0 in L0_GRID:
        frozen = engine.score(radial.tables(L0, None, math.inf, engine.lags))
        sweep[f'L0={L0:g}'] = {'frozen': frozen}
        for cap in (True, False):
            if not cap and L0 != 25.:
                continue
            for c in CLOSURES:
                key = f'{c},{"capped" if cap else "uncapped"}'
                rows = {}
                for tau in TAU_GRID[:-1]:
                    rows[f'{tau:g}'] = engine.score(radial.tables(L0, shapes[(L0, c, cap)], tau, engine.lags))
                    print(f'L0={L0:g} {key} tau={tau:g}: 65m entry '
                          f'{rows[f"{tau:g}"]["65m"]["physical_entry"]["gain_over_main_percent"]:.3f}% '
                          f'({time.time() - t_start:.0f}s)', flush=True)
                sweep[f'L0={L0:g}'][key] = rows

    roots = {}
    for L0 in L0_GRID:
        for c in CLOSURES:
            rows = sweep[f'L0={L0:g}'][f'{c},capped']
            taus = TAU_GRID[:-1]
            gains = [rows[f'{t:g}']['65m']['physical_entry']['gain_over_main_percent'] for t in taus]
            bracket = next((i for i in range(len(taus) - 1) if gains[i] < ROOT_GOAL_PERCENT <= gains[i + 1]), None)
            if bracket is None:
                roots[f'L0={L0:g},{c}'] = None
                continue

            def gap(log_tau):
                tab = radial.tables(L0, shapes[(L0, c, True)], math.exp(log_tau), engine.lags)
                return engine.score(tab, (65.,))['65m']['physical_entry']['gain_over_main_percent'] - ROOT_GOAL_PERCENT
            root = math.exp(brentq(gap, math.log(taus[bracket]), math.log(taus[bracket + 1]), xtol=2e-3))
            roots[f'L0={L0:g},{c}'] = {'tau_L0_s': root, **{f'tau_{k}_s': root * v for k, v in
                                       implied[f'L0={L0:g},{c},capped'].items() if k != 'L0'}}
            print(f'root L0={L0:g} {c}: tau_L0 = {root:.2f} s', flush=True)

    conv = convergence(radial, engine, shapes)
    print('convergence', conv, flush=True)

    sources = [Path(__file__).resolve(), Path(cc.__file__).resolve(), cc.PROFILE, cc.ROOT / 'experiments/fixed_sector_pilot.py']
    output = {
        'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
                     'executable': sys.executable, 'optics_donor': str(donor), 'donor_commit': revision},
        'source_sha256': {str(p.relative_to(cc.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        'random_draws': 0, 'native_threads': 1, 'runtime_s': None,
        'atmosphere': {'wavelength_nm': WAVELENGTH_NM, 'r0_total_m': R0_TOTAL_M, 'ground_fraction': GROUND_FRACTION,
                       'r0_ground_m': R0_M, 'L0_grid_m': L0_GRID, 'wind_north_mps': SPEED, 'single_layer': True},
        'lifetime_model': {
            'closures': {'local': 'tau = (k^3 E)^(-1/2)', 'strain': 'tau = (int_0^k p^2 E dp)^(-1/2)',
                         'sweeping': 'tau = 1 / (k sqrt(int_0^k E dp))'},
            'velocity_spectrum': 'E(k) ~ k^4 (k^2 + k0^2)^(-17/6), k = 2 pi f, k0 = 2 pi / L0',
            'normalisation': 'tau_L0 = tau at f = 1/L0',
            'cap': 'capped: tau(f) = tau_L0 for f < 1/L0; uncapped: closure extrapolated (sensitivity only)',
            'implied_tau_over_tau_L0_at_wavelength': implied},
        'numerics': {'fmax_cycles_per_m': args.fmax, 'df_cycles_per_m': args.df, 'taper': 'cosine over the top 25% of fmax',
                     'r_grid_m': [0, float(radial.r[-1])], 'max_separation_m': float(rmax_needed),
                     'main_chord_nodes_per_panel': 8, 'helper_boundary_points': 16, 'target_panels': 16,
                     'shutter': 'transport at exposure midpoint; OU factor at exposure end'},
        'ages_s': AGES, 'lead_s': LEAD, 'radii_m': RADII,
        'validation': validation,
        'sweep_tau_L0_s': sweep,
        'tau_L0_for_5pct_65m_entry_gain': roots,
        'convergence': conv,
        'limitations': [
            'Single frozen-geometry ground layer; the 10 km layer of L01 and its unpredictable signal are absent.',
            'Per-mode OU decorrelation with a closure-based tau(f); no calibrated site lifetime exists.',
            'Matched estimator: the predictor knows the true spectrum, wind and lifetimes.',
            'Helpers and main WFS share one layer and noise model from the pilot; no dome wake or enclosure effects.',
        ],
    }
    output['runtime_s'] = time.time() - t_start
    with args.output.open('x') as f:
        json.dump(output, f, indent=2, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    run()
