"""Independent P0 check of geometry, orientation, main WFS sampling and layout scores.

Reads the original JSON profile only. Pupil bins are generated with integer arithmetic.
BSpline.design_matrix and its degree-lowering derivative generate the tensor basis.
Inference factors the *coefficient* precision and adds helper observations by a
64-row conditional update. No project, donor or review implementation is imported.
"""
import argparse
import json
import math
import platform
from pathlib import Path

import numpy as np
import scipy
from scipy import sparse
from scipy.interpolate import BSpline
from scipy.linalg import cho_factor, cho_solve, cholesky, solve_triangular
from scipy.special import roots_legendre

ROOT = Path(__file__).resolve().parents[3]
PROFILE = json.loads((ROOT / "experiments/fixed_sector_pilot.json").read_text())
R = PROFILE["main_aperture_m"] / 2
RH = PROFILE["helper_aperture_m"] / 2
T = PROFILE["exposure_s"]
AGES = np.array(PROFILE["exposure_end_ages_s"])
SPEED = PROFILE["wind_north_mps"]
LEADS = PROFILE["leads_ms"]
SPOT = np.deg2rad(PROFILE["centroid_spot_rms_arcsec"] / 3600) * 1e9
BASE = [(c["pitch_m"], c["coefficient_rms_nm"]) for c in PROFILE["spline_components"]]


def sector(radius, width):
    phi = np.deg2rad(np.linspace(-width / 2, width / 2, 8))
    return radius * np.column_stack((np.sin(phi), -np.cos(phi)))


NARROW = sector(20.2, 36)
LAYOUTS = {"narrow": NARROW, "internal": sector(18.5, 36), "wide": sector(20.2, 110),
           "shifted": sector(23.6, 36), "mirror": NARROW * [1, -1]}


def one_dim(x, h, d, half):
    # Cardinal degree-p splines have support [t_i,t_{i+p+1}].
    # With these knots, the degree-3 column i is centred at (i-half)*h.
    knots = np.arange(-half - 2, half + 3, dtype=float)
    x = x / h
    if not d:
        return BSpline.design_matrix(x, knots, 3).tocsr()
    quad = BSpline.design_matrix(x, knots, 2).tocsr()
    return (quad[:, :-1] - quad[:, 1:]) / h


def axis_stencil(values, h, half, derivative):
    unique, idx = np.unique(values, return_inverse=True)
    # Use the same four cubic columns for the value and its derivative.
    first = np.floor(unique / h).astype(int) - 1 + half
    cols = first[:, None] + np.arange(4)
    a = one_dim(unique, h, derivative, half).toarray()
    return cols[idx], np.take_along_axis(a, cols, axis=1)[idx]


def sample(xy, components, axis=None):
    values, indices, offset = [], [], 0
    for h, amp in components:
        half = math.ceil(PROFILE["basis_extent_m"] / h) + 2
        i, bx = axis_stencil(xy[:, 0], h, half, axis == 0)
        j, by = axis_stencil(xy[:, 1], h, half, axis == 1)
        indices.append((offset + i[:, :, None] * (2 * half + 1) + j[:, None, :]).reshape(-1, 16))
        values.append((amp * bx[:, :, None] * by[:, None, :]).reshape(-1, 16))
        offset += (2 * half + 1)**2
    vals = np.hstack(values)
    cols = np.hstack(indices)
    out = sparse.csr_matrix((vals.ravel(), cols.ravel(), np.arange(len(xy) + 1) * vals.shape[1]),
                            shape=(len(xy), offset))
    out.eliminate_zeros()
    return out


def optic(radius, n, placement="native", samples_per_lenslet=8):
    # Integer disk and half-open subapertures implement the pinned donor definition.
    span = samples_per_lenslet * n
    if placement == "native":
        ticks = np.arange(span + 1)
        numerator = 2 * ticks - span
    else:
        ticks = np.arange(span)
        numerator = 2 * ticks + 1 - span
    cell = np.minimum(ticks // samples_per_lenslet, n - 1)
    xx, yy = np.meshgrid(numerator, numerator)
    inside = xx**2 + yy**2 <= span**2
    label = cell[:, None] * n + cell[None, :]
    counts = np.bincount(label[inside], minlength=n*n)
    full_counts = np.bincount(label.ravel(), minlength=n*n)
    keep = counts / full_counts >= PROFILE["min_lenslet_fill_fraction"]
    accepted = inside & keep[label]
    ids, index = np.unique(label[accepted], return_inverse=True)
    xy = radius / span * np.column_stack((xx[accepted], yy[accepted]))
    mean = sparse.csr_matrix((1.0 / counts[label[accepted]], (index, np.arange(len(index)))),
                             shape=(len(ids), len(index)))
    electrons = (PROFILE["helper_detected_electrons_per_exposure"] * (radius / RH)**2
                 * counts[ids] / np.count_nonzero(inside))
    sigmas = SPOT / np.sqrt(electrons)
    cell_id = np.where(accepted, label, -1)
    mirror_id = np.where(cell_id >= 0, (n - 1 - cell_id // n) * n + cell_id % n, -1)
    active = set(ids.tolist())
    reflected = {(n - 1 - i // n) * n + i % n for i in active}
    stats = {"pitch_m": 2 * radius / n, "lenslets": len(ids),
             "retained_fill_min": float(np.min(counts[ids] / full_counts[ids])),
             "active_pixel_fraction": float(np.count_nonzero(accepted) / np.count_nonzero(inside)),
             "available_electrons": PROFILE["helper_detected_electrons_per_exposure"] * (radius / RH)**2,
             "retained_electrons": float(electrons.sum()),
             "electrons_per_lenslet_min_median_max": np.percentile(electrons,[0,50,100]).tolist(),
             "slope_noise_nm_per_m_min_median_max": np.percentile(sigmas,[0,50,100]).tolist(),
             "asymmetric_valid_ids_symmetric_difference": len(active ^ reflected),
             "pupil_samples": int(inside.sum()),
             "pupil_samples_with_reflection_mismatch": int(np.count_nonzero(inside & (cell_id[::-1] != mirror_id)))}
    return xy, mean, sigmas, stats


def rows(optics, centre, components, speed):
    local, pool, sigma, _ = optics
    blocks = []
    z, w = roots_legendre(2)
    for a in AGES:
        for axis in (0, 1):
            block = None
            for zi, wi in zip(z, w):
                shift = np.array(centre) + [0, speed * (a + T * (1 + zi)/2)]
                contribution = (wi / 2) * (pool @ sample(local + shift, components, axis))
                block = contribution if block is None else block + contribution
            blocks.append(block)
    return sparse.vstack(blocks, format="csr"), np.tile(sigma, 2 * len(AGES))


def intervals_at_x(x, shift, mode):
    half = math.sqrt(max(0, R*R-x*x))
    top = half if mode == "whole" else min(half, -half + shift)
    if mode != "covered":
        return [(-half, top)]
    ranges = []
    for cx, cy in NARROW:
        if abs(x - cx) >= RH:
            continue
        d = math.sqrt(max(0, RH*RH - (x-cx)**2))
        for a in AGES:
            lower = max(-half, cy + SPEED*a + shift - d)
            upper = min(top, cy + SPEED*(a+T) + shift + d)
            if lower < upper:
                ranges.append((lower, upper))
    union = []
    for lo, hi in sorted(ranges):
        if union and lo <= union[-1][1]:
            union[-1] = (union[-1][0], max(union[-1][1], hi))
        else:
            union.append((lo, hi))
    return union


def points(lead, region, sign, components, order=10, registered=False):
    shift = SPEED * lead / 1000
    if registered:
        nx, ny = PROFILE["target_quadrature"].values()
        theta = -np.pi/2 + (np.arange(nx)+.5)*np.pi/nx
        x = R * np.sin(theta); half = R * np.cos(theta)
        height = 2*half if region == "whole" else np.minimum(shift, 2*half)
        y = -half[:, None] + height[:, None]*(np.arange(ny)+.5)/ny
        coords = np.column_stack((np.repeat(x, ny), sign*(y.ravel()-shift)))
        return coords, np.repeat(np.pi/nx * half*height/ny, ny)
    x_edges = [-R, R]
    if shift < 2*R:
        tangent = math.sqrt(R*R - (shift/2)**2)
        x_edges.extend([-tangent,tangent])
    for pitch, _ in components:
        x_edges.extend(np.arange(-R//pitch, R//pitch+1) * pitch)
    if region == "covered":
        for cx, cy in NARROW:
            x_edges.extend([cx-RH, cx+RH])
            # Add x crossings of each end-cap with lower and upper circular crescents.
            for a in np.r_[AGES, AGES+T]:
                yc = cy + SPEED*a + shift
                for main_y in (0, shift):
                    b = yc - main_y
                    sep = math.hypot(cx, b)
                    if abs(R-RH) < sep < R+RH:
                        k = (R*R + sep*sep - RH*RH) / (2 * sep)
                        perp = math.sqrt(max(0, R*R-k*k))
                        x_edges.extend([(k*cx+perp*b)/sep, (k*cx-perp*b)/sep])
    thetas = np.unique(np.arcsin(np.clip(np.array(x_edges)/R,-1,1)))
    z, w = roots_legendre(order)
    y_nodes, y_weights = roots_legendre(4)
    pts, wt = [], []
    knots = np.unique(np.concatenate([np.arange(-30//k, 30//k+1) * k + shift for k,_ in components]))
    for lo, hi in zip(thetas[:-1], thetas[1:]):
        theta = lo + (1+z)*(hi-lo)/2
        for t, wx in zip(theta, w*(hi-lo)/2 * R*np.cos(theta)):
            x = R*math.sin(t)
            for bottom, top in intervals_at_x(x, shift, region):
                cuts = np.r_[bottom, knots[(knots > bottom) & (knots < top)], top]
                dy = np.diff(cuts)
                yy = (cuts[:-1, None] + (1+y_nodes)*dy[:,None]/2).ravel()
                pts.append(np.column_stack((np.full(len(yy), x), sign*(yy-shift))))
                wt.append((wx*dy[:,None]*y_weights/2).ravel())
    return np.vstack(pts), np.concatenate(wt)


def model(n, components, sign, placement, labels, leads, compare_registered=False, samples_per_lenslet=8):
    optics = optic(R, n, placement, samples_per_lenslet)
    hm, sm = rows(optics, (0,0), components, sign*SPEED)
    help_optics = optic(RH, 1)
    helper_rows = {}
    for label in labels:
        helper_rows[label] = sparse.vstack([rows(help_optics, c, components, sign*SPEED)[0]
                                            for c in LAYOUTS[label]], format="csr")
    # Restrict coefficient precision to variables touched by observations or targets.
    used = np.unique(np.concatenate([hm.indices, *(a.indices for a in helper_rows.values())]))
    region_list = ["whole", "entry"]
    if compare_registered:
        region_list.extend(["covered", "whole_registered", "entry_registered"])
    targets = {}
    for lead in leads:
        for region in region_list:
            is_register = region.endswith("_registered")
            xy, weights = points(lead, region.split("_")[0], sign, components, registered=is_register)
            t = sample(xy, components)
            used = np.union1d(used, np.unique(t.indices))
            targets[lead,region] = t, weights
    hm = hm[:,used].multiply((1/sm)[:,None]).tocsr()
    precision = (hm.T @ hm).toarray()
    precision.flat[::len(used)+1] += 1.0
    post = cho_solve(cho_factor(precision, lower=True), np.eye(len(used)))
    effects = {}
    for label,h in helper_rows.items():
        h = h[:,used]
        hp = h @ post
        noise = np.tile(help_optics[2]**2, 8 * 2 * len(AGES))
        cond = h @ hp.T + np.diag(noise)
        effects[label] = solve_triangular(cholesky(cond, lower=True), hp, lower=True).T
    output = {}
    for lead in leads:
        cells = {}
        for region in region_list:
            tt, wt = targets[lead,region]
            tt = tt[:,used]
            area = float(wt.sum())
            w = wt / area
            mu = tt.T @ w
            if region.startswith("whole"):
                if region == "whole":
                    piston = mu
                else:
                    registered_piston = mu
            ref = registered_piston if region.endswith("_registered") else piston
            local = (tt.T @ tt.multiply(w[:,None])).tocoo()
            mse = float(local.data @ post[local.row,local.col] - 2*mu @ post @ ref + ref @ post @ ref)
            cell = {"area_m2": area, "main_mse_nm2": mse}
            for label, effect in effects.items():
                centered = tt @ effect - ref @ effect
                gain = float(w @ np.sum(centered*centered, axis=1))
                cell[label] = {"delta_nm2": gain, "gain_pct": 100*gain / mse}
            if "narrow" in labels and "internal" in labels:
                cell["narrow_vs_internal_pct"] = 100 * (cell["narrow"]["delta_nm2"] - cell["internal"]["delta_nm2"]) / (mse-cell["internal"]["delta_nm2"])
            cells[region] = cell
        if "covered" in cells:
            covered_gain = cells["covered"]["area_m2"] * cells["covered"]["narrow"]["delta_nm2"]
            total_gain = cells["entry"]["area_m2"] * cells["entry"]["narrow"]["delta_nm2"]
            cells["covered_fraction_of_entry_integrated_gain_pct"] = 100 * covered_gain/total_gain
        output[str(lead)] = cells
    return {"optics": optics[3], "active_coefficients": len(used), "results": output}


def geometry():
    shift = SPEED * .5
    area = math.pi*R**2
    sep = shift/(2*R)
    entry = 2 * R**2 * (math.asin(sep) + sep*math.sqrt(1-sep*sep))
    samples = {}
    for order in (6,12,24,48):
        _, w = points(500,"covered",1,BASE,order=order)
        samples[order] = {"area_m2": float(w.sum()), "pct_whole": 100*w.sum()/area,
                          "pct_entry": 100*w.sum()/entry}
    return {"null_clearance_m":65-R-RH-SPEED*(.5+AGES.max()+T), "entry_m2": entry,
            "first_possible_aligned_age_plus_lead_including_exposure_s": (65-R-RH)/SPEED,
            "first_possible_end_age_for_half_second_lead_s": (65-R-RH)/SPEED - T - .5,
            "narrow_coverage_in_entry_by_order":samples}


def shutter():
    xy = optic(RH,1)[0]
    x, y0 = xy.T
    def mean_north_opd(shift):
        y = y0+shift
        t = np.clip((np.hypot(x,y)-.27)/.18,0,1)
        return 100 * np.mean(y*(1 - t*t*(3 - 2*t)))
    exact = (mean_north_opd(.51) - mean_north_opd(.50))/.01
    result = {"exact_north_gradient_nm_per_m":exact}
    for n in [2,4,8,16,32]:
        z,w = roots_legendre(n)
        y = y0 + .505 + .005*z[:,None]
        r = np.hypot(x,y)
        t = np.clip((r-.27)/.18,0,1)
        gradient = 100 * (1-t*t*(3-2*t)-6*t*(1-t)/.18*y*y/r)
        estimate = float((w/2) @ gradient.mean(axis=1))
        result[str(n)] = {"estimate":estimate, "relative_error_pct":100*(estimate/exact-1)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("layout_check.json"))
    args = parser.parse_args()
    out = {"versions":{"python":platform.python_version(), "numpy":np.__version__, "scipy":scipy.__version__},
           "geometry":geometry(), "shutter":shutter(), "helper_optic":optic(RH,1)[3]}
    cases = {"native_8":(8,BASE,1,"native",list(LAYOUTS),LEADS,True),
             "native_16":(16,BASE,1,"native",["narrow","internal"],[10,500]),
             "native_32":(32,BASE,1,"native",["narrow","internal"],[10,500]),
             "reverse_wind_actual_8":(8,BASE,-1,"native",["narrow","mirror"],[10,500]),
             "symmetric_midpoints_8":(8,BASE,1,"symmetric",["narrow","mirror","internal"],[10,500]),
             "symmetric_midpoints_8_reversal":(8,BASE,-1,"symmetric",["narrow","mirror"],[10,500]),
             "symmetric_midpoints_16":(16,BASE,1,"symmetric",["narrow","internal"],[10]),
             "symmetric_midpoints_32":(32,BASE,1,"symmetric",["narrow","internal"],[10]),
             "prior_2m_only":(8,[(2,120)],1,"native",["narrow"],[500]),
             "prior_2m_10m":(8,[(2,120),(10,250)],1,"native",["narrow"],[500])}
    for name, args_ in cases.items():
        print(name, flush=True)
        out[name] = model(*args_)
    args.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
