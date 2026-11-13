"""Re-score the published 1,024 P0 inflow episodes with the independent forward model.

Usage (donor env, donor src on PYTHONPATH, run from anywhere):
  python -B rescore_p0_inflow.py <project_root> <out.json> [--leads 500 10 ...] [--hx 0.005]
"""
import argparse, json, math, time
from pathlib import Path
import sys

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent_p0 import Spline, Marks, sensor, history_rows, RegionSpec, region_moments, risks, population

ap = argparse.ArgumentParser()
ap.add_argument("root", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--leads", type=int, nargs="*", default=[10, 50, 100, 250, 500])
ap.add_argument("--hx", type=float, default=0.005)
ap.add_argument("--hm", type=float, default=0.002)
ap.add_argument("--nodes", type=int, default=4, help="Gauss nodes for the 1 ms shutter average")
args = ap.parse_args()

prof = json.loads((args.root / "experiments/fixed_sector_pilot.json").read_text())
proto = json.loads((args.root / "experiments/p0_inflow_protocol.json").read_text())
pub = json.loads((args.root / "experiments/p0_inflow_results.json").read_text())
npz = np.load(args.root / "experiments/p0_inflow_episode_risks.npz")

V = prof["wind_north_mps"]; e = prof["exposure_s"]; ages = prof["exposure_end_ages_s"]
R = prof["main_aperture_m"] / 2
spl = Spline(prof["spline_components"], prof["basis_extent_m"])
# Station centres from first principles: 8 uniform slots across a 36 deg sector centred on upwind (270 deg).
ring = prof["layouts"]["narrow"][0]
ang = np.deg2rad(270.0 + (np.arange(8) / 7 - 0.5) * ring["sector_width_deg"])
centres = ring["radius_m"] * np.column_stack((np.cos(ang), np.sin(ang)))
pub_c = np.array(pub["forward_model"]["station_centres_enu_xy_m"])
inj = proto["injection"]
marks = Marks(centres, inj["rms_gradient_nm_per_m"], inj["core_radius_m"], inj["support_radius_m"])

main_s, main_g = sensor(prof["main_aperture_m"], prof["main_pupil_samples"], prof["main_lenslets_across"],
                        prof["min_lenslet_fill_fraction"], prof["helper_detected_electrons_per_exposure"],
                        prof["helper_aperture_m"], prof["centroid_spot_rms_arcsec"])
help_s, _ = sensor(prof["helper_aperture_m"], prof["helper_pupil_samples"], prof["helper_lenslets_across"],
                   prof["min_lenslet_fill_fraction"], prof["helper_detected_electrons_per_exposure"],
                   prof["helper_aperture_m"], prof["centroid_spot_rms_arcsec"])
t0 = time.time()
Hm = history_rows(spl.matrix, main_s, [0, 0], ages, e, V, nodes=args.nodes)
Jm = history_rows(marks.matrix, main_s, [0, 0], ages, e, V, nodes=args.nodes)
Hh = [history_rows(spl.matrix, help_s, c, ages, e, V, nodes=args.nodes) for c in centres]
Jh = [history_rows(marks.matrix, help_s, c, ages, e, V, nodes=args.nodes) for c in centres]
sig_m = np.tile(np.repeat(main_s.sigma, 2), len(ages))
sig_h = np.tile(np.repeat(help_s.sigma, 2), len(ages))
H = sparse.vstack([Hm] + Hh, format="csr"); J = sparse.vstack([Jm] + Jh, format="csr")
sigma = np.concatenate([sig_m] + [sig_h] * 8)
nm = Hm.shape[0]
print(f"operators built in {time.time()-t0:.1f}s: main rows {nm}, helper rows {H.shape[0]-nm}, "
      f"max|J_main|={abs(Jm).max() if Jm.nnz else 0.0:.3g}, fresh helper J={Jh[3][:2].toarray()[:, 6:8].tolist()}")

# Same draws as the published run (same seeds and call order), regenerated here.
n = proto["independent_test_episodes"]; sd = proto["seeds"]
bg = np.random.default_rng(sd["background"]).normal(size=(spl.size, n))
mk = np.random.default_rng(sd["injection"]).normal(size=(marks.size, n))
noise = [np.random.default_rng(sd["main_noise"]).normal(size=(nm, n))]
for serial in range(8):
    noise.append(np.random.default_rng([sd["helper_noise"], serial]).normal(size=(Hh[serial].shape[0], n)))
noise = np.vstack(noise) * sigma[:, None]
truth = np.vstack((bg, mk))
y_off = H @ bg + noise
y_on = y_off + J @ mk
ops = {"main": sparse.hstack((Hm, Jm), format="csr"),
       "blind": sparse.hstack((H, sparse.csr_matrix(J.shape)), format="csr"),
       "visible": sparse.hstack((H, J), format="csr")}
data = {"main": y_off[:nm], "blind": y_off, "visible": y_on}
solvers, errors = {}, {}
for arm, A in ops.items():
    C = (A @ A.T).toarray() + np.diag(sigma[:A.shape[0]] ** 2)
    lam, U = np.linalg.eigh(C)
    solve = (lambda U, lam: (lambda Y: U @ ((U.T @ Y) / lam[:, None])))(U, lam)
    solvers[arm] = solve
    errors[arm] = truth - A.T @ solve(data[arm])
    print(arm, "cond(C)=%.3g" % (lam.max() / lam.min()))

lens_edges = np.linspace(-R, R, prof["main_lenslets_across"] + 1)
retained = {}
for lid in main_s.lenslet_ids:
    r_, c_ = lid.split("-r")[1].split("-c")
    retained.setdefault(int(c_), []).append(int(r_))
spec = RegionSpec(R, V, ages, e, lens_edges, retained)
REG = {"whole": "whole", "physical": "physical", "valid": "valid"}
report = {"centre_max_abs_diff_m": float(np.abs(centres - pub_c).max()), "hx": args.hx, "hm": args.hm, "leads": {}}
for lead in args.leads:
    t1 = time.time()
    mom = region_moments(spl, marks, spec, lead / 1000, hx=args.hx, hm=args.hm)
    cols = mom["whole"].cols
    loc_err = {arm: err[cols] for arm, err in errors.items()}
    cell = {"area_fraction": {k: mom[k].area / mom["whole"].area for k in mom}}
    for arm in ops:
        rk = risks(mom, loc_err[arm])
        A_loc = ops[arm][:, cols].toarray()
        popr = population(mom, A_loc, solvers[arm])
        for reg in REG:
            ref = npz[f"{arm}_{lead}_{reg}"]
            mine = rk[reg]
            d = mine - ref
            cell.setdefault(reg, {})[arm] = {
                "mean_mse_mine": float(mine.mean()), "mean_mse_published": float(ref.mean()),
                "per_episode_max_abs_diff_nm2": float(np.abs(d).max()),
                "per_episode_max_rel_diff": float(np.max(np.abs(d) / ref)),
                "corr": float(np.corrcoef(mine, ref)[0, 1]),
                "population_mine_nm2": popr[reg],
                "population_published_nm2": pub["population"][str(lead)][reg]["mse_nm2"][arm]}
        cell.setdefault("_risk_vectors", {})[arm] = {k: v.tolist() for k, v in rk.items()}
    for reg in REG:
        c = cell[reg]
        c["blind_minus_visible_mine"] = c["blind"]["mean_mse_mine"] - c["visible"]["mean_mse_mine"]
        c["blind_minus_visible_published"] = c["blind"]["mean_mse_published"] - c["visible"]["mean_mse_published"]
        c["population_gain_mine"] = c["blind"]["population_mine_nm2"] - c["visible"]["population_mine_nm2"]
        c["population_gain_published"] = pub["population"][str(lead)][reg]["net_gain_nm2"]
    report["leads"][str(lead)] = cell
    print(f"lead {lead} ms ({time.time()-t1:.0f}s) areas {cell['area_fraction']}")
    for reg in REG:
        c = cell[reg]
        print(f"  {reg:9s} MC d mine {c['blind_minus_visible_mine']:9.3f} pub {c['blind_minus_visible_published']:9.3f} | "
              f"pop d mine {c['population_gain_mine']:9.3f} pub {c['population_gain_published']:9.3f} | "
              + " ".join(f"{a}: maxrel {c[a]['per_episode_max_rel_diff']:.1e} pop {c[a]['population_mine_nm2']:.2f}/{c[a]['population_published_nm2']:.2f}" for a in ops))
vec = {L: report["leads"][L].pop("_risk_vectors") for L in report["leads"]}
args.out.write_text(json.dumps(report, indent=1))
np.savez_compressed(args.out.with_suffix(".npz"), **{f"{a}_{L}_{r}": np.array(v) for L, arms in vec.items() for a, regs in arms.items() for r, v in regs.items()})
