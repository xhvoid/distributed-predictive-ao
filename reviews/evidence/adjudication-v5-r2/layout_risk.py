"""Replay native-grid comparisons with a separate posterior-precision solver.

The original pilot supplies the spline design, two-node shutter and layout.
The first-round integer-pixel masks supply memory-efficient SH pooling and
its covered-patch quadrature; whole and crescent use a refined midpoint mesh.
All signed contrasts are evaluated by subtracting separately fitted posterior
risks. Uses the donor Python -B; writes JSON to standard output.
"""

import json
import os
from pathlib import Path
import sys

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "experiments"))
sys.path.insert(0, str(root / "reviews/evidence/adjudication-v5"))
import fixed_sector_pilot as pilot
import layout_check as original_masks

profile = json.loads((root / "experiments/fixed_sector_pilot.json").read_text())
radius = profile["main_aperture_m"] / 2
basis = pilot.FrozenBasis(profile["spline_components"], profile["basis_extent_m"])
layouts = pilot.configurations(profile)


def replay(count, sign=1):
    p = dict(profile, wind_north_mps=sign * profile["wind_north_mps"])
    ages = len(p["exposure_end_ages_s"])
    main = original_masks.optic(radius, count)
    helper = original_masks.optic(p["helper_aperture_m"] / 2, 1)
    centers = {
        name: np.array([s.position_enu_m[:2] for s in layouts[name]])
        for name in ("narrow", "in_pupil", "wide", "radius_shift")
    }
    centers["mirror"] = centers["narrow"] * [1, -1]
    selected = ["narrow", "in_pupil"]
    if count == 8 and sign == 1:
        selected.extend(["mirror", "wide", "radius_shift"])
    main_rows = pilot.sensor_rows(basis, main, [0, 0], p)
    main_noise = np.tile(np.repeat(main[2], 2), ages)
    main_rows = main_rows.multiply(1 / main_noise[:, None]).tocsr()
    helpers = {}
    for name in selected:
        rows = [pilot.sensor_rows(basis, helper, center, p) for center in centers[name]]
        helpers[name] = sparse.vstack(rows, format="csr") / helper[2][0]

    designs = {}
    leads = p["leads_ms"] if count == 8 and sign == 1 else (10, 500)
    for lead in leads:
        shift = abs(p["wind_north_mps"]) * lead / 1000
        for region in ("whole", "entry"):
            xy, weights = pilot.pupil_quadrature(radius, shift, region == "entry", nx=336, ny=112)
            xy[:, 1] = sign * (xy[:, 1] - shift)
            designs[lead, region] = basis.sample(xy), weights
        if lead == 500 and count == 8 and sign == 1:
            xy, weights = original_masks.points(lead, "covered", sign, original_masks.BASE, order=19)
            designs[lead, "covered"] = basis.sample(xy), weights / weights.sum()
            covered_area = weights.sum()

    observed = [main_rows, *helpers.values()]
    used = np.unique(np.concatenate([a.indices for a in observed] + [d.indices for d, _ in designs.values()]))
    main_rows = main_rows[:, used]
    main_precision = (main_rows.T @ main_rows).toarray() + np.eye(len(used))
    moments = {}
    for (lead, region), (design, weights) in designs.items():
        design = design[:, used]
        mean = design.T @ weights
        gram = (design.T @ design.multiply(weights[:, None])).tocoo()
        moments[lead, region] = mean, gram
    del designs

    def risks(precision):
        posterior = cho_solve(cho_factor(precision), np.eye(len(precision)))
        output = {}
        for (lead, region), (mean, gram) in moments.items():
            piston = moments[lead, "whole"][0]
            output[lead, region] = (
                gram.data @ posterior[gram.row, gram.col]
                + (piston - 2 * mean) @ posterior @ piston
            )
        return output

    main_risk = risks(main_precision)
    augmented = {}
    for name, rows in helpers.items():
        h = rows[:, used]
        augmented[name] = risks(main_precision + (h.T @ h).toarray())
    result = {"main_optics": main[3], "by_lead": {}}
    for lead in leads:
        scores = {}
        for region in ("whole", "entry"):
            ref = main_risk[lead, region]
            scores[region] = {
                "main_rmse_nm": np.sqrt(ref),
                "gain_pct": {k: 100 * (1 - a[lead, region] / ref) for k, a in augmented.items()},
                "narrow_vs_in_pupil_pct": 100 * (1 - augmented["narrow"][lead, region]
                                                     / augmented["in_pupil"][lead, region]),
            }
        result["by_lead"][lead] = scores
    if (500, "covered") in main_risk:
        shift = abs(p["wind_north_mps"]) * .5
        area = 2 * radius**2 * np.arcsin(shift / (2 * radius)) + shift * np.sqrt(radius**2 - (shift/2)**2)
        gains = {r: main_risk[500, r] - augmented["narrow"][500, r] for r in ("covered", "entry")}
        result["entry_gain_in_covered_footprints_pct"] = 100 * covered_area * gains["covered"] / (area * gains["entry"])
    return result


if __name__ == "__main__":
    records = {f"native_{n}": replay(n) for n in (8, 16, 32)}
    records["reversed_8"] = replay(8, sign=-1)
    print(json.dumps(records, indent=2))
