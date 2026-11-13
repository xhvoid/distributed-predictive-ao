"""Joint wind-direction statistics above Antofagasta at the ESO ten-layer heights.

Input: NOAA IGRA v2 period-of-record file for station CIM00085442 (Antofagasta, 23.45 S, 70.45 W, 112 m),
about 130 km north of Cerro Paranal. Run with `python -I igra_winds.py data-igra/CIM00085442-data.txt out.json`.

For every sounding the horizontal wind vector is interpolated linearly in height to the nine upper ESO layers,
placed at Paranal's altitude (2635 m) plus the ESO height. The ground layer is not observed by this station.
Directions follow the meteorological convention (degrees clockwise from north, the direction the wind comes from).
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

SITE_ALTITUDE_M = 2635.
ESO_UPPER_M = [600., 1200., 2500., 5000., 9000., 11500., 12800., 14500., 18500.]
YEARS = (2000, 2026)
MIN_SPEED = 0.5      # m/s; direction is undefined below this
DRAWS = 16
SEED = 20261113


def soundings(path):
    header, rows = None, []
    with open(path, encoding='ascii', errors='replace') as fh:
        for line in fh:
            if line.startswith('#'):
                if header is not None:
                    yield header, rows
                header, rows = (int(line[13:17]), int(line[18:20]), int(line[21:23]), int(line[24:26])), []
            else:
                try:
                    rows.append((int(line[9:15]), int(line[16:21]), int(line[40:45]), int(line[46:51])))
                except ValueError:
                    continue
    if header is not None:
        yield header, rows


def layer_winds(rows, heights):
    """(u_east, v_north) of the air motion at each height, or None when the sounding does not span them."""
    a = np.array(rows, float)
    if len(a) < 4:
        return None
    press, gph, wdir, wspd = a.T
    known = (press > 0) & (gph > -8000)
    z = np.where(gph > -8000, gph, np.nan)
    if known.sum() >= 2:
        order = np.argsort(-press[known])
        logp, zk = np.log(press[known][order]), gph[known][order]
        fill = np.isnan(z) & (press > 0)
        inside = fill & (np.log(np.where(press > 0, press, 1)) <= logp[0]) & (np.log(np.where(press > 0, press, 1)) >= logp[-1])
        z[inside] = np.interp(-np.log(press[inside]), -logp, zk)
    ok = np.isfinite(z) & (wdir >= 0) & (wdir <= 360) & (wspd >= 0)
    if ok.sum() < 4:
        return None
    z, d, s = z[ok], np.deg2rad(wdir[ok]), wspd[ok] / 10.
    order = np.argsort(z)
    z, d, s = z[order], d[order], s[order]
    z, first = np.unique(z, return_index=True)
    d, s = d[first], s[first]
    if z[0] > heights[0] or z[-1] < heights[-1]:
        return None
    # largest gap between wind levels bracketing each target must stay moderate
    idx = np.searchsorted(z, heights)
    if np.any(z[np.minimum(idx, len(z) - 1)] - z[np.maximum(idx - 1, 0)] > 3000.):
        return None
    u, v = -s * np.sin(d), -s * np.cos(d)
    return np.column_stack((np.interp(heights, z, u), np.interp(heights, z, v)))


def circ_corr(a, b):
    """Jammalamadaka-SenGupta circular correlation coefficient (angles in rad)."""
    ma = np.angle(np.exp(1j * a).mean())
    mb = np.angle(np.exp(1j * b).mean())
    sa, sb = np.sin(a - ma), np.sin(b - mb)
    return float((sa * sb).sum() / np.sqrt((sa ** 2).sum() * (sb ** 2).sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists')
    heights = SITE_ALTITUDE_M + np.array(ESO_UPPER_M)
    total, kept, dates = 0, [], []
    for (year, month, day, hour), rows in soundings(args.data):
        if not YEARS[0] <= year <= YEARS[1]:
            continue
        total += 1
        w = layer_winds(rows, heights)
        if w is None or np.any(np.hypot(w[:, 0], w[:, 1]) < MIN_SPEED):
            continue
        kept.append(w)
        dates.append(f'{year:04d}-{month:02d}-{day:02d}T{hour:02d}')
    W = np.array(kept)                                   # (n, 9, 2)
    speed = np.hypot(W[..., 0], W[..., 1])
    toward = np.arctan2(W[..., 0], W[..., 1])            # direction of motion, clockwise from north
    met = np.mod(toward + np.pi, 2 * np.pi)              # direction the wind comes from
    n, L = met.shape

    per_layer = []
    for k in range(L):
        z = np.exp(1j * met[:, k]).mean()
        per_layer.append({'eso_height_m': ESO_UPPER_M[k], 'altitude_asl_m': float(heights[k]),
                          'mean_from_deg': float(np.rad2deg(np.angle(z)) % 360), 'resultant_length': float(abs(z)),
                          'circular_std_deg': float(np.rad2deg(np.sqrt(-2 * np.log(abs(z))))),
                          'median_speed_mps': float(np.median(speed[:, k]))})
    corr = [[circ_corr(met[:, i], met[:, j]) for j in range(L)] for i in range(L)]

    def absdiff(i, j, a=met):
        return np.abs(np.rad2deg(np.angle(np.exp(1j * (a[:, i] - a[:, j])))))

    med = [[float(np.median(absdiff(i, j))) for j in range(L)] for i in range(L)]
    rng = np.random.default_rng(SEED)
    shuffled = np.column_stack([rng.permutation(met[:, k]) for k in range(L)])     # keeps marginals, breaks pairing
    med_shuffled = [[float(np.median(absdiff(i, j, shuffled))) for j in range(L)] for i in range(L)]
    frac30 = [float(np.mean(absdiff(k, k + 1) < 30)) for k in range(L - 1)]
    frac30_shuffled = [float(np.mean(absdiff(k, k + 1, shuffled) < 30)) for k in range(L - 1)]

    pick = np.sort(rng.choice(n, size=DRAWS, replace=False))
    out = {
        'source': {'station': 'CIM00085442 Antofagasta', 'archive': 'NOAA NCEI IGRA v2 period-of-record',
                   'file_sha256': hashlib.sha256(args.data.read_bytes()).hexdigest(), 'years': YEARS,
                   'soundings_in_years': total, 'soundings_spanning_all_layers': n,
                   'launch_hours_utc': sorted({d[-2:] for d in dates})},
        'heights': {'site_altitude_m': SITE_ALTITUDE_M, 'eso_upper_layers_m': ESO_UPPER_M},
        'per_layer': per_layer,
        'circular_correlation': corr,
        'median_abs_direction_difference_deg': med,
        'median_abs_direction_difference_deg_if_layers_shuffled': med_shuffled,
        'adjacent_layers_within_30deg_fraction': frac30,
        'adjacent_layers_within_30deg_fraction_if_shuffled': frac30_shuffled,
        'independent_uniform_reference': {'median_abs_difference_deg': 90., 'within_30deg_fraction': 1 / 6},
        'draws': {'seed': SEED, 'dates': [dates[i] for i in pick],
                  'from_deg': np.rad2deg(met[pick]).round(1).tolist(), 'speed_mps': speed[pick].round(1).tolist()},
    }
    with args.output.open('x') as fh:
        json.dump(out, fh, indent=1)
        fh.write('\n')


if __name__ == '__main__':
    main()
