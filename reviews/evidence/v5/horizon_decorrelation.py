"""Population h_use under comoving decorrelation (M14-style rho = exp(-dt/t_c) on every coefficient).

P0 prior, P0 exposure ages, 8x8 main WFS, narrow 20.2 m sector; exact LMMSE with matched t_c.
skill = 1 - MSE / MSE_reference, reference = piston-removed prior MSE on the same region
(telemetry-free mean target, population limit). Threshold 0.05 as in docs/simulation-roadmap.md L175.
No sampling error: this is the population limit of the registered rule, on an extended lead grid.
Usage: python -B horizon_decorrelation.py <project_root> <out.json>
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy import sparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent_p0 import Spline, sensor, history_rows, RegionSpec, region_moments

root, out = Path(sys.argv[1]), Path(sys.argv[2])
prof = json.loads((root / "experiments/fixed_sector_pilot.json").read_text())
V, e, ages, R = prof["wind_north_mps"], prof["exposure_s"], prof["exposure_end_ages_s"], 19.5
spl = Spline(prof["spline_components"], 108.0)
q, dh, spot, fill = 400, 0.5, 0.2, 0.35
main, _ = sensor(39.0, 65, 8, fill, q, dh, spot)
helper, _ = sensor(dh, 9, 1, fill, q, dh, spot)
a = np.deg2rad(270 + (np.arange(8) / 7 - 0.5) * 36)
centres = 20.2 * np.column_stack((np.cos(a), np.sin(a)))
Hm = history_rows(spl.matrix, main, [0, 0], ages, e, V)
Hh = sparse.vstack([history_rows(spl.matrix, helper, c, ages, e, V) for c in centres], format="csr")
sm = np.tile(np.repeat(main.sigma, 2), len(ages)); sh = np.tile(np.repeat(helper.sigma, 2), len(ages) * 8)
agm = np.repeat(ages, 2 * len(main.sigma)); agh = np.tile(np.repeat(ages, 2), 8)
ARMS = {"main_only": (Hm, sm, agm),
        "narrow_20p2": (sparse.vstack([Hm, Hh], format="csr"), np.concatenate([sm, sh]), np.concatenate([agm, agh]))}
edges = np.linspace(-R, R, 9)
spec = RegionSpec(R, V, ages, e, edges, {})
LEADS = [10, 100, 250, 500, 750, 1000, 1500, 2000, 3000]
TC = [np.inf, 4.0, 2.0, 1.0, 0.5, 0.25]
res = {"leads_ms": LEADS, "t_c_s": [str(t) for t in TC], "skill": {}}
for lead in LEADS:
    mo = region_moments(spl, None, spec, lead / 1000, hx=0.01)
    cols = mo["whole"].cols
    Q = {k: mo[k].scored(mo["whole"].mean) for k in ("whole", "physical")}
    row = {}
    for arm, (A, sig, ag) in ARMS.items():
        Al = A[:, cols].toarray(); G = (A @ A.T).toarray()
        for tc in TC:
            C = G * np.exp(-np.abs(ag[:, None] - ag[None, :]) / tc) + np.diag(sig ** 2)
            Ae = Al * np.exp(-(lead / 1000 + ag) / tc)[:, None]
            S = Ae.T @ np.linalg.solve(C, Ae)
            for k, Qk in Q.items():
                ref = float(np.trace(Qk))
                row.setdefault(k, {}).setdefault(str(tc), {})[arm] = 1 - (ref - float(np.sum(Qk * S))) / ref
    res["skill"][str(lead)] = row
    print(lead, " | ".join(f"{k} " + " ".join(f"{tc}:{v['main_only']:.3f}/{v['narrow_20p2']:.3f}" for tc, v in row[k].items()) for k in row), flush=True)


def h_use(arm, region, tc):
    last = None
    for L in LEADS:
        if res["skill"][str(L)][region][tc][arm] > 0.05:
            last = L
        else:
            break
    return last


res["h_use_ms"] = {reg: {str(tc): {arm: h_use(arm, reg, str(tc)) for arm in ARMS} for tc in TC} for reg in ("whole", "physical")}
print(json.dumps(res["h_use_ms"], indent=1))
out.write_text(json.dumps(res, indent=1))
