"""Exact (population) risk studies with the independent P0 model. No Monte Carlo.

Studies (all at fixed photons, noise law, exposures and estimator class):
  layouts   : main-only vs helper layouts, incl. the narrow sector mirrored downwind
              (equivalent to reversing the wind with stations fixed) and the in-pupil control.
  main_res  : same layouts with a finer main SH (8 -> 16 -> 32 lenslets across).
  prior     : same layouts under altered spline priors.
  amplitude : P0 inflow blind/visible contrast vs injected tilt RMS (crossover search),
              plus nested decomposition of the main->visible gain.
Usage: python -B population_study.py <project_root> <study> <out.json>
"""
import json, math, sys, time
from pathlib import Path

import numpy as np
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from independent_p0 import Spline, Marks, sensor, history_rows, RegionSpec, region_moments

root, study, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
prof = json.loads((root / "experiments/fixed_sector_pilot.json").read_text())
V, e, ages = prof["wind_north_mps"], prof["exposure_s"], prof["exposure_end_ages_s"]
R = prof["main_aperture_m"] / 2
LEADS = [10, 50, 100, 250, 500]


def ring(radius, n, centre_deg, width_deg=None):
    if width_deg is None:   # uniform full ring with offset centre_deg
        ang = np.deg2rad(centre_deg + 360.0 * np.arange(n) / n)
    else:
        ang = np.deg2rad(centre_deg + (np.arange(n) / (n - 1) - 0.5) * width_deg)
    return radius * np.column_stack((np.cos(ang), np.sin(ang)))


LAYOUTS = {
    "ground_null_65m": ring(65, 8, 0),
    "in_pupil_18p5_up": ring(18.5, 8, 270, 36),
    "in_pupil_18p5_down": ring(18.5, 8, 90, 36),
    "uniform_20p2": ring(20.2, 8, 0),
    "narrow_20p2_up": ring(20.2, 8, 270, 36),
    "narrow_20p2_down": ring(20.2, 8, 90, 36),
    "narrow_20p2_cross": ring(20.2, 8, 0, 36),
    "wide_20p2_up": ring(20.2, 8, 270, 110),
    "radius_23p6_up": ring(23.6, 8, 270, 36),
}


class Model:
    def __init__(self, components, main_lenslets=8, main_samples=None):
        self.spl = Spline(components, prof["basis_extent_m"])
        main_samples = main_samples or (8 * main_lenslets + 1)
        q, dh, spot, fill = (prof["helper_detected_electrons_per_exposure"], prof["helper_aperture_m"],
                             prof["centroid_spot_rms_arcsec"], prof["min_lenslet_fill_fraction"])
        self.main, _ = sensor(prof["main_aperture_m"], main_samples, main_lenslets, fill, q, dh, spot)
        self.help, _ = sensor(dh, prof["helper_pupil_samples"], 1, fill, q, dh, spot)
        self.Hm = history_rows(self.spl.matrix, self.main, [0, 0], ages, e, V)
        self.sm = np.tile(np.repeat(self.main.sigma, 2), len(ages))
        self.sh = np.tile(np.repeat(self.help.sigma, 2), len(ages))
        edges = np.linspace(-R, R, main_lenslets + 1)
        retained = {}
        for lid in self.main.lenslet_ids:
            r_, c_ = lid.split("-r")[1].split("-c")
            retained.setdefault(int(c_), []).append(int(r_))
        self.spec = RegionSpec(R, V, ages, e, edges, retained)
        self.moments = {}

    def mom(self, lead):
        if lead not in self.moments:
            self.moments[lead] = region_moments(self.spl, None, self.spec, lead / 1000, hx=0.01)
        return self.moments[lead]

    def risk(self, centres, lead):
        rows = [self.Hm] + [history_rows(self.spl.matrix, self.help, c, ages, e, V) for c in centres]
        sig = np.concatenate([self.sm] + [self.sh] * len(centres))
        A = sparse.vstack(rows, format="csr")
        C = (A @ A.T).toarray() + np.diag(sig ** 2)
        mo = self.mom(lead)
        cols = mo["whole"].cols
        Al = A[:, cols].toarray()
        S = Al.T @ np.linalg.solve(C, Al)
        wm = mo["whole"].mean
        res = {}
        for name in ("whole", "physical"):
            Q = mo[name].scored(wm)
            res[name] = float(np.trace(Q) - np.sum(Q * S))
        return res


def layout_table(model, names, leads=LEADS):
    table = {}
    for lead in leads:
        base = model.risk([], lead)
        row = {"main_only_mse_nm2": base}
        for nm in names:
            r = model.risk(LAYOUTS[nm], lead)
            row[nm] = {reg: {"mse_nm2": r[reg], "gain_vs_main_pct": 100 * (1 - r[reg] / base[reg])} for reg in r}
        table[str(lead)] = row
        print(lead, " ".join(f"{nm}: W{row[nm]['whole']['gain_vs_main_pct']:.2f}/P{row[nm]['physical']['gain_vs_main_pct']:.2f}" for nm in names), flush=True)
    return table


result = {"study": study}
t0 = time.time()
if study == "layouts":
    m = Model(prof["spline_components"])
    result["table"] = layout_table(m, list(LAYOUTS))
elif study == "main_res":
    names = ["in_pupil_18p5_up", "narrow_20p2_up", "narrow_20p2_down"]
    for nl in (8, 16, 32):
        m = Model(prof["spline_components"], main_lenslets=nl)
        print("main lenslets", nl, "rows", m.Hm.shape[0], flush=True)
        result[f"main_{nl}x{nl}"] = layout_table(m, names, leads=[10, 100, 500])
elif study == "prior":
    names = ["in_pupil_18p5_up", "narrow_20p2_up", "narrow_20p2_down"]
    variants = {
        "published_2m120_5m250": prof["spline_components"],
        "only_2m_120nm": [{"pitch_m": 2, "coefficient_rms_nm": 120}],
        "2m120_10m250": [{"pitch_m": 2, "coefficient_rms_nm": 120}, {"pitch_m": 10, "coefficient_rms_nm": 250}],
    }
    for label, comps in variants.items():
        print("prior", label, flush=True)
        result[label] = layout_table(Model(comps), names, leads=[10, 100, 500])
elif study == "amplitude":
    # Population blind/visible/main risks for the P0 inflow design as a function of tilt RMS g.
    spl = Spline(prof["spline_components"], prof["basis_extent_m"])
    centres = LAYOUTS["narrow_20p2_up"]
    unit = Marks(centres, 1.0, 0.27, 0.45)
    m = Model(prof["spline_components"])
    Hh = [history_rows(m.spl.matrix, m.help, c, ages, e, V) for c in centres]
    Jh = [history_rows(unit.matrix, m.help, c, ages, e, V) for c in centres]
    H = sparse.vstack([m.Hm] + Hh, format="csr")
    J = sparse.vstack([sparse.csr_matrix((m.Hm.shape[0], unit.size))] + Jh, format="csr").toarray()
    sig = np.concatenate([m.sm] + [m.sh] * 8)
    nm_rows = m.Hm.shape[0]
    # background gradient RMS seen by a fresh helper row, for scale
    fresh = np.asarray([np.sqrt((Hh[k][0:2].multiply(Hh[k][0:2])).sum(axis=1)).ravel() for k in range(8)])
    result["fresh_helper_background_slope_rms_nm_per_m"] = fresh.tolist()
    result["helper_noise_rms_nm_per_m"] = float(m.sh[0])
    out_rows = {}
    for lead in (10, 100, 500):
        mo = region_moments(m.spl, unit, m.spec, lead / 1000, hx=0.01, hm=0.003)
        cols = mo["whole"].cols
        is_mark = cols >= m.spl.size
        Hl = H[:, cols[~is_mark]].toarray()
        wm = mo["whole"].mean
        rows = []
        for g in (0, 25, 50, 100, 200, 400, 800, 1600, 3200, 6400):
            scale = np.where(is_mark, g, 1.0)
            Al_on = np.zeros((H.shape[0], len(cols)))
            Al_on[:, ~is_mark] = Hl
            Al_on[:, is_mark] = g * J
            Al_off = Al_on.copy(); Al_off[:, is_mark] = 0.0
            Cb = (H @ H.T).toarray() + np.diag(sig ** 2)
            C_on = Cb + g * g * (J @ J.T)
            rec = {"g_nm_per_m": g}
            for name in ("whole", "physical"):
                if mo[name].area <= 0:
                    continue
                Q = mo[name].scored(wm) * np.outer(scale, scale)
                Qm = Q.copy(); Qm[~is_mark, :] = 0; Qm[:, ~is_mark] = 0   # injected-only target
                Qb = Q.copy(); Qb[is_mark, :] = 0; Qb[:, is_mark] = 0     # background-only target
                def pr(Cmat, Al, rowsel=slice(None)):
                    A = Al[rowsel]; Cc = Cmat[rowsel][:, rowsel]
                    S = A.T @ np.linalg.solve(Cc, A)
                    return {k: float(np.trace(QQ) - np.sum(QQ * S)) for k, QQ in (("total", Q), ("injected", Qm), ("background", Qb))}
                main = pr(Cb, Al_off, slice(0, nm_rows))
                blind = pr(Cb, Al_off)
                vis = pr(C_on, Al_on)
                rec[name] = {"main": main, "blind": blind, "visible": vis,
                             "blind_minus_visible_total": blind["total"] - vis["total"],
                             "main_minus_visible_total": main["total"] - vis["total"],
                             "main_minus_visible_injected_part": main["injected"] - vis["injected"],
                             "main_minus_visible_background_part": main["background"] - vis["background"],
                             "injected_prior_risk": float(np.trace(Qm))}
            rows.append(rec)
            p = rec.get("physical")
            if p:
                print(f"lead {lead} g {g:5d}: blind-visible {p['blind_minus_visible_total']:9.2f}  main-visible {p['main_minus_visible_total']:8.2f} "
                      f"(injected part {p['main_minus_visible_injected_part']:8.2f}, bg part {p['main_minus_visible_background_part']:8.2f}) inj prior {p['injected_prior_risk']:9.2f}", flush=True)
        out_rows[str(lead)] = rows
    result["sweep"] = out_rows
result["seconds"] = time.time() - t0
out.write_text(json.dumps(result, indent=1))
