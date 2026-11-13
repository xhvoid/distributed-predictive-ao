"""Integrate P0 forecast error over physical and retained-lenslet footprints.

The integration works in future pupil coordinates. Each mask has unit total
weight for MSE, but all three use the piston of the complete target pupil.
"""
from dataclasses import dataclass
from math import asin, cos, sin, sqrt

import numpy as np
from scipy.linalg import solve_triangular
from scipy.special import roots_legendre

from shwfs_ao.wfs.shack_hartmann.geometry import (
    build_shack_hartmann_geometry,
    lenslet_indices_from_id,
)


REGIONS = ("whole", "entry", "valid_gap")


@dataclass
class RegionMoment:
    area_m2: float
    columns: np.ndarray
    gram: np.ndarray

    def risk(self, errors):
        """Mean-square piston-removed OPD error in each episode, in nm²."""
        selected = errors[self.columns]
        return np.sum(selected * (self.gram @ selected), axis=0)

    def expected_gain(self, factors):
        """Trace of the signed posterior covariance change times the region Gram."""
        positive, negative = factors
        return float(self.risk(positive).sum() - self.risk(negative).sum())

    def expected_risk(self, model, arm):
        """Exact Gaussian risk for an identity-prior coefficient vector, in nm²."""
        h = model.operators[arm][:, self.columns].toarray()
        whitened = solve_triangular(model.cholesky[arm], h, lower=True)
        return float(np.trace(self.gram) - np.sum(whitened * (whitened @ self.gram)))


def _main_lenslets(profile):
    sample_count = profile["main_pupil_samples"]
    count = profile["main_lenslets_across"]
    diameter = profile["main_aperture_m"]
    geometry = build_shack_hartmann_geometry(
        telescope_diameter_m=diameter, pupil_shape=(sample_count, sample_count),
        n_lenslets_across=count, min_fill_fraction=profile["min_lenslet_fill_fraction"])
    retained = [lenslet_indices_from_id(item) for item in geometry.subaperture_ids]
    # Each retained row defines its filled lenslet square clipped to the physical disk.
    return np.linspace(-diameter/2, diameter/2, count+1), retained


def _intersection_x(radius, cx, cy, r):
    """Abscissae where a circle meets the science pupil (two, one or none)."""
    distance = np.hypot(cx, cy)
    if distance == 0 or distance > radius+r or distance < abs(radius-r):
        return []
    along = (radius**2 - r**2 + distance**2)/(2*distance)
    perp = sqrt(max(0., radius**2-along**2))
    return [(along*cx-perp*cy)/distance, (along*cx+perp*cy)/distance]


def _radial_edges(x, centre, r):
    cx, cy = centre
    distance = abs(x-cx)
    if distance >= r:
        return []
    d = sqrt(r*r-distance*distance)
    return [cy-d, cy+d]


def _geometry(profile, lead_s, centres, radii, order):
    """Integrate all three regions on one mesh, split at both compact-mark radii.

    For each abscissa, merge all transported lenslet/exposure support intervals.
    Break the chord at masks, spline knots, and each radial-taper boundary.
    """
    radius = profile["main_aperture_m"]/2
    speed = profile["wind_north_mps"]
    travel = speed*lead_s
    ages = np.asarray(profile["exposure_end_ages_s"])
    starts = travel + speed*ages
    ends = starts + speed*profile["exposure_s"]
    grid, retained = _main_lenslets(profile)
    north = np.array([0., travel])
    future_centres = centres+north
    pitches = [c["pitch_m"] for c in profile["spline_components"]]
    x_breaks = {-radius, radius, *grid}
    y_splines = set()
    for pitch in pitches:
        limit = int(np.ceil((radius+travel)/pitch))+1
        knots = np.arange(-limit, limit+1)*pitch
        x_breaks.update(knots)
        y_splines.update(knots+travel)
    # Angular coordinates regularize the vertical chord at the main pupil limb.
    for rad in radii:
        for cx, cy in future_centres:
            x_breaks.update([cx-rad, cx+rad])
            x_breaks.update(_intersection_x(radius, cx, cy, rad))
    for edge in (*grid, *y_splines):
        if abs(edge) < radius:
            ell = sqrt(radius**2-edge**2)
            x_breaks.update([-ell, ell])
    for v in np.r_[starts, ends]:
        # Circles shifted vertically by the frozen-flow exposure history.
        x_breaks.update(_intersection_x(radius, 0., v, radius))
        for edge in grid:
            if abs(edge + v) < radius:
                ell = sqrt(radius**2-(edge+v)**2)
                x_breaks.update([-ell, ell])
    theta_edges = sorted(asin(x/radius) for x in x_breaks if -radius <= x <= radius)
    z, w = roots_legendre(order)
    buffers = [[], [], [], []]
    queued = 0
    for th0, th1 in zip(theta_edges, theta_edges[1:]):
        if th1 <= th0:
            continue
        mid, scale = (th0+th1)/2, (th1-th0)/2
        for zx, wx in zip(z,w):
            th = mid+zx*scale
            x, d = radius*sin(th), radius*cos(th)
            col = np.searchsorted(grid, x, side="right")-1
            cells = [(max(-d,grid[row]), min(d,grid[row+1]))
                     for row, j in retained if j == col]
            intervals = [(a+s,b+e) for a,b in cells if b>a for s,e in zip(starts,ends)]
            merged = []
            for lo,hi in sorted(intervals):
                if merged and lo <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1],hi))
                else:
                    merged.append((lo,hi))
            # With northward transport and a fresh shutter ending at issue, the
            # latest complete disk contains all previously seen non-entry pixels.
            entry_top = min(d, -d+travel)
            limits = {-d, d, entry_top, *y_splines}
            for centre in future_centres:
                for rad in radii:
                    limits.update(_radial_edges(x, centre, rad))
            for lo,hi in merged:
                limits.update((lo,hi))
            ys = sorted(y for y in limits if -d <= y <= d)
            a,b = np.asarray(ys[:-1]), np.asarray(ys[1:])
            positive = b-a > 1e-13
            ym, dy = (a[positive]+b[positive])/2,(b[positive]-a[positive])/2
            y = (ym[:,None]+dy[:,None]*z).ravel()
            entry = ym < entry_top
            valid_gap = np.ones(len(ym), dtype=bool)
            for lo,hi in merged:
                valid_gap &= (ym < lo) | (ym > hi)
            coordinates = np.column_stack((np.full_like(y,x),y))
            weights = (scale*wx*d*dy[:,None]*w).ravel()
            for bucket, data in zip(buffers, (coordinates, weights,
                                  np.repeat(entry,order), np.repeat(valid_gap,order))):
                bucket.append(data)
            queued += len(y)
            if queued >= 18000:
                yield tuple(np.concatenate(bucket) for bucket in buffers)
                buffers = [[], [], [], []]
                queued = 0
    if queued:
        yield tuple(np.concatenate(bucket) for bucket in buffers)


def target_moments(profile, model, lead_ms, order=5):
    """Return whole/entry/valid_gap area and global-piston risk Grams.

    Global column IDs index the forward model's concatenated spline+mark basis.
    Only columns supported within the target are retained in each dense Gram.
    """
    if order < 2 or int(order) != order:
        raise ValueError("quadrature order must be an integer >= 2")
    lead_s = lead_ms/1000
    centres = model.centres_m
    radii = (model.marks.core_radius_m, model.marks.support_radius_m)
    moments = {}
    for xy, weights, entry, gap in _geometry(profile,lead_s,centres,radii,order):
        design = model.target(xy,lead_s).tocsr()
        design.eliminate_zeros()
        for name, mask in zip(REGIONS,(slice(None),entry,gap)):
            local = design[mask]
            w = weights[mask]
            if not len(w):
                continue
            if name not in moments:
                moments[name] = [0., np.zeros(design.shape[1]), None]
            accum = moments[name]
            accum[0] += w.sum()
            accum[1] += local.T @ w
            product = local.T @ local.multiply(w[:,None]).tocsr()
            accum[2] = product if accum[2] is None else accum[2] + product
    if any(name not in moments for name in REGIONS):
        raise ValueError("P0 scoring requires nonempty whole, entry and valid-gap masks")
    area, total, raw = moments["whole"]
    columns = np.flatnonzero(raw.diagonal() > 0)
    piston = total[columns]/area
    result = {}
    for name, (area, total, raw) in moments.items():
        region_mean = total[columns]/area
        gram = raw.tocsr()[columns][:,columns].toarray()/area
        gram -= np.outer(region_mean,piston) + np.outer(piston,region_mean)
        gram += np.outer(piston,piston)
        result[name] = RegionMoment(float(area),columns,gram)
    return result
