"""Band lifetime ratio under a von Karman velocity spectrum, and its effect on the LMMSE gain.

Kolmogorov's tau ~ l^(2/3) holds only for l << L0. The pilot prior's bands are
white coefficients on cubic B-spline lattices, so their variance sits at
wavelengths of several pitches, near the L01 outer scale. This script

1. computes each band's radial variance weight from its exact 2D PSD,
   amp^2 p^2 sinc^8(fx p) sinc^8(fy p), with k = 2 pi |f|;
2. computes tau(k) from E(k) ~ k^4 (k^2 + k0^2)^(-17/6), k0 = 2 pi / L0, by three closures
     local    tau = (k^3 E)^(-1/2)
     strain   tau = (int_0^k p^2 E dp)^(-1/2)
     sweeping tau = 1 / (k sqrt(int_0^k E dp))
   and defines a band lifetime as the inverse variance-weighted mean rate (initial decay);
3. feeds t_c(5 m) = ratio * t_c(2 m) into the unchanged v5 adjudication LMMSE.

Lifetimes beyond L0 are a closure extrapolation, not established turbulence physics.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lifetime_scaling as ls  # imports coherence_check (single-thread BLAS) first
cc = ls.cc

import numpy as np
from scipy.integrate import cumulative_trapezoid

L0_GRID = [5., 10., 15., 25., 50., 100., math.inf]
L0_LMMSE = [10., 25., 50.]
CLOSURES = ('local', 'strain', 'sweeping')
TC2_GRID = [1., 2., 4.]


def band_weights():
    f1 = np.linspace(-1.5, 1.5, 1201)
    fx, fy = np.meshgrid(f1, f1, indexing='ij')
    fr = np.hypot(fx, fy)
    edges = np.linspace(0, 1.5, 601)
    kc = 2 * np.pi * 0.5 * (edges[1:] + edges[:-1])
    weights, summary = [], []
    for comp in cc.profile['spline_components']:
        p, a = comp['pitch_m'], comp['coefficient_rms_nm']
        psd = a**2 * p**2 * np.sinc(fx * p)**8 * np.sinc(fy * p)**8
        w, _ = np.histogram(fr, bins=edges, weights=psd)
        w = w / w.sum()
        weights.append(w)
        median_k = kc[np.searchsorted(np.cumsum(w), 0.5)]
        summary.append({'pitch_m': p, 'median_wavelength_m': 2 * np.pi / median_k,
                        'mean_k_wavelength_m': 2 * np.pi / float(w @ kc)})
    return kc, weights, summary


def band_ratio(kc, weights, L0, closure):
    k = np.linspace(1e-6, kc.max() * 1.01, 200001)
    if math.isinf(L0):
        if closure == 'sweeping':
            return None  # needs a finite energy-containing scale
        energy = k**(-5 / 3)
    else:
        energy = k**4 * (k**2 + (2 * np.pi / L0)**2)**(-17 / 6)
    # Every tau is evaluated on k[1:], where the cumulative integrals are defined.
    if closure == 'local':
        tau = (k[1:]**3 * energy[1:])**-0.5
    elif closure == 'strain':
        tau = cumulative_trapezoid(k**2 * energy, k)**-0.5
    else:
        tau = 1 / (k[1:] * np.sqrt(cumulative_trapezoid(energy, k)))
    rate = 1 / np.interp(kc, k[1:], tau)
    r2, r5 = (float(np.nansum(w * rate)) for w in weights)
    return r2 / r5


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New JSON file (existing files are protected)')
    parser.add_argument('--panels', type=int, default=16)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')

    kc, weights, bands = band_weights()
    ratios = {f'{L0:g}': {c: band_ratio(kc, weights, L0, c) for c in CLOSURES} for L0 in L0_GRID}

    target = cc.Target(ls.LEAD_S, args.panels)
    lmmse = {}
    for r in ls.RADII:
        model = cc.DataModel(cc.long_ages, r)
        rows = {}
        for L0 in L0_LMMSE:
            for c in CLOSURES:
                ratio = ratios[f'{L0:g}'][c]
                entry = {f'{tc2:g}': model.fit(tc2, tc2 * ratio).score(target, 'physical_entry')['gain_over_main_percent']
                         for tc2 in TC2_GRID}
                tc2_req = ls.solve_tc2(model, target, ratio, 'physical_entry', 5.0)
                rows[f'L0={L0:g},{c}'] = {'ratio': ratio, 'entry_gain_percent_by_tc2_s': entry,
                                          'tc5_s_for_5pct_entry': None if tc2_req is None else tc2_req * ratio}
        lmmse[f'{r:g}m'] = rows

    sources = [Path(__file__).resolve(), Path(ls.__file__).resolve(), Path(cc.__file__).resolve(), cc.PROFILE]
    output = {
        'source_sha256': {str(p.relative_to(cc.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
        'band_spectra': bands,
        'velocity_spectrum': 'von Karman E(k) ~ k^4 (k^2+k0^2)^(-17/6), k0 = 2 pi / L0; L0 = inf is Kolmogorov',
        'band_lifetime_definition': 'inverse variance-weighted mean decorrelation rate over the band PSD',
        'tc5_over_tc2': ratios,
        'lmmse_500ms': lmmse,
        'limitations': [
            'The spatial prior stays the pilot spline prior; only the lifetime ratio follows von Karman.',
            'One lifetime per band; the slow low-k tail inside each band is averaged away.',
            'Velocity and optical outer scales are taken equal; lifetimes at scales beyond L0 are closure extrapolations.',
        ],
    }
    with args.output.open('x') as f:
        json.dump(output, f, indent=2, allow_nan=False)
        f.write('\n')


if __name__ == '__main__':
    run()
