"""Scale-dependent comoving lifetimes for the two spline bands. Donor Python -B, one BLAS thread.

Reuses the adjudication model in ../adjudication-v5/coherence_check.py unchanged
(exact LMMSE, OU decorrelation per band, population limit, no random draws).
The only new ingredient is a physical tie between the two band lifetimes:

    t_c(5 m) = t_c(2 m) * (5/2)**p

  p = 0    equal lifetimes (the single-t_c M14 case)
  p = 2/3  Kolmogorov inertial-range eddy turnover, tau ~ l**(2/3) eps**(-1/3)
  p = 1    random sweeping of small eddies by large-eddy velocity, tau ~ l / u'
  ratio 10 is also run, because the v5 review's optimistic row (1 s / 10 s) uses it.

Band scale is taken proportional to spline pitch, so only the pitch ratio 2.5
enters. Absolute t_c(2 m) is swept because no site value is calibrated.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'adjudication-v5'))
import coherence_check as cc  # sets single-thread BLAS before numpy import

import numpy as np
import scipy
from scipy.optimize import brentq

PITCH_RATIO = 5 / 2
SCALINGS = {
    'equal_p0': 1.0,
    'kolmogorov_p2/3': PITCH_RATIO ** (2 / 3),
    'sweeping_p1': PITCH_RATIO,
    'ratio10_review_optimistic': 10.0,
}
TC2_GRID = [0.25, 0.5, 1, 2, 4, 8, 16, 32, math.inf]
RADII = (20.2, 65.)
LEAD_S = 0.5
# Spot checks against the stored adjudication output (same ages, lead, panels).
REPRO_PAIRS = [(math.inf, math.inf), (1, 1), (1, 4), (1, 10), (4, 4)]


def label(x):
    return cc.sec_label(x)


def solve_tc2(model, target, ratio, region, goal):
    """Smallest t_c(2 m) whose gain reaches `goal` percent, by root-solve in log t_c."""
    def gap(log_tc2):
        tc2 = math.exp(log_tc2)
        return model.fit(tc2, tc2 * ratio).score(target, region)['gain_over_main_percent'] - goal
    lo, hi = math.log(0.05), math.log(2000.)
    if gap(hi) < 0:
        return None
    if gap(lo) >= 0:
        return 0.05
    return math.exp(brentq(gap, lo, hi, xtol=1e-4))


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New JSON file (existing files are protected)')
    parser.add_argument('--panels', type=int, default=16)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')

    donor = Path(cc.shwfs_ao.__file__).resolve().parents[2]
    revision = subprocess.check_output(['git', '-C', donor, 'rev-parse', 'HEAD'], text=True).strip()
    assert revision == cc.profile['donor_commit']
    assert not subprocess.check_output(['git', '-C', donor, 'status', '--porcelain', '--', 'src/shwfs_ao'])

    stored = json.loads((HERE.parent / 'adjudication-v5/coherence_check.json').read_text())['500ms_sector_sensitivity']
    target = cc.Target(LEAD_S, args.panels)
    results, repro, required = {}, {}, {}
    for r in RADII:
        key = f'{r:g}m'
        model = cc.DataModel(cc.long_ages, r)

        repro[key] = {}
        for tc2, tc5 in REPRO_PAIRS:
            pair = f'{label(tc2)},{label(tc5)}'
            got = model.fit(tc2, tc5).score(target, 'physical_entry')['gain_over_main_percent']
            want = stored[key][pair]['physical_entry']['gain_over_main_percent']
            repro[key][pair] = {'recomputed': got, 'stored': want, 'abs_diff_pp': abs(got - want)}
            assert abs(got - want) < 1e-6, (key, pair, got, want)

        results[key] = {}
        for name, ratio in SCALINGS.items():
            rows = {}
            for tc2 in TC2_GRID:
                tc5 = tc2 * ratio
                est = model.fit(tc2, tc5)
                rows[label(tc2)] = {'tc5_s': None if math.isinf(tc5) else tc5,
                                    **{reg: est.score(target, reg) for reg in cc.regions}}
            results[key][name] = rows

        frozen = results[key]['equal_p0']['inf']['physical_entry']['gain_over_main_percent']
        goals = {'5pct': 5.0, 'half_frozen': frozen / 2}
        required[key] = {
            name: {g: solve_tc2(model, target, ratio, 'physical_entry', v) for g, v in goals.items()}
            for name, ratio in SCALINGS.items()}
        required[key]['goals_percent'] = goals

    source_files = [Path(cc.__file__).resolve(), Path(__file__).resolve(),
                    cc.PROFILE, cc.ROOT / 'experiments/fixed_sector_pilot.py']
    output = {
        'versions': {'python': platform.python_version(), 'numpy': np.__version__, 'scipy': scipy.__version__,
                     'executable': sys.executable, 'optics_donor': str(donor), 'donor_commit': revision},
        'source_sha256': {str(p.relative_to(cc.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in source_files},
        'random_draws': 0, 'quadrature_panels': args.panels, 'lead_s': LEAD_S, 'ages_s': cc.long_ages,
        'pitch_ratio': PITCH_RATIO, 'tc5_over_tc2': SCALINGS,
        'metric': 'gain_over_main_percent = helper increment / main-only residual, population limit',
        'reproduction_of_adjudication_v5': repro,
        'sweep': results,
        'required_tc2_s_for_entry_gain': required,
        'limitations': [
            'Two spline bands only; a continuous scale-dependent lifetime is not represented.',
            'Inertial-range scalings are heuristics; ground-layer and dome-wake air need not be inertial.',
            'Matched estimator: the predictor knows the true lifetimes.',
            'Single frozen ground layer, fixed wind vector, the pilot priors and photon budget.',
        ],
    }
    with args.output.open('x') as f:
        json.dump(output, f, indent=2, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    run()
