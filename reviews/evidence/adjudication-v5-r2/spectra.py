"""Independent circular-aperture spectral audit. Run from any directory with Python -B.

With no argument, write spectra.json beside this file. The calculations use no
review or project modules. Inputs are the released profile and station centers.
Positive crosswind offset is perpendicular to wind; correlation axes are named
relative to the offset so that rotations of the physical axes are unambiguous.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import scipy
from scipy.integrate import quad
from scipy.interpolate import BSpline
from scipy.optimize import brentq
from scipy.special import gamma, j0, j1, kv, roots_legendre

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PERIODS = (1, 2, 5, 10)
OFFSETS = (0, 0.5, 1, 2.3, 3.4, 5.7, 11.5)
DIAMETERS = (0.5, 1, 2, 4)
PROFILE = json.loads((ROOT / "experiments/fixed_sector_pilot.json").read_text())
COMPONENTS = [(c["pitch_m"], c["coefficient_rms_nm"]) for c in PROFILE["spline_components"]]


def panels(edges, order):
    """Gauss-Legendre nodes and weights for independent adjacent intervals."""
    nodes, weights = roots_legendre(order)
    middle = (edges[1:] + edges[:-1]) / 2
    half_width = np.diff(edges) / 2
    return (middle[:, None] + half_width[:, None] * nodes).ravel(), (half_width[:, None] * weights).ravel()


def disk(diameter, f):
    x = np.pi * diameter * f
    return 2 * j1(x) / x


def outer_filter(f, outer):
    return (f**2 / (f**2 + outer**(-2)))**(11/6)


def radial_nodes(max_frequency, order):
    # At f=0 the Kolmogorov differential weight is f^(-2/3) df = 3 dt
    # using f=t^3. Split the low-frequency integration exactly at each target
    # radial band edge. Above f=1 resolve both the aperture and offset factors.
    t_edges = np.unique(np.r_[np.linspace(0, 1, 17), [p**(-1/3) for p in PERIODS]])
    t, wt = panels(t_edges, order)
    f, wf = panels(np.arange(1, max_frequency + 0.125, 0.25), order)
    return np.r_[t**3, f], np.r_[3 * wt, wf * f**(-2/3)]


def axis_summary(perpendicular, parallel):
    return {"perpendicular_to_offset": float(perpendicular), "parallel_to_offset": float(parallel),
            "trace_mean": float((perpendicular + parallel) / 2)}


def disk_fourier(outer, max_frequency=512, order=20):
    f, df_weight = radial_nodes(max_frequency, order)
    weights = df_weight * outer_filter(f, outer)
    amplitudes = {d: disk(d, f) for d in DIAMETERS}
    variances = {d: weights @ a**2 for d, a in amplitudes.items()}
    axes = {}
    for s in OFFSETS:
        if s == 0:
            axes[s] = (np.ones_like(f), np.ones_like(f))
            continue
        z = 2*np.pi*f*s
        # 2 J1(z)/z = J0(z)+J2(z). The angular factors are
        # 2 <sin^2(theta) cos(z cos(theta))> and 2 <cos^2(theta) cos(...)>.
        perpendicular = 2*j1(z)/z
        axes[s] = (perpendicular, 2*j0(z) - perpendicular)

    def correlations(a, b):
        cross = weights * amplitudes[a] * amplitudes[b] / np.sqrt(variances[a]*variances[b])
        return {f"{s:g}": axis_summary(cross @ perp, cross @ parallel)
                for s, (perp, parallel) in axes.items()}

    rows = {}
    for d, a in amplitudes.items():
        spectral_weight = weights * a**2
        variance = variances[d]
        def half_integral(t):
            return quad(lambda u: 3*outer_filter(u**3, outer)*disk(d, u**3)**2,
                        0, t, epsabs=2e-12, epsrel=2e-12)[0] - variance/2
        t_med = brentq(half_integral, 0, 1, xtol=1e-14)
        rows[f"{d:g}"] = {
            "period_fraction_above_m": {str(p): float(spectral_weight[f < 1/p].sum()/variance) for p in PERIODS},
            "median_period_m": t_med**(-3),
            "one_axis_rms_arcsec_for_500nm_r0_0.13m":
                float(np.sqrt(np.pi*.023*.13**(-5/3)*(500e-9)**2*variance)*180*3600/np.pi),
            "dimensional_variance_integral": float(variance),
            "axis_correlation_by_offset_m": correlations(d, d),
        }
    return {"matched_diameter_m": rows, "unequal_diameter_0.5m_vs_2m": correlations(.5, 2)}


def boundary_covariance(da, db, separation, outer, count):
    """Real-space oracle. Disk-average gradient = perimeter integral of phase * normal / area.

    Each axis is normalized by its own variance separately outside this function.
    The multipliers 1/R arise from perimeter/area. Global constants cancel.
    """
    angle = 2*np.pi*(np.arange(count) + .5)/count
    x, y = np.cos(angle), np.sin(angle)
    dx = da/2*x[:, None] - db/2*x[None, :] - separation
    dy = da/2*y[:, None] - db/2*y[None, :]
    r = np.hypot(dx, dy)
    if np.isinf(outer):
        structure = r**(5/3)
    else:
        nu = 5/6
        k = 2*np.pi*r/outer
        structure = np.zeros_like(k)
        positive = k > 0
        u = k[positive]
        structure[positive] = 1 - (2**(1-nu)/gamma(nu))*u**nu*kv(nu, u)
    return np.array([-y @ structure @ y, -x @ structure @ x])/(count**2*da*db)


def boundary_check(outer, count):
    diameters = (.5, 2)
    variances = {d: boundary_covariance(d, d, 0, outer, count) for d in diameters}
    result = {}
    for a, b in ((.5, .5), (2, 2), (.5, 2)):
        result[f"{a:g}/{b:g}"] = {}
        for s in (0, 2.3, 3.4, 5.7):
            axes = boundary_covariance(a, b, s, outer, count)/np.sqrt(variances[a]*variances[b])
            result[f"{a:g}/{b:g}"][str(s)] = axis_summary(*axes)
    return result


def spline_spectrum():
    # Independent cubature. Angular symmetry suffices for the two variances.
    # Integrate on separate Gauss panels with the radial thresholds as boundaries.
    fr, wr = panels(np.unique(np.r_[np.arange(0, 8 + .0625, .125), [1/p for p in PERIODS]]), 12)
    angle, wa = panels(np.linspace(0, np.pi/2, 13), 12)
    fx, fy = fr[:, None]*np.cos(angle), fr[:, None]*np.sin(angle)
    psd = sum((amp*p)**2*np.sinc(p*fx)**8*np.sinc(p*fy)**8 for p, amp in COMPONENTS)
    output = {}
    for d in (.5, 2):
        measure = 4*(wr*fr*disk(d, fr)**2)[:, None]*wa*psd
        wx, wy = measure*(2*np.pi*fx)**2, measure*(2*np.pi*fy)**2
        vx, vy = wx.sum(), wy.sum()
        corr = {}
        for s in OFFSETS:
            phase = np.cos(2*np.pi*fx*s)
            corr[f"{s:g}"] = axis_summary((wy*phase).sum()/vy, (wx*phase).sum()/vx)
        output[f"{d:g}"] = {
            "one_axis_variance_nm2_per_m2": float(vx),
            "period_fraction_above_m": {str(p): float(wx[fr < 1/p].sum()/vx) for p in PERIODS},
            "axis_correlation_by_offset_m": corr,
        }
    return output


def fixed_knot_rows(x0, y0, separation, pair_samples):
    """Dot products of independent random-coefficient weights at two centers.

    Each uses P0's sampled geometric SH footprint and two-point 1 ms shutter.
    This tests a hypothetical crosswind-displaced copy of each actual narrow pad.
    """
    rows = [[], []]
    for pitch, rms in COMPONENTS:
        knots_x = np.arange(np.floor((x0-.25)/pitch)-2, np.ceil((x0+separation+.25)/pitch)+3)
        knots_y = np.arange(np.floor((y0-.25)/pitch)-2, np.ceil((y0+.26)/pitch)+3)
        spline = BSpline.basis_element(np.arange(-2, 3), extrapolate=False)
        deriv = spline.derivative()
        for i, offset in enumerate((0, separation)):
            dx = (x0+pair_samples[0]+offset)[:, None]/pitch-knots_x
            dy = (y0+pair_samples[1])[:, None]/pitch-knots_y
            bx, by = np.nan_to_num(spline(dx)), np.nan_to_num(spline(dy))
            gx, gy = np.nan_to_num(deriv(dx)), np.nan_to_num(deriv(dy))
            factor = rms/(pitch*len(dx))
            rows[i].append(factor*np.stack([(bx.T@gy).ravel(), (gx.T@by).ravel()]))
    first, second = (np.concatenate(part, axis=1) for part in rows)
    va = np.einsum("ij,ij->i", first, first)
    vb = np.einsum("ij,ij->i", second, second)
    cab = np.einsum("ij,ij->i", first, second)
    return {"variance_first_nm2_per_m2_perpendicular_parallel": va.tolist(),
            "correlation": axis_summary(*(cab/np.sqrt(va*vb)))}


def fixed_knot_examples():
    profile_results = json.loads((ROOT / "experiments/fixed_sector_results.json").read_text())
    centers = profile_results["arms"]["narrow"]["station_centres_m"]
    diameter, count = PROFILE["helper_aperture_m"], PROFILE["helper_pupil_samples"]
    i, j = np.meshgrid(np.arange(count)-(count-1)/2, np.arange(count)-(count-1)/2)
    inside = i*i + j*j <= ((count-1)/2)**2
    x = i[inside]*diameter/(count-1)
    y = j[inside]*diameter/(count-1)
    shutter = (.5 + np.array([-1., 1.])/np.sqrt(12))*PROFILE["wind_north_mps"]*PROFILE["exposure_s"]
    samples = (np.tile(x, 2), (y[None, :]+shutter[:, None]).ravel())
    return {name: {"source_enu_m": list(center[:2]),
                   **fixed_knot_rows(*center[:2], 3.4, samples)}
            for name, center in centers.items()}


def numeric_max_abs_change(coarse, fine):
    if isinstance(coarse, dict):
        return max(numeric_max_abs_change(coarse[k], fine[k]) for k in coarse)
    return abs(coarse - fine)


def main():
    all_vk = {}
    convergence = {}
    real_check = {}
    real_comparison = {}
    for l0 in (25, 50, 10000, math.inf):
        name = str(l0)
        all_vk[name] = disk_fourier(l0)
        coarse = disk_fourier(l0, 256, 14)
        convergence[name] = numeric_max_abs_change(coarse, all_vk[name])
        if l0 in (25, math.inf):
            real_check[name] = boundary_check(l0, 256)
            real_comparison[name] = {}
            for key, by_offset in real_check[name].items():
                a, b = key.split("/")
                frequency = (all_vk[name]["matched_diameter_m"][a]["axis_correlation_by_offset_m"]
                             if a == b else all_vk[name]["unequal_diameter_0.5m_vs_2m"])
                real_comparison[name][key] = max(numeric_max_abs_change(row, frequency[s])
                                                  for s, row in by_offset.items())
    # Weber-Schafheitlin integral of x^(-8/3) J_1(x)^2 on [0,infinity).
    m = 8/3
    moment = gamma(m)*gamma(1+(1-m)/2)/(2**m * gamma((m+1)/2)**2 * gamma(1+(1+m)/2))
    coefficient = .023 * np.pi * 4 * np.pi**(-1/3) * moment
    v5 = json.loads((ROOT/"reviews/evidence/v5/aperture_scales.json").read_text())
    old = v5["von_karman"]["inf"]["0.5 m"]
    full = all_vk["inf"]["matched_diameter_m"]["0.5"]
    comparison = {"v5_G_tilt_coefficient": v5["kolmogorov_gtilt_coefficient_check"],
                  "analytic_G_tilt_coefficient_for_0.023_PSD": coefficient,
                  "numerical_G_tilt_coefficient_for_0.023_PSD":
                      .023*np.pi*.5**(1/3)*full["dimensional_variance_integral"],
                  "D_0.5_v5_mean_rho_3.4m": old["correlation_vs_crosswind_offset"]["3.4 m"]["mean"],
                  "D_0.5_corrected_mean_rho_3.4m": full["axis_correlation_by_offset_m"]["3.4"]["trace_mean"],
                  "D_0.5_low_frequency_lost_fraction":
                      3*(1e-5)**(1/3)/full["dimensional_variance_integral"]}
    misses = {str(a): {"mispointing_at_fixed_downrange_m": 65*np.tan(np.deg2rad(a)),
                       "closest_approach_to_center_m": 65*np.sin(np.deg2rad(a)),
                       "transit_lag_at_closest_approach_s_for_10mps": 6.5*np.cos(np.deg2rad(a))}
              for a in (2, 3, 5, 10)}
    result = {"environment": {"python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__},
              "vk_by_outer_scale_m": all_vk, "v5_infinite_outer_scale_comparison": comparison,
              "independent_phase_structure_function_perimeter_quadrature": real_check,
              "max_abs_correlation_difference_perimeter_vs_spectral": real_comparison,
              "max_abs_change_all_spectral_fields_on_refinement_256_to_512_cycles_per_m": convergence,
              "phase_averaged_P0_spline_by_diameter_m": spline_spectrum(),
              "fixed_knot_narrow_pad_vs_east_displaced_copy_3.4m": fixed_knot_examples(),
              "65m_angular_geometry_by_error_deg": misses}
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "spectra.json"
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
