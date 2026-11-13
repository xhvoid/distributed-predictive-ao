"""Project h_use rule (skill = 1 - R/R_ref, threshold 0.05) evaluated exactly in P0.
R_ref = no-telemetry prior risk (training-mean reference), piston-referenced as scored."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent_p0 import Spline, RegionSpec, region_moments
root = Path(sys.argv[1])
prof = json.loads((root / "experiments/fixed_sector_pilot.json").read_text())
spl = Spline(prof["spline_components"], prof["basis_extent_m"])
spec = RegionSpec(19.5, 10.0, prof["exposure_end_ages_s"], 0.001, np.linspace(-19.5, 19.5, 9), {})
lay = json.load(open("pop_layouts.json"))["table"]
res = json.load(open("pop_main_res.json"))
out = {}
for lead in (10, 100, 500):
    mo = region_moments(spl, None, spec, lead / 1000, hx=0.01)
    ref = {k: float(np.trace(mo[k].scored(mo["whole"].mean))) for k in ("whole", "physical")}
    row = {"reference_prior_mse_nm2": ref}
    for tag, table in (("main8", lay), ("main16", res["main_16x16"]), ("main32", res["main_32x32"])):
        t = table[str(lead)]
        row[tag] = {k: {"skill_main_only": 1 - t["main_only_mse_nm2"][k] / ref[k],
                        "skill_narrow_up": 1 - t["narrow_20p2_up"][k]["mse_nm2"] / ref[k]} for k in ref}
    out[lead] = row
    print(lead, "ref RMS whole %.1f phys %.1f" % (ref["whole"] ** .5, ref["physical"] ** .5),
          {tag: {k: (round(v["skill_main_only"], 3), round(v["skill_narrow_up"], 3)) for k, v in row[tag].items()} for tag in ("main8", "main16", "main32")})
json.dump(out, open("horizon_reference.json", "w"), indent=1)
