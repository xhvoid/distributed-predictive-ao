"""Independent switch check. Run in the donor Python with -B, from any directory.

Use only the new adjudication layout_check helpers for the registered spline
and sampled masks. Independently construct mark fields, canonical observation
rows, crescent/whole quadratures, posterior contrasts and paired inference.
The original P0 files and v5 *outputs* are read solely for reference values,
published configuration, seeds and archived observations; no v5 code is used.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import platform

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import cho_solve, cholesky, solve_triangular
from scipy.optimize import brentq
from scipy.special import roots_legendre
from scipy.stats import t as student

import layout_check as geometry

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXP = ROOT / "experiments"
PROFILE = geometry.PROFILE
PROTOCOL = json.loads((EXP / "p0_inflow_protocol.json").read_text())
R = PROFILE["main_aperture_m"] / 2
V = PROFILE["wind_north_mps"]
INJ = PROTOCOL["injection"]
CORE, SUPPORT = INJ["core_radius_m"], INJ["support_radius_m"]
CENTERS = geometry.NARROW
LEADS = PROTOCOL["leads_ms"]


def phi(xy, axis=None):
    """Unit-strength marks. Relative positions are in metres."""
    values = np.zeros((len(xy), len(CENTERS), 2))
    for k, center in enumerate(CENTERS):
        displacement = xy - center
        radius = np.linalg.norm(displacement, axis=1)
        use = radius < SUPPORT
        d = displacement[use]
        t = np.clip((radius[use] - CORE) / (SUPPORT - CORE), 0, 1)
        taper = (1 - t)**2 * (1 + 2*t)
        if axis is None:
            values[use, k] = d * taper[:, None]
        else:
            radial = np.divide(d[:, axis], radius[use], out=np.zeros(len(d)), where=radius[use] > 0)
            dtaper = -6*t*(1-t) * radial / (SUPPORT - CORE)
            values[use, k] = d * dtaper[:, None]
            values[use, k, axis] += taper
    return values.reshape(len(xy), -1)


def observation(nodes):
    z, w = roots_legendre(nodes)
    times = PROFILE["exposure_s"] * (1 + z) / 2
    background, marks, noises = [], [], []
    for number, center in enumerate(np.vstack(([0, 0], CENTERS))):
        main = number == 0
        radius, n = (R, 8) if main else (geometry.RH, 1)
        xy, pool, sigmas, _ = geometry.optic(radius, n)
        # Detector records x-cell outer, y-cell inner, east/north interleaved.
        bins = np.clip(np.floor((pool @ xy + radius) * n / (2*radius)).astype(int), 0, n-1)
        perm = np.argsort(n*bins[:, 0] + bins[:, 1])
        pool, sigmas = pool[perm], sigmas[perm]
        interleave = np.arange(2*len(sigmas)).reshape(2, -1).T.ravel()
        for age in PROFILE["exposure_end_ages_s"]:
            axes, mixed = [], []
            for axis in (0, 1):
                accumulated, injected = None, np.zeros((len(sigmas), 16))
                for time, weight in zip(times, w / 2):
                    coords = xy + center + [0, V * (age + time)]
                    term = weight * (pool @ geometry.sample(coords, geometry.BASE, axis))
                    accumulated = term if accumulated is None else accumulated + term
                    if not main:
                        injected += weight * (pool @ phi(coords, axis))
                axes.append(accumulated)
                mixed.append(injected)
            background.append(sparse.vstack(axes, format="csr")[interleave])
            marks.append(np.vstack(mixed)[interleave])
            noises.append(np.repeat(sigmas, 2))
        if main:
            nmain = sum(map(len, noises))
            # Outer support is disjoint from the main pupil and its northward-shifted past.
            assert np.all(CENTERS[:, 1] < 0) and np.min(np.linalg.norm(CENTERS, axis=1)) - SUPPORT > R
    return sparse.vstack(background, format="csr"), np.vstack(marks), np.concatenate(noises), nmain


def add_intersections(xs, center, radius, y_disk):
    """The abscissae where this compact circle meets a pupil boundary."""
    displacement = center - [0, y_disk]
    length = np.linalg.norm(displacement)
    if abs(R - radius) < length < R + radius:
        along = (length**2 + R**2 - radius**2)/(2*length)
        across = np.sqrt(max(0, R**2 - along**2))
        xs.extend((along*displacement[0] + sign*across*displacement[1])/length for sign in [-1, 1])


def quadrature(lead, order, region):
    shift = V * lead / 1000
    # Coordinates here are at issue time. The future pupil is centred on -shift.
    xs = [-R, R, *[a for pitch, _ in geometry.BASE for a in np.arange(-R//pitch, R//pitch+1)*pitch]]
    xs.extend([s*np.sqrt(R**2 - (shift/2)**2) for s in [-1, 1]])
    for center in CENTERS:
        for radius in (CORE, SUPPORT):
            xs.extend(center[0] + np.array([-radius, radius]))
            for cy in (-shift, 0):
                add_intersections(xs, center, radius, cy)
    knots = np.unique([a for pitch, _ in geometry.BASE for a in np.arange(-30//pitch, 30//pitch+1)*pitch])
    if region == "valid":
        grid = np.linspace(-R, R, 9)
        pixels, pool, _, _ = geometry.optic(R, 8)
        ids = np.floor((pool @ pixels + R) * 8 / (2*R)).astype(int)
        by_x = {ix:ids[ids[:,0] == ix, 1] for ix in range(8)}
        ages = np.array(PROFILE["exposure_end_ages_s"])
        starts = V * ages
        ends = starts + V*PROFILE["exposure_s"]
        xs.extend(grid)
        # A history edge is constant or ±sqrt(R²-x²) + offset. Split where
        # clipping, interval union, or a spline knot changes their ordering.
        offsets = np.r_[-shift, starts, ends]
        heights = np.unique(np.r_[knots, (grid[:,None]+np.r_[starts,ends]).ravel()])
        half_chords = np.r_[(heights[:,None]-offsets).ravel(),
                            ((offsets[:,None]-offsets)/2).ravel()]
        for y in np.unique(np.abs(half_chords)):
            if 0 < y < R:
                xs.extend(s*np.sqrt(R**2-y*y) for s in [-1,1])
    for y_disk in (-shift, 0):
        for knot in knots:
            if abs(knot-y_disk) < R:
                xs.extend(s*np.sqrt(R**2 - (knot-y_disk)**2) for s in [-1, 1])
    theta = np.unique(np.arcsin(np.clip(np.array(xs) / R, -1, 1)))
    z, w = roots_legendre(order)
    pts, weights = [], []
    for low, high in zip(theta[:-1], theta[1:]):
        ts = (low+high)/2 + z*(high-low)/2
        for x, half, wx in zip(R*np.sin(ts), R*np.cos(ts), w*(high-low)/2 * R*np.cos(ts)):
            a = -half - shift
            b = min(half-shift, -half) if region == "entry" else half-shift
            cuts = [a, b, *knots[(a < knots) & (knots < b)]]
            masked = []
            if region == "valid":
                ix = np.clip(np.searchsorted(grid, x, side="right")-1, 0, 7)
                for iy in by_x[ix]:
                    y0, y1 = max(-half, grid[iy]), min(half, grid[iy+1])
                    if y0 < y1:
                        masked.extend(zip(y0+starts, y1+ends))
                cuts.extend(y for interval in masked for y in interval if a < y < b)
            for cx, cy in CENTERS:
                for radius in (CORE, SUPPORT):
                    if abs(x-cx) < radius:
                        dy = np.sqrt(radius**2-(x-cx)**2)
                        cuts.extend(yy for yy in (cy-dy, cy+dy) if a < yy < b)
            cuts = np.unique(cuts)
            widths = np.diff(cuts)/2
            mids = (cuts[1:]+cuts[:-1])/2
            keep = np.ones(len(mids), dtype=bool)
            for y0, y1 in masked:
                keep &= (mids < y0) | (mids > y1)
            widths, mids = widths[keep], mids[keep]
            ys = (mids[:, None] + widths[:, None]*z).ravel()
            pts.append(np.column_stack((np.full(ys.size, x), ys)))
            weights.append((wx*widths[:, None]*w).ravel())
    return np.vstack(pts), np.concatenate(weights)


def moments(lead, order):
    raw = {}
    for region in ("whole", "entry", "valid"):
        points, weights = quadrature(lead, order, region)
        area = float(weights.sum())
        weights /= area
        total, gram = None, None
        for start in range(0, len(points), 4096):
            p = points[start:start+4096]
            w = weights[start:start+4096]
            a = sparse.hstack((geometry.sample(p, geometry.BASE), sparse.csr_matrix(phi(p))), format="csr")
            term = a.T @ a.multiply(w[:, None]).tocsr()
            gram = term if gram is None else gram + term
            mu = a.T @ w
            total = mu if total is None else total + mu
        if region == "whole":
            # Always retain the mark columns, including at pre-contact.
            nbg = a.shape[1] - 16
            cols = np.r_[np.flatnonzero(gram.diagonal()[:nbg] > 0), np.arange(nbg, nbg+16)]
            piston = total[cols]
        mu = total[cols]
        q = gram.tocsr()[cols][:, cols].toarray() - np.outer(mu, piston) - np.outer(piston, mu) + np.outer(piston, piston)
        raw[region] = (q, area)
    return cols, raw


def solve_switch(obs, moment):
    h, j, sigma, nmain = obs
    c = (h @ h.T).toarray() + np.diag(sigma**2)
    chol = cholesky(c, lower=True)
    white_j = solve_triangular(chol, j, lower=True)
    _, singular, vt = np.linalg.svd(white_j, full_matrices=False)
    right = vt.T
    assert singular[-1] > 1e-10
    cols, regions = moment
    k = h[:, cols[:-16]].T @ cho_solve((chol, True), j)
    out = {}
    for name, (q, area) in regions.items():
        weight = np.vstack((-k, np.eye(16))) @ right
        impacted = np.einsum("ij,ij->j", weight, q @ weight)
        mark_energy = np.trace(q[-16:, -16:])

        def delta(g):
            return float(g**2 * (mark_energy - np.sum(impacted / (1 + (g*singular)**2))))

        grid = [0, 25, 50, 100, 200, 400, 800, 1600, 3200, 6400]
        signs = {g: delta(g) for g in grid}
        roots = [brentq(delta, lo, hi) for lo, hi in zip(grid, grid[1:]) if signs[lo]*signs[hi] < 0]
        metrics = {"area_m2": area, "d_nm2": signs, "positive_crossings_nm_per_m":roots,
                   "mark_prior_nm2_at_100":float(100**2*mark_energy)}
        if mark_energy == 0:
            metrics["limit_d_nm2"] = float(-np.sum(impacted/singular**2))
            # This is positive iff the active mark subspace matters for this target.
            metrics["strictness_squared_norm"] = float(impacted.sum())

        # Direct observation-space solve, checked against the posterior rank-16 formula.
        g = 100
        obs_on = np.hstack((h[:, cols[:-16]].toarray(), g*j))
        obs_off = obs_on.copy()
        obs_off[:, -16:] = 0
        scale = np.r_[np.ones(len(cols)-16), np.full(16, g)]
        q_full = q * scale[:, None] * scale
        posterior = {}
        for arm, a, cc in [("blind", obs_off, c), ("visible", obs_on, c + g*g*j@j.T),
                             ("main", obs_off[:nmain], c[:nmain, :nmain])]:
            whitened = solve_triangular(cholesky(cc, lower=True), a, lower=True)
            posterior[arm] = np.eye(len(cols)) - whitened.T @ whitened
        metrics["risk_nm2_at_100"] = {arm:float(np.sum(q_full * p)) for arm, p in posterior.items()}
        check = metrics["risk_nm2_at_100"]["blind"] - metrics["risk_nm2_at_100"]["visible"]
        assert abs(check - delta(g)) < 2e-8
        mv = (posterior["main"]-posterior["visible"]) * q_full
        metrics["main_to_visible_nm2_at_100"] = {
            "background":float(mv[:-16, :-16].sum()), "injected":float(mv[-16:, -16:].sum()),
            "cross":float(2*mv[:-16, -16:].sum()), "total":float(mv.sum())}
        out[name] = metrics
    return out


def regenerate(obs, moment, z, lead):
    """Independent 1,024-episode replay. Draw the background in blocks."""
    h, j, sigma, nmain = obs
    cols, regions = moment
    n = PROTOCOL["independent_test_episodes"]
    seed = PROTOCOL["seeds"]
    keep = np.union1d(h.indices, cols[:-16])
    h = h[:, keep]
    local = np.r_[np.searchsorted(keep, cols[:-16]), np.arange(len(keep), len(keep)+16)]
    truth = np.empty((len(keep)+16, n))
    rng = np.random.default_rng(seed["background"])
    nbg = cols[-1] + 1 - 16
    for k in range(0, nbg, 128):
        draws = rng.normal(size=(min(nbg-k, 128), n))
        choose = (k <= keep) & (keep < k+len(draws))
        truth[np.flatnonzero(choose)] = draws[keep[choose]-k]
    truth[-16:] = np.random.default_rng(seed["injection"]).normal(size=(16, n))
    noise = [np.random.default_rng(seed["main_noise"]).normal(size=(nmain, n))]
    nh = (j.shape[0]-nmain)//len(CENTERS)
    for serial in range(len(CENTERS)):
        noise.append(np.random.default_rng([seed["helper_noise"], serial]).normal(size=(nh, n)))
    off = h @ truth[:-16] + sigma[:, None] * np.vstack(noise)
    on = off + 100*j @ truth[-16:]
    scale = np.r_[np.ones(len(cols)-16), np.full(16, 100)]
    c = (h @ h.T).toarray() + np.diag(sigma**2)
    scores, out = {}, {}
    for arm, reads, cc, hh, jj in [
            ("blind", off, c, h, np.zeros_like(j)), ("visible", on, c+10000*j@j.T, h, 100*j),
            ("main",off[:nmain],c[:nmain,:nmain],h[:nmain],j[:nmain])]:
        dual = cho_solve((cholesky(cc, lower=True), True), reads)
        error = (truth - np.vstack((hh.T @ dual, jj.T @ dual)))[local]
        resid = scale[:, None]*error
        for region, (q, _) in regions.items():
            observed = z[f"{arm}_{lead}_{'physical' if region == 'entry' else region}"]
            risk = np.einsum("ij,ij->j", resid, q @ resid)
            scores[arm, region] = risk
            out[f"{arm}_{region}"] = {"max_episode_relative_error":float(np.max(abs(risk-observed)/observed)),
                                      "mean_nm2":float(np.mean(risk))}
    out["d_entry_nm2"] = float(np.mean(scores["blind","entry"]-scores["visible","entry"]))
    return out


def compare_limits(obs, moment):
    """Directly retain null(J.T) statistics versus dropping whole touched rows."""
    h, j, sigma, _ = obs
    c = (h @ h.T).toarray() + np.diag(sigma**2)
    cols, regions = moment
    q = regions["entry"][0][:-16, :-16]
    a = h[:, cols[:-16]].toarray()

    def expected(ac, cc):
        u = solve_triangular(cholesky(cc, lower=True), ac, lower=True)
        return float(np.trace(q) - np.sum(u*(u@q)))

    u, singular, _ = np.linalg.svd(j, full_matrices=True)
    rank = int(np.sum(singular > singular.max()*1e-12))
    n = u[:, rank:]
    base = expected(a, c)
    untouched = (np.linalg.norm(j, axis=1) < 1e-12)
    return {"rank":rank, "blind_risk_nm2":base,
            "limit_d_null_statistics_nm2":base-expected(n.T@a, n.T@c@n),
            "delete_all_touched_d_nm2":base-expected(a[untouched], c[np.ix_(untouched,untouched)])}


def statistics(z):
    cells = [(lead, reg) for lead in PROTOCOL["leads_ms"] for reg in PROTOCOL["regions"]]
    risks = {arm:np.column_stack([z[f"{arm}_{l}_{r}"] for l,r in cells]) for arm in ("main","blind","visible")}
    d = risks["blind"] - risks["visible"]
    total = risks["main"] - risks["visible"]
    n, ncell = d.shape
    a, b = (x[:, cells.index((500,"physical"))] for x in (d,total))
    ref = np.mean(d, axis=0)
    se = d.std(axis=0, ddof=1)/np.sqrt(n)
    seed, draws = 486912, 12000
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(draws//48):
        values = d[rng.integers(n, size=(48,n))]
        t = np.sqrt(n)*(np.mean(values, axis=1)-ref)/np.std(values, axis=1, ddof=1)
        boot.extend(np.max(abs(t), axis=1))
    crit = np.quantile(boot, .95, method="higher")
    bonf = student.ppf(1-.025/ncell, n-1)
    t2 = student.ppf(.975,n-1)**2
    aa, ab, bb = np.cov(a,b)[0,0]/n, np.cov(a,b)[0,1]/n, np.cov(a,b)[1,1]/n
    fieller = np.sort(np.roots([b.mean()**2 - t2*bb, -2*(a.mean()*b.mean()-t2*ab), a.mean()**2 - t2*aa]))
    family = {}
    for k,(l,r) in enumerate(cells):
        family[f"{l}_{r}"] = {"d_nm2":float(ref[k]), "max_t_nm2":(ref[k]+np.array([-1,1])*crit*se[k]).tolist(),
                              "bonf_nm2":(ref[k]+np.array([-1,1])*bonf*se[k]).tolist(),
                              "p_visible_worse":float(np.mean(d[:,k]<0))}
    return {"n":n, "draws":draws, "seed":seed, "studentized_max_t":float(crit), "bonf_t":float(bonf),
            "family":family,"500_physical":{"rmse_nm":{k:float(np.sqrt(v[:,cells.index((500,"physical"))].mean())) for k,v in risks.items()},
               "denominator_nm2":float(b.mean()),"ratio_pct":float(100*a.mean()/b.mean()),"fieller_pointwise_pct":(100*fieller).tolist()}}


def archive_evidence(z):
    out = {}
    for nodes, filename in [(2,"rescore_p0_inflow_nodes2"),(4,"rescore_p0_inflow")]:
        base = ROOT/"reviews/evidence/v5"/filename
        with np.load(base.with_suffix(".npz")) as arrays:
            errs = {name:float(np.max(np.abs(arrays[name]-z[name])/z[name])) for name in arrays}
        scores = json.loads(base.with_suffix(".json").read_text())
        errors = {f"{lead}_{reg}_{arm}":abs(d["population_mine_nm2"]-d["population_published_nm2"])
                 for lead, groups in scores["leads"].items() for reg, arms in groups.items() if reg!="area_fraction"
                 for arm,d in arms.items() if arm in ("main","blind","visible")}
        out[nodes] = {"cells": len(errs)//3, "risk_vectors":len(errs), "episode_max_rel":max(errs.values()),
                      "episode_worst":max(errs,key=errs.get), "population_max_abs_nm2":max(errors.values()),
                      "population_worst":max(errors,key=errors.get)}
    return out


def main():
    with np.load(EXP/"p0_inflow_episode_risks.npz") as z:
        out = {"versions":{"python":platform.python_version(), "numpy":np.__version__, "scipy":scipy.__version__},
               "input_npz_sha256":hashlib.sha256((EXP/"p0_inflow_episode_risks.npz").read_bytes()).hexdigest(),
               "inference":statistics(z),"stored_v5_coverage":archive_evidence(z),"runs":{}}
        contact = (-CENTERS[:,1] - np.sqrt((R+SUPPORT)**2-CENTERS[:,0]**2))/V
        out["first_contacts_ms"] = (1000*contact).tolist()
        observations = {nodes:observation(nodes) for nodes in [2,4]}
        for lead in LEADS:
            moment = moments(lead, 7)
            for nodes, obs in observations.items():
                run = out["runs"].setdefault(nodes, {})
                run[lead] = solve_switch(obs, moment)
                run[f"{lead}_replay"] = regenerate(obs,moment,z,lead)
                if lead == 10:
                    h,j,sigma,nm = obs
                    run["J_rank"] = int(np.linalg.matrix_rank(j))
                    run["touched_rows"] = int(np.count_nonzero(np.linalg.norm(j,axis=1) > 1e-12))
                    run["sigma_helper"] = float(sigma[nm])
                    run["nullspace_check"] = compare_limits(obs, moment)
        population = json.loads((EXP/"p0_inflow_results.json").read_text())["population"]
        for run in out["runs"].values():
            worst_episode = max((rec["max_episode_relative_error"], lead, label)
                                for lead in LEADS for label,rec in run[f"{lead}_replay"].items()
                                if isinstance(rec, dict))
            worst_risk = max((abs(risk - population[str(lead)]["physical" if region == "entry" else region]
                                  ["mse_nm2"][arm]), lead, region, arm)
                             for lead in LEADS for region,cell in run[lead].items()
                             for arm,risk in cell["risk_nm2_at_100"].items())
            run["all_cells_replay"] = {"episodes":PROTOCOL["independent_test_episodes"], "cells":15, "arms":3,
                "worst_relative_episode_difference_value_lead_arm_region":list(worst_episode),
                "worst_absolute_population_risk_difference_nm2_lead_region_arm":list(worst_risk)}
        lower = moments(500, 5)
        check = solve_switch(observations[2], lower)["entry"]["d_nm2"]
        primary = out["runs"][2][500]["entry"]["d_nm2"]
        out["registered_500_entry_spatial_order5_minus7_nm2"] = {g:check[g]-primary[g] for g in [100,400,800]}
    (HERE/"switch_check.json").write_text(json.dumps(out, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
