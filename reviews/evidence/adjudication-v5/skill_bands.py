"""Retrospective simultaneous skill bands on the original 256 paired test draws.

Reuse the experiment's registered optics, projection and quadrature to recover
the actual episodes. Compute the no-telemetry target, ratios and bootstrap
independently. This script uses no previous review code.
"""
import json
import os
from pathlib import Path
import sys

for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"

import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments"))
import fixed_sector_pilot as optics


def episodes(profile):
    field = optics.FrozenBasis(profile["spline_components"], profile["basis_extent_m"])
    count = profile["test_episodes"]
    draws = np.random.default_rng(profile["atmosphere_seed"]).normal(size=(field.size, count))
    main = optics.instrument(profile, True)
    aux = optics.instrument(profile, False)
    operators = [optics.sensor_rows(field, main, (0, 0), profile)]
    ages = len(profile["exposure_end_ages_s"])
    sigmas = [np.tile(main[2], ages)]
    main_noise = np.random.default_rng(profile["main_noise_seed"]).normal(size=(operators[0].shape[0], count))
    observed = [operators[0] @ draws + sigmas[0][:, None] * main_noise]

    def residual():
        h = sparse.vstack(operators, format="csr")
        c = (h @ h.T).toarray() + np.diag(np.concatenate(sigmas)**2)
        return draws - h.T @ cho_solve(cho_factor(c), np.vstack(observed))

    arms = {"reference": draws, "main": residual()}
    pads = optics.configurations(profile)["narrow"]
    serials = profile["layouts"]["narrow"][0]["detector_serials"]
    for pad, serial in zip(pads, serials, strict=True):
        h = optics.sensor_rows(field, aux, pad.position_enu_m[:2], profile)
        sigma = np.tile(aux[2], ages)
        noise = np.random.default_rng([profile["helper_noise_seed"], serial]).normal(size=(h.shape[0], count))
        observed.append(h @ draws + sigma[:, None] * noise)
        operators.append(h)
        sigmas.append(sigma)
    arms["narrow"] = residual()
    losses = {}
    piston = {}
    for lead in profile["leads_ms"]:
        travel = profile["wind_north_mps"]*lead/1000
        for region in ("whole", "incoming"):
            q = profile["target_quadrature"]
            xy, weight = optics.pupil_quadrature(profile["main_aperture_m"]/2, travel, region == "incoming",
                                                  q["x_sections"], q["y_points"])
            target = field.sample(xy - [0, travel])
            for arm, err in arms.items():
                wave = target @ err
                if region == "whole":
                    piston[arm] = weight @ wave
                losses[lead, region, arm] = weight @ ((wave - piston[arm])**2)
    return losses


def main():
    p = json.loads((ROOT / "experiments/fixed_sector_pilot.json").read_text())
    saved = json.loads((ROOT / "experiments/fixed_sector_results.json").read_text())["arms"]
    loss = episodes(p)
    comparisons = [("reference", "main"), ("reference", "narrow"), ("main", "narrow")]
    labels, num, den = [], [], []
    max_rmse_err = 0.0
    for lead in p["leads_ms"]:
        for region in ("whole", "incoming"):
            for base, arm in comparisons:
                labels.append(f"{lead}/{region}/{arm}_vs_{base}")
                den.append(loss[lead, region, base])
                num.append(loss[lead, region, arm])
                max_rmse_err = max(max_rmse_err, abs(np.sqrt(np.mean(num[-1]))
                    - saved[arm]["leads"][str(lead)][region]["rmse_nm"]))
    den, num = np.array(den), np.array(num)
    point = 1 - num.mean(axis=1)/den.mean(axis=1)
    indices = np.random.default_rng(p["bootstrap_seed"]).integers(
        p["test_episodes"], size=(p["paired_bootstrap_draws"], p["test_episodes"]))
    bootstrap = np.concatenate([1 - num[:, idx].mean(axis=2)/den[:, idx].mean(axis=2)
                                for idx in np.array_split(indices, 20)], axis=1)
    se = bootstrap.std(axis=1, ddof=1)
    z = (bootstrap - point[:, None])/se[:, None]
    skill_indices = np.array([base == "reference" for base, arm in comparisons]*10)
    c1 = np.quantile(z[skill_indices].max(axis=0), .95)
    c2 = np.quantile(abs(z).max(axis=0), .95)
    report = {"calculation": "4000 paired episode bootstrap resamples, fixed bootstrap SE. One-sided max over 20 skill endpoints; two-sided max absolute over 30 skill and incremental endpoints. Ratios of means. Known zero training-mean reference in P0.",
              "number_of_episodes": p["test_episodes"], "seed": p["bootstrap_seed"],
              "max_rmse_difference_from_archive_nm": max_rmse_err,
              "one_sided_critical_20": c1, "two_sided_critical_30": c2, "metrics": {}}
    for key, s, err, is_skill in zip(labels, point, se, skill_indices, strict=True):
        report["metrics"][key] = {"point": s, "joint_two_sided_95": [s-c2*err, s+c2*err]}
        if is_skill:
            report["metrics"][key]["simultaneous_one_sided_lower_95"] = s-c1*err
    assert max_rmse_err < 1e-7
    Path(__file__).with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
