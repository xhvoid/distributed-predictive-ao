"""Independent re-implementation of the P0 forward model, estimator and region scores.

v5 review evidence. Imports no project module (experiments/ or src/dpao). It shares
with the project only (i) the published JSON profile/protocol numbers, (ii) the RNG
seeds and draw order, so that the *same* 1,024 episodes can be re-scored, and
(iii) the donor's Shack-Hartmann pixel/lenslet masks (the sensor definition).

Independent choices:
  * cubic B-spline from scipy.interpolate.BSpline.basis_element (not a hand formula);
  * 4-node Gauss-Legendre shutter average (project: 2 nodes);
  * own compact-tilt (mark) field and gradient;
  * region integrals: midpoint rule in x on fine columns, exact piecewise-polynomial
    Gauss-Legendre in y between spline knots, pointwise-membership patch grids for the
    marks (project: boundary-resolved Gauss-Legendre in angle);
  * regions built from the history definition by interval algebra, not the crescent formula;
  * population risk from an eigen-decomposition solve of the data covariance.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import sparse
from scipy.interpolate import BSpline
from scipy.special import roots_legendre

from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry

_B = BSpline.basis_element([-2.0, -1.0, 0.0, 1.0, 2.0], extrapolate=False)
_DB = _B.derivative()


def beta(t, deriv=False):
    v = (_DB if deriv else _B)(np.asarray(t, dtype=float))
    return np.nan_to_num(v, nan=0.0)


@dataclass
class Comp:
    pitch: float
    amp: float
    half: int
    offset: int

    @property
    def side(self):
        return 2 * self.half + 1

    def col(self, i, j):
        return self.offset + (np.asarray(i) + self.half) * self.side + (np.asarray(j) + self.half)


class Spline:
    def __init__(self, components, extent):
        self.comps, off = [], 0
        for c in components:
            half = math.ceil(extent / c["pitch_m"]) + 2
            comp = Comp(c["pitch_m"], c["coefficient_rms_nm"], half, off)
            self.comps.append(comp)
            off += comp.side ** 2
        self.size = off

    def matrix(self, xy, axis=None):
        """Sparse (N x size): OPD (axis None) or d/dx (0), d/dy (1), nm or nm/m."""
        xy = np.asarray(xy, float)
        rows, cols, vals = [], [], []
        n = len(xy)
        for c in self.comps:
            tx, ty = xy[:, 0] / c.pitch, xy[:, 1] / c.pitch
            i0, j0 = np.floor(tx).astype(int), np.floor(ty).astype(int)
            for di in range(-1, 3):
                i = i0 + di
                bx = beta(tx - i, axis == 0)
                for dj in range(-1, 3):
                    j = j0 + dj
                    by = beta(ty - j, axis == 1)
                    if np.any(np.abs(i) > c.half) or np.any(np.abs(j) > c.half):
                        raise ValueError("outside lattice")
                    scale = c.amp / c.pitch if axis is not None else c.amp
                    rows.append(np.arange(n)); cols.append(c.col(i, j)); vals.append(scale * bx * by)
        m = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, self.size))
        m.eliminate_zeros()
        return m


class Marks:
    """Compact east/north tilt patches: g * taper(r) * (dx a + dy b), centred at c_k (issue coords)."""

    def __init__(self, centres, g, core, support, active=None):
        self.c = np.asarray(centres, float)
        self.g, self.r0, self.r1 = float(g), float(core), float(support)
        self.active = list(range(len(self.c))) if active is None else list(active)
        self.size = 2 * len(self.c)

    def matrix(self, xy, axis=None):
        xy = np.asarray(xy, float)
        n = len(xy)
        rows, cols, vals = [], [], []
        w = self.r1 - self.r0
        for k in self.active:
            d = xy - self.c[k]
            r = np.hypot(d[:, 0], d[:, 1])
            ins = np.flatnonzero(r < self.r1)
            if not len(ins):
                continue
            d, r = d[ins], r[ins]
            s = np.clip((r - self.r0) / w, 0, 1)
            taper = 1 - 3 * s**2 + 2 * s**3
            if axis is None:
                va, vb = d[:, 0] * taper, d[:, 1] * taper
            else:
                dtap_dr = (-6 * s + 6 * s**2) / w
                with np.errstate(invalid="ignore", divide="ignore"):
                    dr = np.where(r > 0, d[:, axis] / r, 0.0)
                gt = dtap_dr * dr
                va = d[:, 0] * gt + (taper if axis == 0 else 0.0)
                vb = d[:, 1] * gt + (taper if axis == 1 else 0.0)
            rows += [ins, ins]; cols += [np.full(len(ins), 2 * k), np.full(len(ins), 2 * k + 1)]
            vals += [self.g * va, self.g * vb]
        if not rows:
            return sparse.csr_matrix((n, self.size))
        m = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, self.size))
        m.eliminate_zeros()
        return m


@dataclass
class Sensor:
    pixels: np.ndarray          # local pixel centres (Np x 2)
    pool: sparse.csr_matrix     # lenslet averaging (L x Np)
    sigma: np.ndarray           # per lenslet slope noise, nm/m
    lenslet_ids: tuple


def sensor(diameter, samples, lenslets, fill, q_helper, d_helper, spot_arcsec):
    g = build_shack_hartmann_geometry(telescope_diameter_m=diameter, pupil_shape=(samples, samples),
                                      n_lenslets_across=lenslets, min_fill_fraction=fill)
    pup = g.pupil_mask
    pix = np.column_stack((g.x_m[pup], g.y_m[pup]))
    masks = np.stack([m[pup] for m in g.subaperture_masks]).astype(float)
    counts = masks.sum(axis=1)
    pool = sparse.csr_matrix(masks / counts[:, None])
    # Expected source electrons: helper total Q scaled by collecting area, split by pixel share.
    electrons = q_helper * (diameter / d_helper) ** 2 * counts / len(pix)
    sigma = np.deg2rad(spot_arcsec / 3600.0) * 1e9 / np.sqrt(electrons)
    return Sensor(pix, pool, sigma, tuple(g.subaperture_ids)), g


def history_rows(field_matrix, sens, centre, ages, exposure, speed, nodes=4):
    """Rows ordered (age, lenslet, axis); exposure-averaged gradient of a frozen field."""
    f, w = roots_legendre(nodes)
    f, w = 0.5 * (f + 1), 0.5 * w
    blocks = []
    for a in ages:
        ax_blocks = []
        for axis in (0, 1):
            acc = None
            for fq, wq in zip(f, w):
                pts = sens.pixels + np.asarray(centre) + [0.0, speed * (a + fq * exposure)]
                m = wq * (sens.pool @ field_matrix(pts, axis))
                acc = m if acc is None else acc + m
            ax_blocks.append(acc)
        L = sens.pool.shape[0]
        order = np.ravel(np.column_stack((np.arange(L), np.arange(L) + L)))
        blocks.append(sparse.vstack(ax_blocks, format="csr")[order])
    return sparse.vstack(blocks, format="csr")


# ----------------------------------------------------------------------------- regions

def _subtract(base, cuts):
    """Interval set difference [(a,b)] minus union(cuts)."""
    out = list(base)
    for lo, hi in cuts:
        nxt = []
        for a, b in out:
            if hi <= a or lo >= b:
                nxt.append((a, b))
                continue
            if lo > a:
                nxt.append((a, lo))
            if hi < b:
                nxt.append((hi, b))
        out = nxt
    return [(a, b) for a, b in out if b - a > 1e-12]


@dataclass
class RegionSpec:
    radius: float
    speed: float
    ages: list
    exposure: float
    lenslet_edges: np.ndarray
    retained: dict = field(default_factory=dict)   # column -> list of rows

    def intervals(self, x, s):
        """Target-frame y intervals at abscissa x for whole, physical entry and valid gap."""
        R = self.radius
        if abs(x) >= R:
            return {"whole": [], "physical": [], "valid": []}
        d = math.sqrt(R * R - x * x)
        whole = [(-d, d)]
        V, e = self.speed, self.exposure
        # A target point y was physically seen if its source track in some window
        # [y - s - V(a+e), y - s - V a] meets the chord (-d, d).
        seen_phys = [(-d + s + V * a, d + s + V * (a + e)) for a in self.ages]
        col = int(np.searchsorted(self.lenslet_edges, x, side="right") - 1)
        cells = []
        for r in self.retained.get(col, []):
            lo, hi = max(-d, self.lenslet_edges[r]), min(d, self.lenslet_edges[r + 1])
            if hi > lo:
                cells.append((lo, hi))
        seen_valid = [(lo + s + V * a, hi + s + V * (a + e)) for a in self.ages for lo, hi in cells]
        return {"whole": whole, "physical": _subtract(whole, seen_phys), "valid": _subtract(whole, seen_valid)}

    def contains(self, xy, s):
        """Pointwise membership for the same three regions (used on mark patch grids)."""
        out = {k: np.zeros(len(xy), bool) for k in ("whole", "physical", "valid")}
        xs, inverse = np.unique(xy[:, 0], return_inverse=True)
        for u, x in enumerate(xs):
            sel = np.flatnonzero(inverse == u)
            y = xy[sel, 1]
            for k, iv in self.intervals(x, s).items():
                hit = np.zeros(len(sel), bool)
                for a, b in iv:
                    hit |= (y >= a) & (y < b)
                out[k][sel] = hit
        return out


@dataclass
class Moment:
    area: float
    cols: np.ndarray
    gram: np.ndarray     # (1/|M|) int_M t t^T, local columns
    mean: np.ndarray     # (1/|M|) int_M t

    def scored(self, whole_mean):
        """Return the piston-referenced quadratic form Q with risk = e^T Q e."""
        q = self.gram - np.outer(self.mean, whole_mean) - np.outer(whole_mean, self.mean) + np.outer(whole_mean, whole_mean)
        return 0.5 * (q + q.T)


def region_moments(spline, marks, spec, lead_s, hx=0.005, hm=0.002, gl=4):
    """Integrate t(u) t(u)^T over target regions; t = basis at issue coords u - (0, V tau)."""
    s = spec.speed * lead_s
    R = spec.radius
    z, wz = roots_legendre(gl)
    # Local column universe.
    cols = []
    for c in spline.comps:
        I = np.arange(math.floor(-R / c.pitch) - 2, math.floor(R / c.pitch) + 3)
        J = np.arange(math.floor((-R - s) / c.pitch) - 2, math.floor((R - s) / c.pitch) + 3)
        cols.append(c.col(I[:, None], J[None, :]).ravel())
    bg_cols = np.unique(np.concatenate(cols))
    n_mark = marks.size if marks is not None else 0
    allcols = np.concatenate([bg_cols, spline.size + np.arange(n_mark)])
    loc = {int(cg): k for k, cg in enumerate(allcols)}
    N = len(allcols)
    acc = {k: [0.0, np.zeros(N), np.zeros((N, N))] for k in ("whole", "physical", "valid")}
    knots = sorted({k * c.pitch for c in spline.comps
                    for k in range(-c.half, c.half + 1)})
    knots = np.asarray(knots)
    xs = -R + hx * (np.arange(int(round(2 * R / hx))) + 0.5)
    for x in xs:
        ivs = spec.intervals(x, s)
        # x-basis for each component (amplitude included)
        xparts = []
        for c in spline.comps:
            i0 = math.floor(x / c.pitch)
            I = np.arange(i0 - 1, i0 + 3)
            xparts.append((c, I, c.amp * beta(x / c.pitch - I)))
        for name, iv in ivs.items():
            for ya, yb in iv:
                a, b = ya - s, yb - s          # issue coordinates
                br = np.concatenate([[a], knots[(knots > a) & (knots < b)], [b]])
                lo, hi = br[:-1], br[1:]
                Y = ((hi - lo)[:, None] * (z[None, :] + 1) / 2 + lo[:, None]).ravel()
                W = ((hi - lo)[:, None] * wz[None, :] / 2).ravel()
                colv, coef, ycols = [], [], []
                yb_list = []
                for c, I, bx in xparts:
                    J = np.arange(math.floor(a / c.pitch) - 2, math.floor(b / c.pitch) + 3)
                    By = beta(Y[:, None] / c.pitch - J[None, :])   # (nY, nJ)
                    base = sum(len(q) for q in yb_list)
                    yb_list.append(J)
                    for ii, bxi in zip(I, bx):
                        if bxi == 0.0:
                            continue
                        colv.append(c.col(ii, J)); coef.append(np.full(len(J), bxi)); ycols.append(base + np.arange(len(J)))
                    if c is xparts[0][0]:
                        Ball = By
                    else:
                        Ball = np.hstack((Ball, By))
                colv = np.concatenate(colv); coef = np.concatenate(coef); ycols = np.concatenate(ycols)
                Gy = (Ball * W[:, None]).T @ Ball
                my = W @ Ball
                li = np.fromiter((loc[int(q)] for q in colv), int, len(colv))
                A = acc[name]
                A[0] += hx * (b - a)
                A[1][li] += hx * coef * my[ycols]
                A[2][np.ix_(li, li)] += hx * np.outer(coef, coef) * Gy[np.ix_(ycols, ycols)]
    if marks is not None:
        for k in marks.active:
            cen = marks.c[k] + [0.0, s]
            g1 = np.arange(-marks.r1, marks.r1, hm) + hm / 2
            gx, gy = np.meshgrid(g1, g1, indexing="ij")
            keep = np.hypot(gx, gy) < marks.r1
            pts = np.column_stack((gx[keep], gy[keep])) + cen
            member = spec.contains(pts, s)
            issue = pts - [0.0, s]
            Mk = marks.matrix(issue).tocsc()[:, [2 * k, 2 * k + 1]].toarray()
            Bg = spline.matrix(issue).tocsc()[:, bg_cols]
            mcols = np.array([loc[spline.size + 2 * k], loc[spline.size + 2 * k + 1]])
            for name in acc:
                sel = member[name]
                if not np.any(sel):
                    continue
                A = acc[name]
                Ms = Mk[sel]
                A[1][mcols] += hm * hm * Ms.sum(axis=0)
                A[2][np.ix_(mcols, mcols)] += hm * hm * Ms.T @ Ms
                cross = hm * hm * (Bg[sel].T @ Ms)             # (n_bg, 2)
                cross = np.asarray(cross)
                bgl = np.arange(len(bg_cols))
                A[2][np.ix_(bgl, mcols)] += cross
                A[2][np.ix_(mcols, bgl)] += cross.T
    out = {}
    for name, (area, m, G) in acc.items():
        out[name] = Moment(area, allcols, G / area if area > 0 else G, m / area if area > 0 else m)
    return out


def risks(moments, errors_local):
    wm = moments["whole"].mean
    res = {}
    for name, mo in moments.items():
        if mo.area <= 0:
            res[name] = None
            continue
        Q = mo.scored(wm)
        res[name] = np.einsum("ie,ij,je->e", errors_local, Q, errors_local)
    return res


def population(moments, A_cols, chol_solve):
    """Expected risk = tr(Q) - tr(Q A^T C^-1 A) for identity prior on the local columns."""
    wm = moments["whole"].mean
    out = {}
    CA = chol_solve(A_cols)
    S = A_cols.T @ CA             # A^T C^-1 A restricted to local columns
    for name, mo in moments.items():
        Q = mo.scored(wm)
        out[name] = float(np.trace(Q) - np.sum(Q * S))
    return out
