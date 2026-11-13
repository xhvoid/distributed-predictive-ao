"""Independent recomputation of the P0 inflow paired statistics from the archived NPZ.

Written for the v5 review without importing any project module. Uses a different
random stream (seed 20261113) and three interval constructions:
  (1) studentized max-|t| bootstrap (own implementation, 20,000 draws),
  (2) Bonferroni t intervals over the 15 cells (analytic, no resampling),
  (3) percentile bootstrap for arm RMSE.
Ratios use a delta-method interval and a paired bootstrap percentile interval
instead of Fieller, as an independent cross-check of the published Fieller bounds.
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy import stats

root = Path(sys.argv[1])
z = np.load(root / "experiments/p0_inflow_episode_risks.npz")
pub = json.load(open(root / "experiments/p0_inflow_results.json"))["total_target"]
LEADS = [10, 50, 100, 250, 500]
REGIONS = ["whole", "physical", "valid"]
cells = [(l, r) for l in LEADS for r in REGIONS]
n = z["main_10_whole"].size
M = {a: np.column_stack([z[f"{a}_{l}_{r}"] for l, r in cells]) for a in ("main", "blind", "visible")}
D = M["blind"] - M["visible"]          # signed reduction from switching the response on
T = M["main"] - M["visible"]           # main-to-array gain for the same truth
rng = np.random.default_rng(20261113)
B = 20000
se = D.std(axis=0, ddof=1) / np.sqrt(n)
maxt = np.empty(B)
boot_mean = {a: np.empty((B, len(cells))) for a in M}
boot_share = np.empty((B, len(cells)))
for b0 in range(0, B, 500):
    idx = rng.integers(n, size=(500, n))
    for a in M:
        boot_mean[a][b0:b0+500] = M[a][idx].mean(axis=1)
    Db = D[idx]
    t = (Db.mean(axis=1) - D.mean(axis=0)) / (Db.std(axis=1, ddof=1) / np.sqrt(n))
    maxt[b0:b0+500] = np.abs(t).max(axis=1)
    boot_share[b0:b0+500] = Db.mean(axis=1) / T[idx].mean(axis=1)
crit = np.quantile(maxt, 0.95)
bonf = stats.t.ppf(1 - 0.025 / len(cells), n - 1)
out, worst = {}, {}
for j, (l, r) in enumerate(cells):
    p = pub["leads"][str(l)][r]
    d = D[:, j].mean()
    share = d / T[:, j].mean()
    # delta-method SE for a ratio of paired means
    g = (D[:, j] - share * T[:, j])
    se_share = g.std(ddof=1) / np.sqrt(n) / T[:, j].mean()
    rec = {
        "rmse_nm": {a: float(np.sqrt(M[a][:, j].mean())) for a in M},
        "rmse_ci_pct_boot": {a: np.sqrt(np.quantile(boot_mean[a][:, j], [.025, .975])).tolist() for a in M},
        "blind_minus_visible_nm2": float(d),
        "simultaneous_maxt_ci": [float(d - crit * se[j]), float(d + crit * se[j])],
        "bonferroni_t_ci": [float(d - bonf * se[j]), float(d + bonf * se[j])],
        "relative_to_blind": float(d / M["blind"][:, j].mean()),
        "share": float(share),
        "share_delta_ci": [float(share - 1.96 * se_share), float(share + 1.96 * se_share)],
        "share_boot_pct_ci": np.quantile(boot_share[:, j], [.025, .975]).tolist(),
        "frac_episodes_visible_worse": float(np.mean(D[:, j] < 0)),
        "published": {
            "rmse": {a: p["arms"][a]["rmse_nm"] for a in M},
            "delta": p["blind_minus_visible_nm2"],
            "sim_ci": p["blind_minus_visible_simultaneous_ci95_nm2"],
            "share": p["share_of_main_to_visible_gain"],
            "rel": p["relative_to_blind"]},
    }
    for a in M:
        worst[f"rmse_{a}"] = max(worst.get(f"rmse_{a}", 0), abs(rec["rmse_nm"][a] - p["arms"][a]["rmse_nm"]))
    worst["delta"] = max(worst.get("delta", 0), abs(d - p["blind_minus_visible_nm2"]))
    worst["share"] = max(worst.get("share", 0), abs(share - p["share_of_main_to_visible_gain"]["fraction"]))
    out[f"{l}_{r}"] = rec
summary = {"episodes": n, "bootstrap_draws": B, "seed": 20261113, "maxt_critical": float(crit),
           "published_maxt_critical": pub["max_abs_t_critical"], "bonferroni_t_critical": float(bonf),
           "max_abs_discrepancy_vs_published": worst, "cells": out}
json.dump(summary, open(sys.argv[2], "w"), indent=1)
print(f"crit maxt={crit:.4f} (published {pub['max_abs_t_critical']:.4f}), Bonferroni t={bonf:.4f}")
print("max |difference| vs published:", {k: f"{v:.2e}" for k, v in worst.items()})
hdr = "lead region  main  blind  visible | d=blind-vis  sim-CI(maxt)  Bonf-CI  | share  delta-CI  boot-CI | P(ep worse)"
print(hdr)
for (l, r), j in zip(cells, range(len(cells))):
    c = out[f"{l}_{r}"]
    print(f"{l:>4} {r:<8} {c['rmse_nm']['main']:.2f} {c['rmse_nm']['blind']:.2f} {c['rmse_nm']['visible']:.2f} | "
          f"{c['blind_minus_visible_nm2']:8.2f} [{c['simultaneous_maxt_ci'][0]:.2f},{c['simultaneous_maxt_ci'][1]:.2f}] "
          f"[{c['bonferroni_t_ci'][0]:.2f},{c['bonferroni_t_ci'][1]:.2f}] | {100*c['share']:6.2f} "
          f"[{100*c['share_delta_ci'][0]:.2f},{100*c['share_delta_ci'][1]:.2f}] [{100*c['share_boot_pct_ci'][0]:.2f},{100*c['share_boot_pct_ci'][1]:.2f}] "
          f"pub [{100*c['published']['share']['pointwise_ci95'][0]:.2f},{100*c['published']['share']['pointwise_ci95'][1]:.2f}] | {c['frac_episodes_visible_worse']:.3f}")
