"""Verify the mark-amplitude switch using observable-space orthogonal contrasts.

Use the project's registered two-node optics and area moments as inputs. The
scoring, finite/infinite amplitude projection, roots, archive statistics and
simultaneous interval below are independent of the project and both reviews.
Run with the donor Python -B; this script only writes to standard output.
"""

import json
import os
from pathlib import Path
import sys

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
from scipy.linalg import cholesky, solve_triangular, svd
from scipy.optimize import brentq
from scipy.stats import t as student

root = Path(__file__).resolve().parents[3]
experiments = root / "experiments"
sys.path.insert(0, str(experiments))

from p0_inflow_model import InflowModel
from p0_inflow_regions import target_moments


def archive_check(protocol):
    with np.load(experiments / "p0_inflow_episode_risks.npz") as archive:
        differences = {
            (lead, region): archive[f"blind_{lead}_{region}"] - archive[f"visible_{lead}_{region}"]
            for lead in protocol["leads_ms"]
            for region in protocol["regions"]
        }
        difference = differences[(500, "physical")]
        nested_gain = archive["main_500_physical"] - archive["visible_500_physical"]
        rmse = {
            arm: float(np.sqrt(archive[f"{arm}_500_physical"].mean()))
            for arm in ("main", "blind", "visible")
        }
    n = len(difference)
    critical = student.isf(0.05 / (2 * len(differences)), n - 1)
    def interval(paired):
        margin = critical * np.std(paired, ddof=1) / np.sqrt(n)
        return [float(paired.mean() - margin), float(paired.mean() + margin)]
    return {
        "paired_episodes": n,
        "rmse_nm_500ms_physical": rmse,
        "blind_minus_visible_nm2": float(difference.mean()),
        "gain_fraction": float(difference.mean() / nested_gain.mean()),
        "episodes_visible_worse": int(np.sum(difference < 0)),
        "simultaneous_bonferroni_95_nm2": interval(difference),
        "n_cells_with_negative_bonferroni_upper": sum(interval(d)[1] < 0 for d in differences.values()),
    }


def optical_check(profile, protocol):
    injection = protocol["injection"]
    model = InflowModel(profile, 1.0, injection["core_radius_m"], injection["support_radius_m"], None)
    h, j = model.H, model.J.toarray()
    c = (h @ h.T).toarray() + np.diag(model.sigma**2)
    lower = cholesky(c, lower=True)
    w = solve_triangular(lower, j, lower=True)
    u, s, vt = svd(w, full_matrices=False)
    assert np.linalg.matrix_rank(w) == j.shape[1]
    radius = profile["main_aperture_m"] / 2
    support = injection["support_radius_m"]
    speed = profile["wind_north_mps"]
    contact_ms = [
        1000 * (-cy - np.sqrt((radius + support)**2 - cx**2)) / speed
        for cx, cy in model.centres_m
    ]
    summary = {
        "independent_mark_responses": len(s),
        "first_support_contact_range_ms": [float(min(contact_ms)), float(max(contact_ms))],
    }
    for lead in (10, 100, 500):
        regions = target_moments(profile, model, lead, order=5)
        for name, moment in regions.items():
            if lead != 10 and name != "entry":
                continue
            columns = moment.columns
            bg = columns < h.shape[1]
            b = np.zeros((h.shape[0], len(columns)))
            b[:, bg] = h[:, columns[bg]].toarray()
            # With no marks, every whitened information channel has variance 1.
            # Only the left-singular subspace of W changes under the switch.
            old = u.T @ solve_triangular(lower, b, lower=True)
            increment = np.zeros_like(old)
            increment[:, ~bg] = (s[:, None] * vt)[:, columns[~bg] - h.shape[1]]
            q = moment.gram
            projected_energy = np.sum((old @ q) * old)

            def signed_change(g):
                new = (old + g**2 * increment) / np.hypot(1, g*s[:, None])
                return float(np.sum((new @ q) * new) - projected_energy)

            row = {"contrast_at_100_nm_per_m": signed_change(100)}
            if lead == 10:
                assert bg.all() and projected_energy > 0
                row["large_amplitude_limit_nm2"] = -float(projected_energy)
                row["contrast_at_6400_nm_per_m"] = signed_change(6400)
            else:
                bracket = (100, 200) if lead == 100 else (400, 800)
                row["root_nm_per_m"] = brentq(signed_change, *bracket)
                row["bracket_and_contrasts"] = [[g, signed_change(g)] for g in bracket]
            summary[f"{lead}ms_{name}"] = row
    return summary


if __name__ == "__main__":
    profile = json.loads((experiments / "fixed_sector_pilot.json").read_text())
    protocol = json.loads((experiments / "p0_inflow_protocol.json").read_text())
    result = {"archive": archive_check(protocol), "optics": optical_check(profile, protocol)}
    print(json.dumps(result, indent=2))
