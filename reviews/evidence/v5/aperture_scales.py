"""What a single-lenslet helper tilt measures, by spatial scale and lateral offset.

Usage: python -B aperture_scales.py <project_root> <out.json>

Compares a von Karman phase spectrum (r0 = 0.13 m at 500 nm and L0 = 25 m, the
values in configs/examples/multi-ring.yaml L91-92) with the P0 two-scale cubic
B-spline prior read from experiments/fixed_sector_pilot.json. Imports no project
code. All tilts are one-axis G-tilts (aperture-averaged phase gradient) of a
filled circular aperture of diameter D.

Outputs:
  * share of tilt variance from spatial periods longer than P;
  * correlation of tilt between two equal apertures offset across the wind;
  * lateral miss at 65 m for a given wind-direction error;
  * lowest height separable by star angle, h_min = (aperture or subaperture) / dtheta;
  * a rough photon budget for a 0.5 m aperture (assumptions stated in the JSON).
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.special import j0, j1, jv

LAMBDA = 0.5e-6
R0 = 0.13
L0_LIST = (25.0, 50.0, np.inf)
APERTURES = (0.5, 1.0, 2.0, 4.0)
PERIODS = (1.0, 2.0, 5.0, 10.0)
OFFSETS = (0.5, 1.0, 2.3, 3.4, 5.7, 11.5)

root = Path(sys.argv[1])
out = Path(sys.argv[2])
profile = json.loads((root / "experiments" / "fixed_sector_pilot.json").read_text())
helper_d = float(profile["helper_aperture_m"])
splines = profile["spline_components"]

# ---------- von Karman, radial integrals (angular part done analytically) ----------
f = np.exp(np.linspace(np.log(1e-5), np.log(300.0), 600_000))


def aperture2(d, freq):
    x = np.pi * d * freq
    return (2 * j1(x) / x) ** 2


def vk_weight(d, l0):
    """Integrand in f of the one-axis G-tilt variance, rad^2 of angle per (1/m).

    var = (lambda/2pi)^2 * int (2 pi f_x)^2 |A|^2 Phi d^2f = pi lambda^2 int f^3 |A|^2 Phi df,
    Phi = 0.023 r0^(-5/3) (f^2 + 1/L0^2)^(-11/6).
    """
    f0sq = 0.0 if np.isinf(l0) else 1.0 / l0 ** 2
    phi = 0.023 * R0 ** (-5.0 / 3.0) * (f * f + f0sq) ** (-11.0 / 6.0)
    return np.pi * LAMBDA ** 2 * f ** 3 * aperture2(d, f) * phi


def trap(y, x=f):
    return float(np.trapezoid(y, x))


def label(l0):
    return "inf" if np.isinf(l0) else f"{l0:g}"


vk = {}
for l0 in L0_LIST:
    rows = {}
    for d in APERTURES:
        w = vk_weight(d, l0)
        tot = trap(w)
        cum = np.concatenate([[0.0], np.cumsum(0.5 * (w[1:] + w[:-1]) * np.diff(f))]) / tot
        f_med = float(f[np.searchsorted(cum, 0.5)])
        share = {f">{p:g} m": trap(np.where(f < 1.0 / p, w, 0.0)) / tot for p in PERIODS}
        corr = {}
        for s in OFFSETS:
            z = 2 * np.pi * f * s
            along = trap(w * (j0(z) + jv(2, z))) / tot    # tilt component along the wind
            across = trap(w * (j0(z) - jv(2, z))) / tot   # tilt component across the wind
            corr[f"{s:g} m"] = {"along_wind_tilt": along, "cross_wind_tilt": across,
                                "mean": 0.5 * (along + across)}
        rows[f"{d:g} m"] = {
            "tilt_rms_arcsec_one_axis": float(np.sqrt(tot) * 206265.0),
            "share_of_variance_from_periods": share,
            "median_period_m": 1.0 / f_med,
            "correlation_vs_crosswind_offset": corr,
        }
    vk[label(l0)] = rows

# Sanity check of the absolute scale: Kolmogorov one-axis G-tilt coefficient,
# var = c (lambda/D)^2 (D/r0)^(5/3); literature value c ~ 0.17.
d = 0.5
c_kolmo = (vk["inf"]["0.5 m"]["tilt_rms_arcsec_one_axis"] / 206265.0) ** 2 / (
    (LAMBDA / d) ** 2 * (d / R0) ** (5.0 / 3.0))

# ---------- P0 cubic B-spline prior, 2-D polar integration ----------
def sinc(u):
    return np.sinc(u)  # sin(pi u)/(pi u)


fr = np.linspace(1e-5, 6.0, 6000)
ang = np.linspace(0.0, 2 * np.pi, 1441)[:-1] + np.pi / 1440
FR, ANG = np.meshgrid(fr, ang, indexing="ij")
FX, FY = FR * np.cos(ANG), FR * np.sin(ANG)
S = np.zeros_like(FR)
for comp in splines:
    p, amp = float(comp["pitch_m"]), float(comp["coefficient_rms_nm"])
    S += amp ** 2 * p ** 2 * sinc(p * FX) ** 8 * sinc(p * FY) ** 8   # OPD PSD, nm^2 m^2
dA = (fr[1] - fr[0]) * (ang[1] - ang[0]) * FR


def spline_tilt(d):
    a2 = aperture2(d, FR)
    wx = (2 * np.pi * FX) ** 2 * a2 * S * dA   # x-gradient, (nm/m)^2
    wy = (2 * np.pi * FY) ** 2 * a2 * S * dA
    return wx, wy


p0 = {}
for d in sorted({helper_d, 2.0}):
    wx, wy = spline_tilt(d)
    tot = wx.sum()
    share = {f">{p:g} m": float(wx[FR < 1.0 / p].sum() / tot) for p in PERIODS}
    corr = {}
    for s in OFFSETS:
        c = np.cos(2 * np.pi * FY * s)          # offset along y, wind along x
        along = float((wx * c).sum() / wx.sum())
        across = float((wy * c).sum() / wy.sum())
        corr[f"{s:g} m"] = {"along_wind_tilt": along, "cross_wind_tilt": across,
                            "mean": 0.5 * (along + across)}
    p0[f"{d:g} m"] = {"share_of_variance_from_periods": share,
                      "correlation_vs_crosswind_offset": corr}

# ---------- geometry ----------
miss = {f"{a} deg": 65.0 * float(np.tan(np.radians(a))) for a in (2, 3, 5, 10)}
h_min = {f"{w:g} m": {f"{a} arcmin": w / float(np.radians(a / 60.0)) for a in (5, 10, 15, 30)}
         for w in (0.25, 0.5, 1.0, 2.0)}
preview_ceiling = {f"V={v} m/s": {f"theta={a} arcmin": v * 0.5 / float(np.radians(a / 60.0))
                                  for a in (2, 5, 7.5)} for v in (10, 20, 30)}

# ---------- rough photon budget, 0.5 m aperture ----------
photons_v0 = 1.0e8 * 300.0          # photons s^-1 m^-2: ~1e8 per nm at V = 0, 300 nm band
throughput = 0.3                    # optics x QE
area = np.pi / 4 * 0.5 ** 2 * (1 - 0.15 ** 2)
fwhm = 0.8                          # arcsec, seeing-limited spot
budget = {}
for mag in (11, 12, 13, 14):
    n = photons_v0 * throughput * area * 10 ** (-0.4 * mag) / 100.0   # per 10 ms frame
    budget[f"V={mag}"] = {"photoelectrons_per_10ms": n,
                          "centroid_noise_arcsec": fwhm / (2.355 * np.sqrt(n))}

# ---------- SLODAR photon criterion (Wilson 2002, MNRAS 337, 103, Sect. 3) ----------
# About 200 detected photons per subaperture per exposure (8 e- read-noise CCD), and an
# exposure no longer than half the crossing time of the fastest layer over a subaperture.
slodar = {}
for d_sub in (0.25, 0.5):
    for v_fast in (20.0, 40.0):
        t_exp = 0.5 * d_sub / v_fast
        n_v0 = photons_v0 * throughput * np.pi / 4 * d_sub ** 2 * t_exp
        slodar[f"d_sub={d_sub:g} m, v_fast={v_fast:g} m/s"] = {
            "exposure_ms": 1e3 * t_exp,
            "V_for_200_photoelectrons": float(-2.5 * np.log10(200.0 / n_v0))}

result = {
    "inputs": {"lambda_m": LAMBDA, "r0_m": R0, "L0_m": [label(x) for x in L0_LIST],
               "p0_helper_aperture_m": helper_d, "p0_spline_components": splines,
               "tilt": "one-axis G-tilt of a filled circular aperture"},
    "kolmogorov_gtilt_coefficient_check": c_kolmo,
    "von_karman": vk,
    "p0_spline_prior": p0,
    "lateral_miss_at_65m_m": miss,
    "h_min_m_by_aperture_or_subaperture": h_min,
    "main_offaxis_preview_ceiling_m_at_500ms": preview_ceiling,
    "photon_budget_0p5m": {"assumptions": {"photons_s_m2_at_V0": photons_v0, "throughput": throughput,
                                           "central_obstruction": 0.15, "spot_fwhm_arcsec": fwhm,
                                           "noise": "photon only; no read noise or sky"},
                           "by_magnitude": budget},
    "slodar_photon_criterion": {"source": "Wilson 2002, MNRAS 337, 103, Sect. 3",
                                "criterion": "200 photoelectrons per subaperture per exposure; exposure = half the subaperture crossing time",
                                "assumptions": "same photon zero point and throughput as photon_budget_0p5m",
                                "by_case": slodar},
}
out.write_text(json.dumps(result, indent=2))

print(f"Kolmogorov G-tilt coefficient check: {c_kolmo:.3f} (literature ~0.17)")
for l0 in ("25", "inf"):
    for d in ("0.5 m", "2 m"):
        r = vk[l0][d]
        sh = r["share_of_variance_from_periods"]
        print(f"vK L0={l0:>3} D={d:>5}: rms {r['tilt_rms_arcsec_one_axis']:.3f}\"  "
              + "  ".join(f"{k} {v:.2f}" for k, v in sh.items())
              + f"  median {r['median_period_m']:.2f} m")
for d, r in p0.items():
    sh = r["share_of_variance_from_periods"]
    print(f"P0 spline D={d:>5}: " + "  ".join(f"{k} {v:.2f}" for k, v in sh.items()))
for name, rows in (("vK L0=25", vk["25"]), ("P0 spline", p0)):
    for d in ("0.5 m", "2 m"):
        c = rows[d]["correlation_vs_crosswind_offset"]
        print(f"{name:>9} D={d:>5} mean corr: " + "  ".join(f"{k} {v['mean']:.2f}" for k, v in c.items()))
print("SLODAR criterion:", {k: (round(v["exposure_ms"], 2), round(v["V_for_200_photoelectrons"], 2)) for k, v in slodar.items()})
print("photon budget:", {k: (round(v["photoelectrons_per_10ms"]), round(v["centroid_noise_arcsec"], 3))
                         for k, v in budget.items()})
