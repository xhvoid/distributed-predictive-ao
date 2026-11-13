"""Run the fixed-geometry P0 incoming-signal intervention, including its controls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess

import numpy as np
import scipy
import shwfs_ao

from p0_inflow_inference import summarize
from p0_inflow_model import build_model
from p0_inflow_regions import target_moments

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ARMS = {"main": "main", "blind": "off", "visible": "on"}
MASKS = {"whole": "whole", "physical": "entry", "valid": "valid_gap"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def score_protocol(model, profile, protocol, order):
    paired = model.draw(protocol["independent_test_episodes"], protocol["seeds"])
    risks = {arm: {} for arm in ARMS}
    components = {arm: {} for arm in ARMS}
    exact, checks = {}, {}
    factors = model.population_gain_factors()
    for lead in protocol["leads_ms"]:
        moments = target_moments(profile, model, lead, order)
        exact[lead] = {}
        for arm in ARMS:
            risks[arm][lead] = {}
            components[arm][lead] = {}
        for region, mask in MASKS.items():
            moment = moments[mask]
            block = moment.columns >= model.background.size
            mark_gram = moment.gram[np.ix_(block, block)]
            mark_cols = moment.columns[block]
            for arm, key in ARMS.items():
                errors = paired.errors[key]
                risks[arm][lead][region] = moment.risk(errors)
                marks = errors[mark_cols]
                components[arm][lead][region] = np.sum(marks * (mark_gram @ marks), axis=0)
            population = {arm: moment.expected_risk(model, key) for arm, key in ARMS.items()}
            delta = moment.expected_gain(factors)
            np.testing.assert_allclose(delta, population["blind"] - population["visible"],
                                       atol=2e-8, rtol=1e-9)
            parts = []
            for use_marks in (True, False):
                keep = block if use_marks else ~block
                plus, minus = (f[moment.columns[keep]] for f in factors)
                gram = moment.gram[np.ix_(keep, keep)]
                parts.append(float(np.sum(plus * (gram @ plus)) - np.sum(minus * (gram @ minus))))
            exact[lead][region] = {
                "mse_nm2": population, "net_gain_nm2": delta,
                "mark_gain_nm2": parts[0], "background_gain_nm2": parts[1],
                "residual_cross_term_gain_nm2": delta - sum(parts),
                "mark_prior_risk_nm2": float(mark_gram.trace()),
                "area_fraction": moment.area_m2 / moments["whole"].area_m2}
        # Convergence compares the same forecast field and posterior over three quadrature orders.
        checks[lead] = {}
        for lower_order in (3, 5):
            coarse = target_moments(profile, model, lead, lower_order)
            checks[lead][lower_order] = {}
            for reg, mask in MASKS.items():
                m = coarse[mask]
                use_mark = m.columns >= model.background.size
                checks[lead][lower_order][reg] = {
                    "gain_nm2": m.expected_gain(factors),
                    "visible_mse_nm2": m.expected_risk(model, "on"),
                    "mark_prior_risk_nm2": float(m.gram.diagonal()[use_mark].sum()),
                    "area_fraction": m.area_m2 / coarse["whole"].area_m2}
        print(f"Integrated and scored {lead} ms", flush=True)
    kwargs = {"draws": protocol["bootstrap_draws"], "seed": protocol["bootstrap_seed"]}
    return (summarize(risks, **kwargs), summarize(components, **kwargs),
            exact, checks, paired.telemetry, risks)


def run(output, episode_output):
    proto_path = HERE/"p0_inflow_protocol.json"
    proto = json.loads(proto_path.read_text())
    p0_path = HERE/proto["background_profile"]
    profile = json.loads(p0_path.read_text())
    donor = Path(shwfs_ao.__file__).resolve().parents[2]
    commit = subprocess.check_output(["git", "-C", str(donor), "rev-parse", "HEAD"], text=True).strip()
    changes = subprocess.check_output(["git", "-C", str(donor), "status", "--porcelain", "--", "src/shwfs_ao"], text=True)
    if changes or commit != profile["donor_commit"]:
        raise ValueError("The registered clean P0 donor source is required")
    assert profile["leads_ms"] == proto["leads_ms"]
    base = {k: proto["injection"][k] for k in ("rms_gradient_nm_per_m","core_radius_m","support_radius_m")}
    model = build_model(profile, **base)
    zero = build_model(profile, **{**base,"rms_gradient_nm_per_m":0.})
    null = zero.draw(16, proto["seeds"])
    equal = np.array_equal(null.errors["off"], null.errors["on"])
    if not equal or np.max(np.abs(zero.J.toarray())) != 0:
        raise AssertionError("Zero-amplitude control did not collapse to identical predictions")
    del zero, null
    order = 7
    stats, mark_stats, exact, checks, pairing, risks = score_protocol(model, profile, proto, order)
    # Population-only sensitivity under the same geometry and hardware.
    sensitivity = {}
    for spec in proto["checks"]["secondary_500ms_population_only"]:
        alternate = build_model(profile, **{**base, **{k:v for k,v in spec.items() if k != "label"}})
        moments = target_moments(profile, alternate, 500, order)
        factors = alternate.population_gain_factors()
        sensitivity[spec["label"]] = {}
        for region, key in MASKS.items():
            m = moments[key]
            gain = m.expected_gain(factors)
            blind = m.expected_risk(alternate, "off")
            pop_main = m.expected_risk(alternate, "main")
            sensitivity[spec["label"]][region] = {
                "gain_nm2": gain, "relative_to_blind": gain / blind,
                "share_of_main_to_visible_gain": gain / (pop_main-blind+gain)}
        print(f"Scored sensitivity {spec['label']}", flush=True)
    payload = {f"{arm}_{lead}_{region}": arr for arm, groups in risks.items()
               for lead, regions in groups.items() for region, arr in regions.items()}
    np.savez_compressed(episode_output, **payload)
    inputs = [proto_path, p0_path, HERE/"fixed_sector_pilot.py", Path(__file__).resolve(),
              HERE/"p0_inflow_model.py", HERE/"p0_inflow_regions.py", HERE/"p0_inflow_inference.py",
              ROOT/"src/dpao/layout.py", ROOT/"src/dpao/measurement.py"]
    result = {
        "profile": proto["experiment"], "protocol_sha256": digest(proto_path),
        "source_sha256": {str(p.relative_to(ROOT)): digest(p) for p in inputs},
        "donor_commit": commit, "donor_source_clean": True,
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
        "forward_model": model.describe(), "pairing": pairing, "zero_amplitude": {
            "test_draws": 16, "bit_identical_residual_vectors": bool(equal),
            "expected_gain_all_regions_all_leads_nm2": 0.},
        "quadrature_order": order, "quadrature_sensitivity": checks,
        "total_target": stats, "injection_component_only": mark_stats,
        "population": exact, "secondary_population_500ms": sensitivity,
        "episode_total_risks": {"format": "NPZ. Keys arm_lead_region; same episode order in nm^2.",
                                "sha256": digest(episode_output)}}
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=HERE/"p0_inflow_results.json")
    ap.add_argument("--episode-output", type=Path, default=HERE/"p0_inflow_episode_risks.npz")
    args = ap.parse_args()
    run(args.output, args.episode_output)
