"""Check published crossing brackets and exterior-sector gains by direct LMMSE.

Use registered P0 optics. Distinct calculation from both reviews: end-age
exponentials with direct SPD solves, a coefficient kernel, and a high-order
disk/crescent integration split at the analytic chord transition.
"""
from pathlib import Path
from functools import lru_cache
import json
import os
import sys

for var in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"
import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import brentq
from scipy.special import roots_legendre

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "experiments"))
import fixed_sector_pilot as pilot

p = json.loads((ROOT / "experiments/fixed_sector_pilot.json").read_text())
basis = pilot.FrozenBasis(p["spline_components"], 108.)
split = basis.grids[1][-1]
R = p["main_aperture_m"] / 2
V = p["wind_north_mps"]


class Scene:
    def __init__(self, radius, ages):
        local = dict(p, exposure_end_ages_s=ages)
        centres = pilot.configurations(p)["narrow"]
        main, aux = (pilot.instrument(p, flag) for flag in (True, False))
        rows = [pilot.sensor_rows(basis, main, [0, 0], local)]
        for node in centres:
            pad = np.asarray(node.position_enu_m[:2])*radius/20.2
            rows.append(pilot.sensor_rows(basis, aux, pad, local))
        h = sparse.vstack(rows, format="csr")
        h.eliminate_zeros()
        self.idx = np.unique(h.indices)
        self.band = self.idx >= split
        self.h = h[:, self.idx].toarray()
        self.n = rows[0].shape[0]
        count = len(ages)
        self.a = np.r_[np.repeat(ages, len(main[2])), np.tile(np.repeat(ages, len(aux[2])), len(centres))]
        self.sigma = np.r_[np.tile(main[2], count), np.tile(aux[2], count*len(centres))]
        self.gg = [(block @ block.T).toarray() for block in (h[:, :split], h[:, split:])]

    def posterior(self, times):
        c = np.diag(self.sigma**2)
        m = self.h.copy()
        for i, life in enumerate(times):
            c += self.gg[i] * np.exp(-abs(self.a[:, None]-self.a)/life)
            m[:, self.band == i] *= np.exp(-self.a[:, None]/life)
        def explained(n):
            rhs = m[:n]
            return rhs.T @ cho_solve(cho_factor(c[:n, :n]), rhs)
        return explained(self.n), explained(len(c))


@lru_cache(maxsize=8)
def target(tau, section, nx=140, ny=70):
    shift = tau*V
    x_nodes, xw = roots_legendre(nx)
    y_nodes, yw = roots_legendre(ny)
    tip = np.arccos(min(1, shift/(2*R)))
    boundaries = sorted(set([-np.pi/2, -tip, tip, np.pi/2])) if section == "entry" else [-np.pi/2, np.pi/2]
    designs, weights = [], []
    for lo, hi in zip(boundaries[:-1], boundaries[1:]):
        u = lo+(hi-lo)*(x_nodes+1)/2
        x, half = R*np.sin(u), R*np.cos(u)
        height = np.minimum(2*half,shift) if section == "entry" else 2*half
        y = -half[:,None]+height[:,None]*(1+y_nodes)/2-shift
        xy = np.column_stack([np.repeat(x,ny), y.ravel()])
        w = ((hi-lo)/4*xw[:,None]*half[:,None]*height[:,None]*yw).ravel()
        designs.append(basis.sample(xy)); weights.append(w)
    b = sparse.vstack(designs,format="csr")
    w = np.concatenate(weights); w /= w.sum()
    mu = np.asarray(w @ b)
    q = (b.T @ b.multiply(w[:,None])).tocsr()
    return q, mu


def scores(scene, kernels, times, tau, section):
    q, mu = target(tau, section)
    _, piston = target(tau, "whole")
    reference = q.diagonal().sum() - 2*mu@piston+piston@piston
    idx = scene.idx
    moment = q[idx][:,idx].tocoo()
    temporal = np.exp(-tau/np.array(times)[scene.band.astype(int)])
    mean = mu[idx]*temporal
    pist = piston[idx]*temporal
    vv = temporal[moment.row]*temporal[moment.col]*moment.data
    values = [(w[moment.row,moment.col]@vv + (pist-2*mean)@w@pist)/reference for w in kernels]
    return np.array(values)


def main():
    out={"integration": "Gauss-Legendre 140 angular x 70 vertical nodes per domain segment",
         "definition": "end-of-exposure OU, full-target piston before masking, known zero mean"}
    extended = Scene(65., [0,.05,.5,1,2,2.999,3.6,3.8,4.,4.2])
    out["exterior_percent_gain"] = {}
    for t in [(1.,1.),(1.,10.),(1.,np.inf),(np.inf,np.inf)]:
        main_skill, aux = scores(extended, extended.posterior(t), t, .5, "entry")
        out["exterior_percent_gain"][str(t)] = 100*(aux-main_skill)/(1-main_skill)
    short = Scene(20.2, p["exposure_end_ages_s"])
    out["root_ms"] = {}
    for life, brackets in [(.25, [(.30,.45),(.28,.40)]), (.5, [(.65,.76),(.55,.68)]),
                           (1., [(1.15,1.40),(.90,1.18)]), (2., [(2.0,2.22),(1.50,1.73)]),
                           (4., [(2.72,3.08),(2.10,2.52)]), (np.inf, [(3.6,4.05),(3.55,4.05)])]:
        times = [life,life]
        kernels = short.posterior(times)
        for region,(lo,hi) in zip(("whole","entry"),brackets):
            result=[1000*brentq(lambda tau: scores(short,kernels,times,tau,region)[i]-.05,
                                lo,hi,xtol=5e-6) for i in (0,1)]
            out["root_ms"][f"{life}/{region}"] = {"main":result[0],"augmented":result[1],"shift":result[1]-result[0]}
    (HERE/"population.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
