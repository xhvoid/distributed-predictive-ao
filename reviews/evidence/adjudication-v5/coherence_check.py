"""Population coherence adjudication. Donor Python -B, one BLAS thread.

Share the project's specified optical row generator. Independently construct OU
covariances from innovations, whiten measurement blocks, and integrate the
future target by composite Gaussian quadrature with global piston removal.
There is no stochastic draw or import from previous review code.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[name] = '1'

import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import cholesky, solve_triangular
from scipy.optimize import brentq
from scipy.special import roots_legendre

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'experiments'))
from fixed_sector_pilot import FrozenBasis, instrument, sensor_rows
import shwfs_ao

PROFILE = ROOT / 'experiments/fixed_sector_pilot.json'
profile = json.loads(PROFILE.read_text())
radius = profile['main_aperture_m'] / 2
speed = profile['wind_north_mps']
short_ages = profile['exposure_end_ages_s']
long_ages = [0, .05, .5, 1, 2, 2.999, 3.6, 3.8, 4, 4.2]
registered_ms = profile['leads_ms']
extended_ms = [10, 100, 250, 500, 750, 1000, 1500, 2000, 3000]
regions = ('whole', 'physical_entry')
threshold = .05
basis = FrozenBasis(profile['spline_components'], 108.)
# 2 m component then 5 m component, each with independent standardized weights.
split = basis.grids[1][-1]


def sec_label(tc):
    return 'inf' if math.isinf(tc) else f'{tc:g}'


def gaussian_nodes(panels):
    """Composite four-point Legendre nodes on [0, 1]."""
    z, w = roots_legendre(4)
    return ((np.arange(panels)[:, None] + (1 + z) / 2) / panels).ravel(), np.tile(w, panels) / (2 * panels)


def spatial_samples(lead, region, panels):
    u, v = gaussian_nodes(panels)
    s = speed * lead
    # Split exactly where entrance-strip height first saturates the disk chord.
    kink = math.acos(min(1, s / (2 * radius)))
    edges = [-np.pi / 2, -kink, kink, np.pi / 2] if region == 'physical_entry' else [-np.pi / 2, np.pi / 2]
    parts, weights = [], []
    for left, right in zip(edges, edges[1:]):
        if right <= left:
            continue
        n = max(1, round(panels * (right - left) / np.pi))
        xfrac, wtheta = gaussian_nodes(n)
        theta = left + (right - left) * xfrac
        x, half = radius * np.sin(theta), radius * np.cos(theta)
        height = np.minimum(s, 2 * half) if region == 'physical_entry' else 2 * half
        y = -half[:, None] + height[:, None] * u - s
        parts.append(np.stack(np.broadcast_arrays(x[:, None], y), axis=-1).reshape(-1, 2))
        weights.append((wtheta[:, None] * (right - left) * half[:, None] * height[:, None] * v).ravel())
    weights = np.concatenate(weights)
    return basis.sample(np.concatenate(parts)), weights / weights.sum()


@dataclass
class SpatialMoment:
    reference: float
    mean: np.ndarray
    gram: sparse.coo_matrix


class Target:
    def __init__(self, lead, panels=16):
        self.lead = lead
        self.region = {}
        for region in regions:
            design, w = spatial_samples(lead, region, panels)
            mean = np.asarray(w @ design).ravel()
            if region == 'whole':
                self.piston = mean
            q = (design.T @ design.multiply(w[:, None])).tocsr()
            q.eliminate_zeros()
            reference = q.diagonal().sum() + self.piston @ self.piston - 2 * mean @ self.piston
            self.region[region] = SpatialMoment(float(reference), mean, q.tocoo())


def innovations(ages, tc):
    """Square-root representation of a unit-variance OU trajectory, oldest to newest."""
    times, inverse = np.unique(-np.asarray(ages), return_inverse=True)
    chol = np.zeros((len(times), len(times)))
    chol[0, 0] = 1
    for j, dt in enumerate(np.diff(times), 1):
        chol[j, :j] = np.exp(-dt / tc) * chol[j-1, :j]
        chol[j, j] = np.sqrt(-np.expm1(-2 * dt / tc))
    assert times[-1] == 0
    correlations = chol @ chol.T
    same_time = correlations[np.ix_(inverse, inverse)]
    to_issue = correlations[-1, inverse]
    return same_time, to_issue


def sector_centres(r):
    # Coordinates use the southern sector straddling its symmetry axis.
    angle = np.deg2rad(np.linspace(-18, 18, 8))
    return np.column_stack((r * np.sin(angle), -r * np.cos(angle)))


class DataModel:
    def __init__(self, ages, r):
        main, helper = instrument(profile, True), instrument(profile, False)
        p = dict(profile, exposure_end_ages_s=ages)
        main_rows = sensor_rows(basis, main, [0, 0], p)
        helpers = [sensor_rows(basis, helper, xy, p) for xy in sector_centres(r)]
        self.n_main = main_rows.shape[0]
        rows = sparse.vstack([main_rows, *helpers], format='csr')
        rows.eliminate_zeros()
        self.cols = np.unique(rows.indices)
        self.band = self.cols >= split
        self.all_to_local = np.full(basis.size, -1, dtype=int)
        self.all_to_local[self.cols] = np.arange(len(self.cols))
        self.H = rows[:, self.cols].toarray()
        self.grams = [(h @ h.T).toarray() for h in [rows[:, :split], rows[:, split:]]]
        self.ages = np.r_[np.repeat(ages, len(main[2])), np.tile(np.repeat(ages, len(helper[2])), 8)]
        self.sig = np.r_[np.tile(main[2], len(ages)), np.tile(helper[2], 8 * len(ages))]
        assert len(self.sig) == len(self.ages) == rows.shape[0]

    def fit(self, tc2, tc5):
        covariance = np.diag(self.sig ** 2)
        xcov = self.H.copy()
        for k, tc in enumerate((tc2, tc5)):
            temporal, cross_at_issue = innovations(self.ages, tc)
            covariance += self.grams[k] * temporal
            xcov[:, self.band == k] *= cross_at_issue[:, None]
        white = solve_triangular(cholesky(covariance, lower=True), xcov, lower=True)
        # The first block is the main information, the second is the orthogonal
        # helper innovation after conditioning on all main measurements.
        return Estimator(self, white[:self.n_main], white[self.n_main:], (tc2, tc5))


class Estimator:
    def __init__(self, model, main_white, increment_white, tcs):
        self.model = model
        self.explained = np.stack([main_white.T @ main_white, increment_white.T @ increment_white])
        self.tcs = np.array(tcs)

    def score(self, target, region):
        model = self.model
        spatial = target.region[region]
        q = spatial.gram
        i = model.all_to_local[q.row]
        j = model.all_to_local[q.col]
        valid = (i >= 0) & (j >= 0)
        i, j = i[valid], j[valid]
        rho = np.exp(-target.lead / self.tcs)[model.band.astype(int)]
        local_piston = target.piston[model.cols] * rho
        local_mean = spatial.mean[model.cols] * rho
        diag_term = self.explained[:, i, j] @ (q.data[valid] * rho[i] * rho[j])
        # tr(P Q) after subtracting the global pupil piston on each region.
        explained = diag_term + ((local_piston - 2 * local_mean) @ self.explained) @ local_piston
        main, increment = map(float, explained)
        ref = spatial.reference
        return {'reference_nm2': ref, 'main_skill': main/ref, 'augmented_skill': (main+increment)/ref,
                'gain_over_main_percent': 100 * increment / (ref-main)}


def interpolate(grid, values, log):
    for lo, hi, vlo, vhi in zip(grid, grid[1:], values, values[1:]):
        if vlo > threshold >= vhi:
            fn = np.log if log else lambda x: x
            return float(lo + (hi - lo) * (fn(threshold)-fn(vlo)) / (fn(vhi)-fn(vlo)))
    return None


def assess_horizons(panels):
    model = DataModel(short_ages, 20.2)
    grid = sorted(set(registered_ms + extended_ms + [3500, 3900, 4500, 5000, 6000]))
    targets = {ms: Target(ms/1000, panels) for ms in grid}
    summary = {}
    for tc in (np.inf, 4., 2., 1., .5, .25):
        estimator = model.fit(tc, tc)
        records = {ms: {r: estimator.score(targets[ms], r) for r in regions} for ms in grid}
        crossings = {}
        for region in regions:
            crossings[region] = {}
            for field in ('main_skill', 'augmented_skill'):
                series = [records[ms][region][field] for ms in grid]
                coarse = [records[ms][region][field] for ms in extended_ms]
                last = next((i for i, x in enumerate(coarse) if x <= threshold), len(coarse))
                turns = [i for i, (v0, v1) in enumerate(zip(series, series[1:])) if v0 > threshold >= v1]
                if not turns:
                    raise ValueError('No crossing through 6 seconds')
                i = turns[0]
                def distance(ms):
                    return estimator.score(Target(ms / 1000, panels), region)[field] - threshold
                root = brentq(distance, grid[i], grid[i+1], xtol=.01)
                crossings[region][field] = {'direct_root_ms': root,
                    'bracket_ms': [grid[i], grid[i+1]], 'v5_extended_grid_last_pass_ms': extended_ms[last-1] if last else None,
                    'v5_extended_grid_last_point_passing': last == len(coarse),
                    'logskill_linear_lead_interp_ms': interpolate(extended_ms, coarse, True),
                    'linear_skill_linear_lead_interp_ms': interpolate(extended_ms, coarse, False)}
        summary[sec_label(tc)] = {'skills': records, 'first_bracketed_crossing': crossings}
    return summary


def sensitivities(panels):
    target = Target(.5, panels)
    fine = Target(.5, 2 * panels)
    pairs = [(np.inf,np.inf), (10,10), (4,4), (2,2), (1,1), (.5,.5), (.25,.25), (.5,2), (.5,4), (1,4), (1,10), (1,np.inf), (4,1)]
    results = {}
    for r in (20.2,65.):
        model = DataModel(long_ages, r)
        rows = {}
        for tc2, tc5 in pairs:
            est = model.fit(tc2, tc5)
            pair = ','.join(map(sec_label,(tc2, tc5)))
            rows[pair] = {reg: est.score(target, reg) for reg in regions}
            rows[pair]['quadrature_refinement_change_gain_pp'] = {reg: est.score(fine, reg)['gain_over_main_percent'] - rows[pair][reg]['gain_over_main_percent'] for reg in regions}
        results[f'{r:g}m'] = rows
    return results


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New JSON file (existing files are protected)')
    parser.add_argument('--panels', type=int, default=16)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    donor = Path(shwfs_ao.__file__).resolve().parents[2]
    revision = subprocess.check_output(['git','-C',donor,'rev-parse','HEAD'], text=True).strip()
    assert revision == profile['donor_commit']
    assert not subprocess.check_output(['git','-C',donor,'status','--porcelain','--','src/shwfs_ao'])
    source_files = [PROFILE, ROOT/'experiments/fixed_sector_pilot.py', Path(__file__)]
    versions = {'python':platform.python_version(), 'numpy':np.__version__, 'scipy':scipy.__version__,
               'executable':sys.executable,'optics_donor':str(donor), 'donor_commit':revision}
    output = {'versions': versions, 'source_sha256': {str(p.relative_to(ROOT)):digest(p) for p in source_files},
              'random_draws':0, 'native_threads':1, 'quadrature_panels':args.panels,
              'horizon_ages_s': short_ages, 'sector_sensitivity_ages_s':long_ages,
              'sector_sensitivity_tc_order':'2 m pitch, 5 m pitch; independent OU coefficients per component',
              'spatial_basis':'project centered cubic cardinal splines, independent unit-normal coefficients; fixed knot phase',
              'clock':'Rows shutter-average transport (project two-node rule); OU factors evaluated at exposure end',
              'reference':'Zero forecast, global piston removed before restricting to the region, population limit',
              'limitation':'Deterministic threshold roots and grid prefixes use population skills, no joint lower confidence bands.'}
    output['500ms_sector_sensitivity'] = sensitivities(args.panels)
    output['narrow_population_horizons'] = assess_horizons(args.panels)
    with args.output.open('x') as f:
        json.dump(output, f, indent=2, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    run()
