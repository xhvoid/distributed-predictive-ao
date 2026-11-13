"""Independent population-risk check of P0. Takes frozen candidate root, outputs JSON.
Only library reused across implementations is the pinned donor's aperture geometry.
A separately written SciPy B-spline design, Gauss-Legendre slicing and exact
posterior predictive variance replace the candidate's episode estimator and scoring.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.interpolate import BSpline
from scipy.linalg import cholesky, solve_triangular, cho_solve
from scipy.special import roots_legendre
from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry, lenslet_indices_from_id

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=Path)
parser.add_argument("--order", type=int, default=12)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
profile = json.loads((args.root / "experiments/fixed_sector_pilot.json").read_text())
saved = json.loads((args.root / "experiments/fixed_sector_results.json").read_text())
R = profile["main_aperture_m"] / 2
v = profile["wind_north_mps"]
ages = np.array(profile["exposure_end_ages_s"])
shutter = profile["exposure_s"]
radius = profile["helper_aperture_m"]/2
ncell = profile["main_lenslets_across"]
grid = np.linspace(-R, R, ncell+1)
spline = BSpline.basis_element(np.arange(-2,3), extrapolate=False)
components = profile["spline_components"]
extent = max(np.hypot(p[0],p[1])+radius for a in saved["arms"].values()
             for p in a["station_centres_m"].values())+v*max(ages.max()+shutter,.5)

def design(xy, grad=None):
    matrices = []
    for c in components:
        pitch = c["pitch_m"]
        half = int(np.ceil(extent/pitch))+2
        z = xy/pitch
        ij = np.floor(z).astype(int)[:,:,None] + np.arange(-1,3)
        assert np.max(np.abs(ij))<=half
        dx,dy = (z[:,ax,None]-ij[:,ax,:] for ax in (0,1))
        sx = np.nan_to_num(spline(dx,nu=int(grad == 0)))
        sy = np.nan_to_num(spline(dy,nu=int(grad == 1)))
        value = c["coefficient_rms_nm"] * (sx[:,:,None]*sy[:,None,:]).ravel()
        if grad is not None:
            value /= pitch
        col = (ij[:,0,:,None]+half)*(2*half+1)+(ij[:,1,None,:]+half)
        matrices.append(sparse.csr_matrix((value,col.ravel(),np.arange(len(z)+1)*16),
                                          shape=(len(z),(2*half+1)**2)))
    return sparse.hstack(matrices,format="csr")

def optics(who):
    n = profile[who+"_pupil_samples"]
    g = build_shack_hartmann_geometry(telescope_diameter_m=profile[who+"_aperture_m"],
        pupil_shape=(n,n), n_lenslets_across=profile[who+"_lenslets_across"], 
        min_fill_fraction=profile["min_lenslet_fill_fraction"])
    xy = np.array([g.x_m[g.pupil_mask],g.y_m[g.pupil_mask]]).T
    mask = np.array([m[g.pupil_mask] for m in g.subaperture_masks])
    counts = mask.sum(axis=1)
    photons = profile["helper_detected_electrons_per_exposure"] * counts / len(xy) * (profile[who+"_aperture_m"]/(2*radius))**2
    sigma = 1e9 * np.deg2rad(profile["centroid_spot_rms_arcsec"]/3600) / np.sqrt(photons)
    return g, xy, sparse.csr_matrix(mask/counts[:,None]), sigma

main, helper = optics("main"),optics("helper")
def build_rows(op, center, ages):
    geom, xy, pool, sigma = op
    z,weights = roots_legendre(2)
    H = []
    for end in ages:
        coords = [xy+center+[0,v*(end+(1+s)*shutter/2)] for s in z]
        axes = []
        for axis in (0,1):
            means = sum(w*(pool @ design(c,axis)) for c,w in zip(coords,weights))/2
            axes.append(means)
        H.append(sparse.vstack(axes,format="csr")[np.arange(2*len(sigma)).reshape(2,-1).T.ravel()])
    return sparse.vstack(H,format="csr"),np.tile(np.repeat(sigma,2),len(ages))

retained = [lenslet_indices_from_id(name) for name in main[0].subaperture_ids]
def subtract(intervals, others):
    for a,b in others:
        new = []
        for lo,hi in intervals:
            if lo < a:
                new.append((lo,min(hi,a)))
            if hi > b:
                new.append((max(lo,b),hi))
        intervals = new
    return intervals

def quadrature(lead, region, order):
    # Split in x at main lenslet borders and at the disk's crossing of horizontal cell edges.
    # Further split at narrow-helper x supports for the direct-subset diagnostics.
    loc = np.array(list(saved['arms']['narrow']['station_centres_m'].values()))
    cross = np.sqrt(np.maximum(0,R**2-grid**2))
    endpoints = sorted(set([-R,R,*grid,*cross,*(-cross),*(loc[:,0]-radius),*(loc[:,0]+radius)]))
    stations = loc[:,:2]
    z,w = roots_legendre(order)
    yz,yw = roots_legendre(3*order)
    coords, weights = [],[]
    for e,f in zip(endpoints,endpoints[1:]):
        lo,hi = np.arcsin(e/R),np.arcsin(f/R)
        for q,wx in zip(z,w):
            angle = (lo+hi)/2+(hi-lo)*q/2
            x,d = R*np.sin(angle), R*np.cos(angle)
            shift = lead*v
            segments = [(-d,d)]
            if region == "valid":
                col = min(ncell-1,max(0,int((x+R)*ncell/(2*R))))
                limits = [i for i,j in retained if j==col]
                assert len(limits) == max(limits)-min(limits)+1
                bottom = max(-d,grid[min(limits)])
                top = min(d,grid[max(limits)+1])
                if bottom < top:
                    segments = subtract(segments,[(bottom+shift+v*a,top+shift+v*(a+shutter)) for a in ages])
            elif region != "whole":
                segments = subtract(segments,[(-d+shift,d+shift)])
            if region == "narrow_hit":
                # Complement the part of the geometric crescent outside all helper capsules.
                caps = []
                for sx,sy in stations:
                    if abs(x-sx)<radius:
                        dy = np.sqrt(radius**2-(x-sx)**2)
                        caps += [(sy+v*(a+lead)-dy,sy+v*(a+lead+shutter)+dy) for a in ages]
                segments = subtract(segments,subtract(segments,caps))
            for a,b in segments:
                if b>a:
                    coords.extend(np.column_stack([np.full(len(yz),x),(b+a)/2+(b-a)/2*yz]))
                    weights.extend(yw*(b-a)/2*wx*(hi-lo)/2*d)
    return np.array(coords),np.array(weights)

def targets(lead):
    out = {}
    regions = ["whole","geometric","valid"]
    if lead == .5:
        regions.append("narrow_hit")
    for region in regions:
        xy,w = quadrature(lead,region,args.order)
        T = design(xy-[0,v*lead])
        weights = w/w.sum()
        if region == "whole":
            piston = np.asarray(T.T @ weights).ravel()
        prior = np.asarray(T.multiply(T).sum(axis=1)).ravel() - 2*(T@piston) + piston @ piston
        out[region] = dict(T=T,weights=weights,prior=prior,piston=piston,area=w.sum()/(np.pi*R**2))
    return out

def risks(H,sigma,targets):
    cov = (H @ H.T).toarray()
    cov.flat[::len(sigma)+1] += sigma**2
    chol = cholesky(cov,lower=True)
    res = {}
    for region,t in targets.items():
        weights=t['weights']
        explained = 0.
        for start in range(0,len(weights),1024):
            idx = slice(start,start+1024)
            cross = (H @ t['T'][idx].T).toarray() - (H@t['piston'])[:,None]
            c = solve_triangular(chol,cross,lower=True)
            explained += weights[idx] @ np.sum(c**2,axis=0)
        res[region] = float(weights @ t['prior']-explained)
    return res

def episode_risk(target,errors):
    T=target['T']
    weights=target['weights']
    piston=target['piston']@errors
    mse=np.zeros(errors.shape[1])
    for start in range(0,len(weights),256):
        idx = slice(start,start+256)
        mse += weights[idx] @ np.square(T[idx]@errors-piston)
    return mse

def run():
    out={'review':'discrete P0 expectation with independently integrated scores',
         'main_pupil_samples':int(main[0].pupil_mask.sum()),
         'retained_main_samples':int(np.sum(main[0].subaperture_masks)),
         'main_lenslets':len(main[0].subaperture_ids),
         'order':args.order,'leads':{}}
    Hm,sm=build_rows(main,np.zeros(2),ages)
    n=profile["test_episodes"]
    truth=np.random.default_rng(profile["atmosphere_seed"]).normal(size=(Hm.shape[1],n))
    ym=Hm@truth+sm[:,None]*np.random.default_rng(profile["main_noise_seed"]).normal(size=(len(sm),n))
    def errors(H,sigma,Y):
        cov=(H@H.T).toarray()
        cov.flat[::len(sigma)+1] += sigma**2
        return truth-H.T@cho_solve((cholesky(cov,lower=True),True),Y)
    operators={'main':(Hm,sm)}
    err={'main':errors(Hm,sm,ym)}
    for arm in ['in_pupil','uniform','narrow','radius_shift','ground_null']:
        centers = list(saved['arms'][arm]['station_centres_m'].values())
        horizon_cases = [('all',ages)]
        if arm in ('in_pupil','narrow'):
            horizon_cases.append(('older',ages[2:]))
        for tag,ha in horizon_cases:
            chunks = [(Hm,sm)]+[build_rows(helper,p[:2],ha) for p in centers]
            operators[arm if tag=='all' else arm+'_older']=(
                sparse.vstack([h for h,_ in chunks],format='csr'),np.concatenate([s for _,s in chunks]))
            if tag=='all' and arm in ('narrow','in_pupil','uniform'):
                Y=[ym]
                for (h,s),serial in zip(chunks[1:],saved['arms'][arm]['noise_detector_serial_by_station'].values()):
                    rng=np.random.default_rng([profile["helper_noise_seed"],serial])
                    Y.append(h@truth+s[:,None]*rng.normal(size=(len(s),n)))
                err[arm]=errors(*operators[arm],np.vstack(Y))
    boot=np.random.default_rng(profile['bootstrap_seed']).integers(n,size=(profile['paired_bootstrap_draws'],n))
    for L in [10,250,500]:
        t=targets(L/1000)
        out['leads'][L]={'fraction_entire_pupil':{k:v['area'] for k,v in t.items()},
                         'expected_mse_nm2':{arm:risks(h,s,t) for arm,(h,s) in operators.items()}}
        episode_scores={k:{region:episode_risk(target,e) for region,target in t.items()} for k,e in err.items()}
        out['leads'][L]['paired_episode_rmse_nm']={k:{r:float(np.sqrt(v.mean())) for r,v in a.items()} for k,a in episode_scores.items()}
        comparisons={}
        for k in ['main','in_pupil','uniform']:
            cells={}
            for region,base in episode_scores[k].items():
                diff=base-episode_scores['narrow'][region]
                samples=diff[boot].mean(axis=1)/base[boot].mean(axis=1)
                cells[region]=dict(relative_mse_reduction=float(diff.mean()/base.mean()),ci95=np.quantile(samples,[.025,.975]).tolist())
            comparisons[k]=cells
        out['leads'][L]['paired_episode_narrow_vs_reference']=comparisons
    return out

args.output.write_text(json.dumps(run(),indent=2)+'\n')
