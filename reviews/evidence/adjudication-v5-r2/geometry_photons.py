"""Independent arithmetic for the ground geometry, a coarse SLODAR and photon budget.

Run from any directory with Python 3. No project or third-party imports.
The optional command-line argument is the output JSON path.
"""

import hashlib
import json
import math
import platform
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROFILE = ROOT / "experiments/fixed_sector_pilot.json"


def angular_radians(arcmin):
    return math.radians(arcmin / 60)


def union_length(intervals, lower, upper):
    """Total vertical length of segments inside [lower, upper]."""
    length = 0.
    end = lower
    for lo, hi in sorted(intervals):
        lo = max(lo, end)
        hi = min(hi, upper)
        if hi > lo:
            length += hi - lo
            end = hi
    return length


def ground_coverage(config):
    """Integrate exact moving-disc chords only over each helper's occupied x strip."""
    radius = config["main_aperture_m"] / 2
    helper = config["helper_aperture_m"] / 2
    wind = config["wind_north_mps"]
    exposure = config["exposure_s"]
    ages = config["exposure_end_ages_s"]
    lead = .5
    distance = wind * lead
    area = math.pi * radius**2
    # Equal-disc intersection with one centre shifted by the displacement at issue.
    overlap = (2 * radius**2 * math.acos(distance / (2 * radius))
               - distance / 2 * math.sqrt(4 * radius**2 - distance**2))
    crescent = area - overlap
    layout = config["layouts"]["narrow"][0]
    width = math.radians(layout["sector_width_deg"])
    count = layout["telescope_count"]
    centres = []
    for i in range(count):
        a = width * (i / (count - 1) - .5)
        centres.append((layout["radius_m"] * math.sin(a), -layout["radius_m"] * math.cos(a)))
    assert all(right[0] - left[0] > 2 * helper for left, right in zip(centres, centres[1:]))
    integration = []
    for divisions in (512, 2048, 8192):
        full = new = 0.
        # x = cx + r sin(q) regularizes the square-root chord endpoints.
        dq = math.pi / divisions
        for cx, cy in centres:
            for j in range(divisions):
                q = -math.pi / 2 + (j + .5) * dq
                x = cx + helper * math.sin(q)
                half_chord = helper * math.cos(q)
                pupil_half = math.sqrt(radius**2 - x**2)
                swept = [(cy + wind * (a + lead) - half_chord,
                          cy + wind * (a + lead + exposure) + half_chord) for a in ages]
                dx = half_chord * dq
                full += dx * union_length(swept, -pupil_half, pupil_half)
                new += dx * union_length(swept, -pupil_half, min(pupil_half, -pupil_half + distance))
        integration.append({"panels_per_helper": divisions, "whole_hit_pct": 100 * full / area,
                            "entry_hit_m2": new, "entry_hit_pct_of_pupil": 100 * new / area,
                            "entry_hit_pct_of_entry": 100 * new / crescent})
    null_baseline = config["layouts"]["ground_null"][0]["radius_m"]
    # For any station the maximum displacement toward the centre cannot exceed this distance.
    null_gap = null_baseline - radius - helper - wind * (max(ages) + exposure + lead)
    assert null_gap > 0
    return {"zero_case_min_gap_m": null_gap, "null_overlap_area_m2": 0,
            "aligned_first_contact_transport_s": (null_baseline - radius - helper) / wind,
            "entry_pct_of_pupil": 100 * crescent / area, "narrow_convergence": integration}


def coarse_slodar():
    # Thin horizontal layers, zenith, aligned pair, illuminated baseline endpoints.
    rows = []
    d = .5
    for diameter in (1., 2.):
        n = round(diameter / d)
        for separation in (1., 2., 5., 15., 30.):
            theta = angular_radians(separation)
            step = d / theta
            rows.append({"D_m": diameter, "pair_arcmin": separation, "height_step_m": step,
                         "bin_centres_m": [i * step for i in range(n)],
                         "pupil_contact_distance_m": diameter / theta})
    limit = {str(diameter): math.degrees((diameter - d) / 3000.) * 60 for diameter in (1., 2.)}
    return {"zenith_axis_aligned": rows, "max_pair_arcmin_for_bin_centre_at_3km": limit,
            "pair_arcmin_for_20m_sampling_at_0p5m_pitch": math.degrees(d / 20) * 60,
            "shear_at_100m_by_pair_arcmin": {str(s): 100 * angular_radians(s) for s in (5, 15, 30)},
            "vertical_heights_for_other_elevations": "multiply slant heights by cos(zenith distance), then add the entrance pupil height; use projected pupil coordinates for general rays"}


def photon_budget():
    # Explicitly the v5 assumed mean spectral photon density for V=0; no physical band response supplied.
    flux0 = 1e8 * 300
    eta = .3
    def electrons(area, t, magnitude):
        return flux0 * eta * area * t * 10**(-.4 * magnitude)
    v13 = electrons(math.pi / 4 * .5**2 * (1 - .15**2), .010, 13)
    cases = []
    for d in (.25, .5):
        for v in (20., 40.):
            t = d / (2 * v)
            for shape, area in (("unobstructed circular subaperture", math.pi / 4 * d**2),
                                ("fully illuminated square lenslet", d**2)):
                limiting_mag = 2.5 * math.log10(electrons(area, t, 0) / 200)
                cases.append({"d_m": d, "fastest_wind_m_s": v, "shape": shape,
                              "exposure_ms": 1000 * t, "V_equivalent_for_200_e": limiting_mag})
    return {"assumed_V0_photons_per_m2_s": flux0, "throughput_including_QE": eta,
            "estimated_electrons_0p5m_obscuration_ratio_0p15_V13_10ms": v13,
            "gaussian_0p8arcsec_FWHM_single_axis_shot_noise_arcsec": .8 / math.sqrt(8 * math.log(2) * v13),
            "mag_penalty_halving_pitch_fixed_exposure": 2.5 * math.log10(4),
            "mag_penalty_halving_pitch_with_half_crossing_exposure": 2.5 * math.log10(8),
            "mag_penalty_at_35pct_lenslet_fill": -2.5 * math.log10(.35),
            "half_crossing_time_cases": cases}


def footprint_examples():
    v = 10.
    lead = .5
    offset = 10000 * angular_radians(5)
    now_mismatch = abs(offset - v * lead)
    # Earlier released observations translate farther along the wind by V*a.
    return {"aligned_centre_match_height_at_5arcmin_m": v * lead / angular_radians(5),
            "upwind_5arcmin_at_10km_offset_m": offset, "current_vs_future_centre_distance_m": now_mismatch,
            "current_4m_equal_discs_overlap": now_mismatch < 4,
            "required_past_age_for_centre_match_s": (offset - v * lead) / v,
            "copointed_9m_pupil_height_difference_at_el80_horizontal_shift_m": 9. / math.tan(math.radians(80.)),
            "crosswind_shift_at_65m_for_5deg_at_baseline_plane_m": 65 * math.tan(math.radians(5)),
            "half_span_of_five_helpers_on_2m_pitch_m": 4.}


if __name__ == "__main__":
    raw = PROFILE.read_bytes()
    result = {"python": platform.python_version(), "input": str(PROFILE.relative_to(ROOT)),
              "input_sha256": hashlib.sha256(raw).hexdigest(), "ground_geometry_500ms": ground_coverage(json.loads(raw)),
              "coarse_slodar": coarse_slodar(), "photons": photon_budget(), "footprints": footprint_examples()}
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "geometry_photons.json"
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
