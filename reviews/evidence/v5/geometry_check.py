"""Independent raster check of direct (transported) helper coverage and contact times.

Rasterises the future 39 m pupil at h=1 cm. A target point u at lead tau was directly
sampled if, for some helper i and exposure window [a, a+T], the source position
u - (0, V(tau + a + f T)), f in [0,1], fell inside helper disc i. Imports no project code.
"""
import json, sys
import numpy as np
root = sys.argv[1]
prof = json.load(open(f"{root}/experiments/fixed_sector_pilot.json"))
res = json.load(open(f"{root}/experiments/fixed_sector_results.json"))
R, V, T, ages, rh = 19.5, prof["wind_north_mps"], prof["exposure_s"], prof["exposure_end_ages_s"], prof["helper_aperture_m"] / 2
h = 0.01
g = np.arange(-R + h / 2, R, h)
X, Y = np.meshgrid(g, g, indexing="ij")
pupil = X**2 + Y**2 < R * R
x, y = X[pupil], Y[pupil]
def ring(r, n, c, w=None):
    a = np.deg2rad(c + 360 * np.arange(n) / n) if w is None else np.deg2rad(c + (np.arange(n) / (n - 1) - .5) * w)
    return r * np.column_stack((np.cos(a), np.sin(a)))
arms = {"ground_null": ring(65, 8, 0), "in_pupil": ring(18.5, 8, 270, 36), "uniform": ring(20.2, 8, 0),
        "narrow": ring(20.2, 8, 270, 36), "wide": ring(20.2, 8, 270, 110), "radius_shift": ring(23.6, 8, 270, 36)}
out = {}
for lead in prof["leads_ms"]:
    tau = lead / 1000
    s = V * tau
    d = np.sqrt(R * R - x * x)
    crescent = y < -d + s
    for name, cen in arms.items():
        hit = np.zeros(len(x), bool)
        for cx, cy in cen:
            dx2 = (x - cx) ** 2
            near = dx2 < rh * rh
            if not near.any():
                continue
            half = np.sqrt(np.maximum(rh * rh - dx2[near], 0))
            for a in ages:
                # source y range during the window; disc chord at this x is [cy-half, cy+half]
                ylo = y[near] - V * (tau + a + T); yhi = y[near] - V * (tau + a)
                hit[np.flatnonzero(near)[(ylo < cy + half) & (yhi > cy - half)]] = True
        pub = res["arms"][name]["leads"][str(lead)]["direct_coverage"]
        out.setdefault(name, {})[lead] = {
            "whole_pct_mine": 100 * hit.mean(), "whole_pct_pub": 100 * pub["within_full_pupil_fraction"],
            "new_pct_of_pupil_mine": 100 * (hit & crescent).mean(), "new_pct_of_pupil_pub": 100 * pub["new_as_full_pupil_fraction"],
            "new_pct_of_crescent_mine": 100 * (hit & crescent).sum() / max(crescent.sum(), 1)}
for name, rows in out.items():
    print(name, " | ".join(f"{L}ms whole {v['whole_pct_mine']:.4f}/{v['whole_pct_pub']:.4f} new {v['new_pct_of_pupil_mine']:.4f}/{v['new_pct_of_pupil_pub']:.4f} ({v['new_pct_of_crescent_mine']:.2f}% of crescent)" for L, v in rows.items()))
# Ground null: closest approach of any sampled parcel to the future pupil at 500 ms (aligned southern station)
cy = -65.0; a_old = max(ages) + T; tau = 0.5
gap = (-R) - (cy + rh + V * (a_old + tau))
print(f"ground null aligned station: sampled parcel top edge at {cy + rh + V*(a_old+tau):.3f} m vs pupil edge -19.5 m -> gap {gap:.3f} m")
# Contact times of compact marks (support 0.45 m) centred on narrow stations
cen = arms["narrow"]
first = [((np.sqrt((R + 0.45) ** 2 - cx ** 2)) + cy) / V for cx, cy in cen]
centre_in = [((-np.sqrt(R * R - cx ** 2)) - cy) / V for cx, cy in cen]
full_in = [((np.sqrt((R - 0.45) ** 2 - cx ** 2)) * -1 - cy) / V for cx, cy in cen]
print("mark first contact ms", np.round(1000 * np.array([-f for f in first]), 2) if False else np.round(1000 * np.array([(-cy - np.sqrt((R + .45) ** 2 - cx ** 2)) / V for cx, cy in cen]), 2))
print("mark centre entry ms", np.round(1000 * np.array(centre_in), 2))
print("helper fresh disc first contact ms", np.round(1000 * np.array([(-cy - np.sqrt((R + rh) ** 2 - cx ** 2)) / V for cx, cy in cen]), 2))
json.dump(out, open("geometry_check.json", "w"), indent=1)
