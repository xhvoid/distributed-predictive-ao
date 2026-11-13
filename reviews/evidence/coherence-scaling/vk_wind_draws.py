"""ESO ten-layer LMMSE with wind directions drawn from Antofagasta soundings.

Donor Python -B. Uses vk_layers.py unchanged. Cn2 fractions, heights, wind speeds, r0 and L0 are the donor's packaged
ESO E-ELT DRM profile; only the directions of the nine upper layers change. The helper sector stays upwind of the
ground layer, so only directions relative to the ground wind matter.

Three direction ensembles, 16 draws each:
  sounding_ground_north   upper layers from one sounding (igra_winds.json); ground wind from due north
                          (ESO Paranal night-time statistics: 74% from the north sector)
  sounding_ground_follows upper layers from the same sounding; ground wind takes the direction of the 600 m layer
  independent_uniform     every upper layer independently uniform in [0, 360) deg (seeded)
"""
import argparse
import hashlib
import json
import math
import multiprocessing as mp
from pathlib import Path
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vk_layers as vl
from vk_layers import LAGS, LEAD, L0_PHASE, Radial, cc, combine, evaluate, lifetime, pick, reference, tables, task

TAUS = [8., 32., math.inf]
SETS = ['65m_common', '65m_steered', '20.2m_common']
SEED = 20261113


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--workers', type=int, default=6)
    parser.add_argument('--draws', type=int, default=16)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    from shwfs_ao.io.turbulence_profiles import eso_elt_turbulence_profile
    prof = eso_elt_turbulence_profile()
    layers = prof.layers
    winds = json.loads((HERE / 'igra_winds.json').read_text())
    met = np.array(winds['draws']['from_deg'])[:args.draws]            # (draws, 9), direction the wind comes from
    rng = np.random.default_rng(SEED)
    # simulation frame: ground layer moves toward +y; donor angles are counter-clockwise from +x
    ensembles = {
        'sounding_ground_north': 90. - met,
        'sounding_ground_follows': 90. - (met - met[:, :1]),
        'independent_uniform': rng.uniform(0., 360., size=met.shape),
    }

    t0 = time.time()
    radial = Radial(8., 5e-4, rmax=340.)
    f = radial.f
    unit = np.array([tables(radial, prof.r0_m, L0_PHASE, lifetime(f, tau, L0_PHASE, closure='local')) for tau in TAUS])
    spec = {'n_nodes': 6, 'n_theta': 16, 'panels': 10, 'sets': SETS, 'entry_shift': layers[0].wind_speed_m_per_s * LEAD}
    ref = reference(spec, radial.r, unit[-1, LAGS.index(0.)])

    jobs = [('ground', 'blocks', spec, (0., 0., layers[0].wind_speed_m_per_s), radial.r, unit * layers[0].cn2_fraction)]
    for name, dirs in ensembles.items():
        for d in range(len(dirs)):
            for k in range(1, 10):
                a = math.radians(dirs[d, k - 1])
                s = layers[k].wind_speed_m_per_s
                jobs.append((f'{name}|{d}|{k}', 'blocks', spec, (layers[k].altitude_m, s * math.cos(a), s * math.sin(a)),
                             radial.r, unit * layers[k].cn2_fraction))
    print(f'{len(jobs)} jobs ({time.time() - t0:.0f}s)', flush=True)

    ground, pending, waiting, results = None, {}, {}, {name: {} for name in ensembles}

    def finish(name, d, upper):
        row = {}
        for m, tau in enumerate(TAUS):
            block = combine([ground[m], upper[m]])
            res = evaluate(spec, block, block, ref)
            row['frozen' if math.isinf(tau) else f'{tau:g}'] = {
                s: {reg: res[s][reg]['gain_over_main_percent'] for reg in vl.REGIONS} for s in SETS}
            row.setdefault('main_skill_entry', {})['frozen' if math.isinf(tau) else f'{tau:g}'] = res[SETS[0]]['physical_entry']['main_skill']
        results[name][d] = row
        print(f'  {name} draw {d}: 65m frozen {row["frozen"]["65m_common"]["physical_entry"]:.2f}%, '
              f'20.2m frozen {row["frozen"]["20.2m_common"]["physical_entry"]:.2f}% ({time.time() - t0:.0f}s)', flush=True)

    with mp.get_context('spawn').Pool(args.workers) as pool:
        for tag, blocks in pool.imap(task, jobs, chunksize=1):
            parts = [pick(blocks, m) for m in range(len(TAUS))]
            if tag == 'ground':
                ground = parts
                continue
            name, d, k = tag.split('|')
            key = (name, int(d))
            count, acc = pending.get(key, (0, None))
            acc = parts if acc is None else [combine([a, b]) for a, b in zip(acc, parts)]
            pending[key] = (count + 1, acc)
            if count + 1 == 9:
                finish(name, int(d), pending.pop(key)[1])

    def summary(name, tau, s, reg='physical_entry'):
        v = np.array([results[name][d][tau][s][reg] for d in sorted(results[name])])
        return {'median': float(np.median(v)), 'mean': float(v.mean()), 'min': float(v.min()), 'max': float(v.max()),
                'q25': float(np.quantile(v, .25)), 'q75': float(np.quantile(v, .75)), 'fraction_at_least_5pct': float(np.mean(v >= 5))}

    out = {
        'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (Path(__file__).resolve(), HERE / 'vk_layers.py', HERE / 'igra_winds.json')},
        'runtime_s': time.time() - t0, 'seed_independent_uniform': SEED, 'random_draws': 'direction ensembles only',
        'profile': 'donor eso_elt_drm_ten_layer; published fractions, heights and speeds; r0 = 0.13 m, L0 = 25 m',
        'lifetime': 'all layers share tau_L0; local closure, capped, velocity outer scale 25 m',
        'tau_L0_s': [None if math.isinf(t) else t for t in TAUS],
        'sounding_dates': winds['draws']['dates'][:args.draws],
        'directions_sim_deg_ccw_from_x': {k: np.mod(v, 360).round(1).tolist() for k, v in ensembles.items()},
        'summary_entry_gain_percent': {name: {tau: {s: summary(name, tau, s) for s in SETS} for tau in ('8', '32', 'frozen')}
                                       for name in ensembles},
        'summary_whole_gain_percent': {name: {tau: {s: summary(name, tau, s, 'whole') for s in SETS} for tau in ('8', '32', 'frozen')}
                                       for name in ensembles},
        'per_draw': {name: [results[name][d] for d in sorted(results[name])] for name in ensembles},
    }
    with args.output.open('x') as fh:
        json.dump(out, fh, indent=1, allow_nan=False)
        fh.write('\n')


if __name__ == '__main__':
    run()
