"""Limit check for the P0 inflow contrast at 10 ms (physical entry region), population risk.

As g -> infinity the visible arm loses exactly the helper rows that the injected tilts touch.
Compare blind - visible(g = 6400) with blind - blind_without_{fresh rows}.
Usage: python -B limit_check_10ms.py <project_root>
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy import sparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent_p0 import Spline, Marks, sensor, history_rows, RegionSpec, region_moments

root = Path(sys.argv[1])
prof = json.loads((root / "experiments/fixed_sector_pilot.json").read_text())
V, e, ages, R = prof["wind_north_mps"], prof["exposure_s"], prof["exposure_end_ages_s"], 19.5
spl = Spline(prof["spline_components"], prof["basis_extent_m"])
main, _ = sensor(39.0, 65, 8, 0.35, 400, 0.5, 0.2)
helper, _ = sensor(0.5, 9, 1, 0.35, 400, 0.5, 0.2)
a = np.deg2rad(270 + (np.arange(8) / 7 - 0.5) * 36)
centres = 20.2 * np.column_stack((np.cos(a), np.sin(a)))
unit = Marks(centres, 1.0, 0.27, 0.45)
Hm = history_rows(spl.matrix, main, [0, 0], ages, e, V)
Hh = [history_rows(spl.matrix, helper, c, ages, e, V) for c in centres]
Jh = sparse.vstack([history_rows(unit.matrix, helper, c, ages, e, V) for c in centres], format="csr").toarray()
H = sparse.vstack([Hm] + Hh, format="csr")
sig = np.concatenate([np.tile(np.repeat(main.sigma, 2), len(ages))] + [np.tile(np.repeat(helper.sigma, 2), len(ages))] * 8)
nm = Hm.shape[0]
touched = np.abs(Jh).sum(axis=1) > 1e-9                      # helper rows that see any injected slope
age_of_row = np.tile(np.repeat(ages, 2), 8)
print("helper rows touched by marks, by exposure age:", {a_: int(touched[age_of_row == a_].sum()) for a_ in ages})
edges = np.linspace(-R, R, 9)
retained = {}
for lid in main.lenslet_ids:
    r_, c_ = lid.split("-r")[1].split("-c"); retained.setdefault(int(c_), []).append(int(r_))
spec = RegionSpec(R, V, ages, e, edges, retained)
mo = region_moments(spl, None, spec, 0.010, hx=0.01)
cols = mo["whole"].cols
Q = mo["physical"].scored(mo["whole"].mean)
Al = H[:, cols].toarray(); C = (H @ H.T).toarray() + np.diag(sig ** 2)


def risk(keep):
    A = Al[keep]; S = A.T @ np.linalg.solve(C[np.ix_(keep, keep)], A)
    return float(np.trace(Q) - np.sum(Q * S))


allrows = np.arange(H.shape[0])
blind = risk(allrows)
keep_untouched = np.concatenate([np.arange(nm), nm + np.flatnonzero(~touched)])
print(f"blind {blind:.2f}  main-only {risk(np.arange(nm)):.2f}  blind minus touched helper rows {risk(keep_untouched):.2f}")
print(f"blind - (blind without touched rows) = {blind - risk(keep_untouched):.2f} nm^2  (compare g=6400 sweep value -72.51)")

# Correct limit: with 2 tilt parameters per mark seen by 4 helper rows (ages 0 and 0.05 s), an
# infinitely strong injection removes only the 16-dimensional range of J, not the 32 touched rows.
J = np.vstack([np.zeros((nm, Jh.shape[1])), Jh])
U, s, _ = np.linalg.svd(J, full_matrices=True)
rank = int(np.sum(s > 1e-9 * s.max()))
N = U[:, rank:]                                               # orthogonal complement of range(J)
A = N.T @ Al; Cn = N.T @ C @ N
proj = float(np.trace(Q) - np.sum(Q * (A.T @ np.linalg.solve(Cn, A))))
print(f"rank(J) = {rank}; blind - (blind with range(J) projected out) = {blind - proj:.2f} nm^2 (sweep at g=6400: -72.51)")
