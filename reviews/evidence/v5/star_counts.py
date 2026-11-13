"""Bright-star counts around random field centres, from Gaia DR3.

Usage: python -B star_counts.py <out.json>

Queries the ESA Gaia archive TAP service (table gaiadr3.gaia_source) with curl,
for cones of 15 arcmin radius at a grid of galactic positions, and counts stars
brighter than G = 11, 12, 13 and 14 within 5, 10 and 15 arcmin of the centre.

Source: Gaia Collaboration, Vallenari et al. (2023), A&A 674, A1, Gaia Data
Release 3; archive https://gea.esac.esa.int/archive/. G is a broad
(~330-1050 nm) band; for typical field stars V - G is about 0 to +0.5 mag.
"""
import csv
import io
import json
import subprocess
import sys
import time
from datetime import datetime, timezone

import numpy as np

TAP = "https://gea.esac.esa.int/tap-server/tap/sync"
RADIUS_DEG = 0.25
MAGS = (11, 12, 13, 14)
RADII_ARCMIN = (5, 10, 15)
PAIR_MAGS = (11, 12, 13)
PAIR_BANDS = ((0.5, 1.0), (1.0, 3.0), (3.0, 8.0), (8.0, 30.0))

# ICRS -> galactic rotation (Hipparcos and Tycho Catalogues, ESA 1997, Vol. 1, Sect. 1.5.3).
A = np.array([[-0.0548755604162154, -0.8734370902348850, -0.4838350155487132],
              [+0.4941094278755837, -0.4448296299600112, +0.7469822444972189],
              [-0.8676661490190047, -0.1980763734312015, +0.4559837761750669]])


def gal_to_icrs(l_deg, b_deg):
    l, b = np.radians(l_deg), np.radians(b_deg)
    g = np.array([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)])
    x, y, z = A.T @ g
    return float(np.degrees(np.arctan2(y, x)) % 360.0), float(np.degrees(np.arcsin(z)))


def query(ra, dec):
    adql = ("SELECT ra, dec, l, b, phot_g_mean_mag FROM gaiadr3.gaia_source "
            f"WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra:.6f},{dec:.6f},{RADIUS_DEG})) "
            f"AND phot_g_mean_mag < {max(MAGS)}")
    for attempt in range(3):
        r = subprocess.run(["curl", "-sS", "--max-time", "120", TAP,
                            "--data-urlencode", "REQUEST=doQuery",
                            "--data-urlencode", "LANG=ADQL",
                            "--data-urlencode", "FORMAT=csv",
                            "--data-urlencode", f"QUERY={adql}"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.startswith("ra,"):
            rows = list(csv.DictReader(io.StringIO(r.stdout)))
            return adql, rows
        time.sleep(3)
    raise RuntimeError(f"query failed at ra={ra}, dec={dec}: {r.stderr[:300]} {r.stdout[:300]}")


def separation_arcmin(ra0, dec0, ra, dec):
    ra0, dec0, ra, dec = map(np.radians, (ra0, dec0, ra, dec))
    c = np.sin(dec0) * np.sin(dec) + np.cos(dec0) * np.cos(dec) * np.cos(ra - ra0)
    return np.degrees(np.arccos(np.clip(c, -1, 1))) * 60.0


fields = [(0.0, 90.0), (0.0, -90.0)]
for i, babs in enumerate((60.0, 45.0, 30.0, 20.0, 10.0)):
    for k, l in enumerate(range(0, 360, 45)):
        sign = 1.0 if (k + i) % 2 == 0 else -1.0
        fields.append((float(l), sign * babs))

out = {"source": {"catalogue": "Gaia DR3, gaiadr3.gaia_source",
                  "reference": "Gaia Collaboration, Vallenari et al. 2023, A&A 674, A1",
                  "service": TAP,
                  "queried_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "band": "Gaia G (phot_g_mean_mag)"},
       "radius_query_deg": RADIUS_DEG, "fields": []}
example_adql = None
for l, b in fields:
    ra, dec = gal_to_icrs(l, b)
    adql, rows = query(ra, dec)
    example_adql = example_adql or adql
    g = np.array([float(r["phot_g_mean_mag"]) for r in rows])
    sep = separation_arcmin(ra, dec, np.array([float(r["ra"]) for r in rows]),
                            np.array([float(r["dec"]) for r in rows]))
    bvals = np.array([float(r["b"]) for r in rows])
    counts = {f"<{rad}'": {f"G<{m}": int(np.sum((g < m) & (sep <= rad))) for m in MAGS}
              for rad in RADII_ARCMIN}
    # Star pairs inside the 15' field, by pair separation (SLODAR needs pairs; Wilson 2002, Eqs. 1-2).
    ra_all = np.array([float(r["ra"]) for r in rows])
    dec_all = np.array([float(r["dec"]) for r in rows])
    pairs = {}
    for m in PAIR_MAGS:
        idx = np.where((g < m) & (sep <= 15.0))[0]
        if len(idx) > 1:
            i1, i2 = np.triu_indices(len(idx), 1)
            d = separation_arcmin(ra_all[idx][i1], dec_all[idx][i1], ra_all[idx][i2], dec_all[idx][i2])
        else:
            d = np.array([])
        pairs[f"G<{m}"] = {f"{lo:g}-{hi:g}'": int(np.sum((d >= lo) & (d < hi))) for lo, hi in PAIR_BANDS}
    out["fields"].append({"l": l, "b": b, "ra": ra, "dec": dec,
                          "returned_b_range": [float(bvals.min()), float(bvals.max())] if len(rows) else None,
                          "counts": counts, "pairs_within_15arcmin": pairs})
    print(f"l={l:5.1f} b={b:6.1f}: " + "  ".join(
        f"{rad}': " + "/".join(str(counts[f'<{rad}\''][f'G<{m}']) for m in MAGS) for rad in RADII_ARCMIN),
        flush=True)
out["example_adql"] = example_adql

summary = {}
for babs in (90.0, 60.0, 45.0, 30.0, 20.0, 10.0):
    sel = [f for f in out["fields"] if abs(f["b"]) == babs]
    row = {}
    for rad in RADII_ARCMIN:
        for m in MAGS:
            v = np.array([f["counts"][f"<{rad}'"][f"G<{m}"] for f in sel])
            row[f"<{rad}' G<{m}"] = {"median": float(np.median(v)), "min": int(v.min()), "max": int(v.max()),
                                     "fraction_of_fields_with_at_least_3": float(np.mean(v >= 3))}
    prow = {}
    for m in PAIR_MAGS:
        for lo, hi in PAIR_BANDS:
            key = f"{lo:g}-{hi:g}'"
            v = np.array([f["pairs_within_15arcmin"][f"G<{m}"][key] for f in sel])
            prow[f"G<{m} pairs {key}"] = {"median": float(np.median(v)), "min": int(v.min()), "max": int(v.max())}
    summary[f"|b|={babs:g}"] = {"n_fields": len(sel), "stats": row, "pair_stats": prow}
out["summary_by_abs_b"] = summary

with open(sys.argv[1], "w") as fh:
    json.dump(out, fh, indent=2)
