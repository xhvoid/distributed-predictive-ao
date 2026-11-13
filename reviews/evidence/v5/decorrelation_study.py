"""Exact population risk under comoving temporal decorrelation (project model M14 with
rho = exp(-dt/t_c) applied to every spline coefficient), P0 prior and main WFS otherwise.

Arms: main only; P0 narrow sector (virtual, 20.2 m); exterior upwind sector at 65 m
(36 deg, 8 x 0.5 m, outside the 58.5 m building proxy). All arms share one clock with
history ages chosen so that 65 m parcels can land in the 500 ms entry crescent.
Within-exposure decorrelation (1 ms) is neglected.
Usage: python -B decorrelation_study.py <project_root> <out.json>
"""
import json, sys, time
from pathlib import Path
import numpy as np
from scipy import sparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent_p0 import Spline, sensor, history_rows, RegionSpec, region_moments

root, out = Path(sys.argv[1]), Path(sys.argv[2])
prof = json.loads((root / "experiments/fixed_sector_pilot.json").read_text())
V, e, R = prof["wind_north_mps"], prof["exposure_s"], 19.5
AGES = [0.0, 0.05, 0.5, 1.0, 2.0, 2.999, 3.6, 3.8, 4.0, 4.2]
spl = Spline(prof["spline_components"], 108.0)
q, dh, spot, fill = 400, 0.5, 0.2, 0.35
main, _ = sensor(39.0, 65, 8, fill, q, dh, spot)
helper, _ = sensor(dh, 9, 1, fill, q, dh, spot)


def ring(r, c, w, n=8):
    a = np.deg2rad(c + (np.arange(n) / (n - 1) - 0.5) * w)
    return r * np.column_stack((np.cos(a), np.sin(a)))


ARMS = {"narrow_20p2": ring(20.2, 270, 36), "exterior_65m_up": ring(65.0, 270, 36), "exterior_65m_down": ring(65.0, 90, 36)}
blocks = {"main": (history_rows(spl.matrix, main, [0, 0], AGES, e, V), np.tile(np.repeat(main.sigma, 2), len(AGES)), len(main.sigma) * 2)}
for name, cen in ARMS.items():
    rows = [history_rows(spl.matrix, helper, c, AGES, e, V) for c in cen]
    blocks[name] = (sparse.vstack(rows, format="csr"), np.tile(np.repeat(helper.sigma, 2), len(AGES) * len(cen)), 2)


def row_ages(nrows, per_age, n_sensors=1):
    # rows are ordered (sensor, age, lenslet, axis) for helpers; (age, lenslet, axis) for main
    return np.tile(np.repeat(AGES, per_age), n_sensors)


spec = RegionSpec(R, V, AGES, e, np.linspace(-R, R, 9), {})
TC = [np.inf, 10.0, 4.0, 2.0, 1.0, 0.5, 0.25, 0.1]
res = {"ages_s": AGES, "t_c_s": [str(t) for t in TC], "leads": {}}
t0 = time.time()
for lead in (10, 100, 500):
    mo = region_moments(spl, None, spec, lead / 1000, hx=0.01)
    cols = mo["whole"].cols
    Q = {k: mo[k].scored(mo["whole"].mean) for k in ("whole", "physical")}
    tab = {}
    for arm in ["main"] + list(ARMS):
        parts = [("main", blocks["main"][0], blocks["main"][1], row_ages(0, blocks["main"][2]))]
        if arm != "main":
            parts.append((arm, blocks[arm][0], blocks[arm][1], row_ages(0, 2, 8)))
        A = sparse.vstack([p[1] for p in parts], format="csr")
        sig = np.concatenate([p[2] for p in parts])
        ag = np.concatenate([p[3] for p in parts])
        assert len(ag) == A.shape[0]
        Al = A[:, cols].toarray()
        G = (A @ A.T).toarray()
        tab[arm] = {}
        for tc in TC:
            rho_t = np.exp(-(lead / 1000 + ag) / tc)             # target-measurement correlation
            rho_m = np.exp(-np.abs(ag[:, None] - ag[None, :]) / tc)
            C = G * rho_m + np.diag(sig ** 2)
            Ae = Al * rho_t[:, None]
            S = Ae.T @ np.linalg.solve(C, Ae)
            tab[arm][str(tc)] = {k: float(np.trace(Qk) - np.sum(Qk * S)) for k, Qk in Q.items()}
    gains = {arm: {tc: {k: 100 * (1 - tab[arm][tc][k] / tab["main"][tc][k]) for k in Q} for tc in tab[arm]} for arm in ARMS}
    res["leads"][str(lead)] = {"mse": tab, "gain_vs_main_pct": gains}
    print(f"lead {lead} ms ({time.time()-t0:.0f}s)")
    for arm in ARMS:
        print("  ", arm, " ".join(f"tc={tc}: W{g['whole']:.2f}/P{g['physical']:.2f}" for tc, g in gains[arm].items()))
    print("   main-only RMSE phys:", " ".join(f"{tc}:{tab['main'][tc]['physical']**.5:.1f}" for tc in tab["main"]))
out.write_text(json.dumps(res, indent=1))
