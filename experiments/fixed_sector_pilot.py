"""Bounded, single-layer frozen-flow population-Wiener comparison.

Run in the pinned donor's Python, with its src importable. The JSON records
assumptions as well as results. This is a synthetic OPD prior, not a physical
von Karman phase screen or a simulation of the main AO control loop.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dpao.layout import EnvironmentEstimate, generate_layout
from dpao.measurement import SlopeFrame
from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry


def configurations(profile):
    environment = EnvironmentEstimate(layer_winds_mps={"ground": (0, profile["wind_north_mps"])},
                                      source="oracle")
    result = {}
    for name, ring_specs in profile["layouts"].items():
        rings = []
        for spec in ring_specs:
            ring = dict(spec)
            ring.pop("detector_serials")
            placement = dict(ring.pop("placement", {}))
            flat_mode = ring.pop("mode", placement.get("mode"))
            if "mode" in placement and placement["mode"] != flat_mode:
                raise ValueError("conflicting ring placement modes")
            placement["mode"] = flat_mode
            if "sector_width_deg" in ring:
                width = ring.pop("sector_width_deg")
                if "sector_width_deg" in placement and placement["sector_width_deg"] != width:
                    raise ValueError("conflicting ring sector widths")
                placement["sector_width_deg"] = width
            if flat_mode == "upwind_sector":
                placement.setdefault("wind_reference", {"mode": "selected_layer", "layer_id": "ground"})
            ring["placement"] = placement
            rings.append(ring)
        array = {"rings": rings, "mobility": {"mode": "fixed_for_run"},
                 "defaults": {"height_m": 0, "aperture_m": profile["helper_aperture_m"],
                              "guide_star_id": "zenith"},
                 "placement": {"min_station_separation_m": profile["minimum_station_separation_m"]}}
        result[name] = generate_layout({"auxiliary_array": array}, environment)
    return result


def cubic(x, derivative):
    a = np.abs(x)
    if derivative:
        value = np.where(a < 1, -2*a + 1.5*a*a, -0.5 * (2-a)**2)
        return np.where(a < 2, value * np.sign(x), 0)
    return np.where(a < 1, 2/3 - a*a + 0.5*a**3, np.maximum(0, 2-a)**3/6)


class FrozenBasis:
    """Independent standard-normal coefficients on non-wrapping lattices."""
    def __init__(self, components, extent):
        self.grids = []
        self.size = 0
        for component in components:
            pitch = component["pitch_m"]
            half = math.ceil(extent / pitch) + 2
            self.grids.append((pitch, component["coefficient_rms_nm"], half, self.size))
            self.size += (2*half + 1)**2

    def sample(self, xy, axis=None):
        rows_count = len(xy)
        cols, values = [], []
        for pitch, amp, half, offset in self.grids:
            coordinates = xy / pitch
            indices = np.floor(coordinates).astype(int)[:, :, None] + np.arange(-1, 3)
            if np.any(np.abs(indices) > half):
                raise ValueError("query crosses the nonperiodic spline lattice")
            dx, dy = (coordinates[:, i, None] - indices[:, i, :] for i in (0, 1))
            bx, by = cubic(dx, axis == 0), cubic(dy, axis == 1)
            scale = amp if axis is None else amp / pitch
            values.append((scale * bx[:, :, None] * by[:, None, :]).reshape(rows_count, 16))
            col = offset + (indices[:, 0, :, None] + half) * (2*half+1) + (indices[:, 1, None, :] + half)
            cols.append(col.reshape(rows_count, 16))
        val = np.concatenate(values, axis=1)
        col = np.concatenate(cols, axis=1)
        return sparse.csr_matrix((val.ravel(), col.ravel(), np.arange(rows_count+1)*val.shape[1]),
                                 shape=(rows_count, self.size))


def instrument(profile, main):
    who = "main" if main else "helper"
    diameter = profile[who+"_aperture_m"]
    n = profile[who+"_pupil_samples"]
    geometry = build_shack_hartmann_geometry(
        telescope_diameter_m=diameter, pupil_shape=(n,n),
        n_lenslets_across=profile[who+"_lenslets_across"],
        min_fill_fraction=profile["min_lenslet_fill_fraction"])
    pupil = geometry.pupil_mask
    xy = np.column_stack((geometry.x_m[pupil], geometry.y_m[pupil]))
    counts = np.array([np.count_nonzero(mask) for mask in geometry.subaperture_masks])
    pooling = sparse.csr_matrix(np.stack([mask[pupil] for mask in geometry.subaperture_masks]) / counts[:, None])
    # Each valid pixel represents the same fraction of the filled disk. An omitted
    # lenslet's flux is omitted. A one-lenslet helper collects exactly Q electrons.
    electrons = (profile["helper_detected_electrons_per_exposure"] *
                 (diameter/profile["helper_aperture_m"])**2 * counts / len(xy))
    sigma_nm_per_m = 1e9 * np.deg2rad(profile["centroid_spot_rms_arcsec"]/3600) / np.sqrt(electrons)
    return xy, pooling, np.repeat(sigma_nm_per_m, 2), geometry.geometry_hash, geometry.row_ids


def sensor_rows(basis, optics, xy, profile):
    local, pooling = optics[:2]
    age_blocks = []
    # Exposure ends at -age. Frozen OPD at that observation comes from y+v*age.
    # Two-point Gauss integration approximates the rectangular 1 ms shutter.
    fractions = np.array([0.5 - 0.5/np.sqrt(3), 0.5 + 0.5/np.sqrt(3)])
    for end_age in profile["exposure_end_ages_s"]:
        axes = []
        for axis in (0, 1):
            both = [pooling @ basis.sample(local + xy + [0, profile["wind_north_mps"]*(end_age + f*profile["exposure_s"])], axis)
                    for f in fractions]
            axes.append((both[0] + both[1]) / 2)
        order = np.column_stack((np.arange(pooling.shape[0]), np.arange(pooling.shape[0]) + pooling.shape[0])).ravel()
        age_blocks.append(sparse.vstack(axes, format="csr")[order])
    return sparse.vstack(age_blocks, format="csr")


def pupil_quadrature(radius, shift, incoming, nx=96, ny=32):
    """Main-filled disk or its exact incoming crescent, in target-pupil coordinates."""
    dtheta = np.pi/nx
    theta = -np.pi/2 + (np.arange(nx)+0.5) * dtheta
    x, half = radius*np.sin(theta), radius*np.cos(theta)
    height = np.minimum(shift, 2*half) if incoming else 2*half
    if max(height) <= 0:
        return np.empty((0,2)), np.empty(0)
    y = -half[:,None] + height[:,None]*(np.arange(ny)+0.5)/ny
    xy = np.column_stack((np.repeat(x,ny), y.ravel()))
    weights = np.repeat(radius*np.cos(theta)*dtheta * height/ny, ny)
    return xy, weights/weights.sum()


def direct_area(stations, profile, tau):
    """Cross-section quadrature over the union of actual sampling-time capsules."""
    R = profile["main_aperture_m"]/2
    speed = profile["wind_north_mps"]
    n = 19500
    dx = 2*R/n
    x = -R + (np.arange(n)+.5)*dx
    half = np.sqrt(R**2-x**2)
    incoming_top = np.minimum(half, -half + speed*tau)
    intervals = []
    for station in stations:
        sx, sy, _ = station.position_enu_m
        rad = station.aperture_m/2
        intersects = np.abs(x-sx) < rad
        edge = np.sqrt(np.maximum(0, rad**2-(x-sx)**2))
        for age in profile["exposure_end_ages_s"]:
            v0 = sy + speed*(age+tau)
            lo = np.maximum(-half, v0-edge)
            hi = np.minimum(half, v0+speed*profile["exposure_s"]+edge)
            valid = intersects & (lo < hi)
            intervals.append((np.where(valid,lo,half), np.where(valid,hi,half)))
    if not intervals:
        return {"within_full_pupil_fraction":0., "new_as_full_pupil_fraction":0.}
    lo,hi = (np.asarray(z) for z in zip(*intervals))
    order = np.argsort(lo,axis=0)
    lo,hi = (np.take_along_axis(z,order,axis=0) for z in (lo,hi))
    end = -half
    full, new = 0.,0.
    for left,right in zip(lo,hi):
        start = np.maximum(left,end)
        full += np.sum(np.maximum(0, right-start))
        new += np.sum(np.maximum(0, np.minimum(incoming_top,right)-start))
        end = np.maximum(end,right)
    return {"within_full_pupil_fraction":float(full*dx/(np.pi*R**2)),
            "new_as_full_pupil_fraction":float(new*dx/(np.pi*R**2))}


def weighted_mse(residual, piston, weights):
    return weights @ np.square(residual - piston[None,:])


def paired_summary(reference, candidate, indices):
    # Each column of scores is one independent atmospheric episode. Resample
    # indices jointly for all masks, leads and arms. These are pointwise bands.
    base = reference.mean()
    difference = reference - candidate
    sampled_base = reference[indices].mean(axis=1)
    sampled_gain = difference[indices].mean(axis=1)/sampled_base
    return {"mean_mse_reduction_nm2":float(difference.mean()),
            "relative_mse_reduction":float(difference.mean()/base),
            "relative_mse_reduction_ci95":np.quantile(sampled_gain,[.025,.975]).tolist()}


def packet_rows(profile, station, optics, readings, issue_ns=3_000_000_000):
    """Use episode zero as a packet carrying the shared design of this synchronous batch."""
    selected = []
    keys = []
    row_ids = optics[4]
    for j, age in enumerate(profile["exposure_end_ages_s"]):
        end = issue_ns-round(age*1e9)
        first = j*len(row_ids)
        packet = SlopeFrame(
            station=station, start_ns=end-round(profile["exposure_s"]*1e9),
            end_ns=end, available_ns=end, guide_id=station.guide_star_id,
            guide_direction_enu=(0,0,1), calibration_id=optics[3], row_ids=row_ids,
            values=tuple(readings[first:first+len(row_ids),0]*1e-9), valid=(True,)*len(row_ids),
            unit="rad_wavefront_slope", noise_id=f"gaussian-centroid-{profile['helper_detected_electrons_per_exposure']}e-{profile['centroid_spot_rms_arcsec']}arcsec")
        selected.extend(first+row_ids.index(row_id) for row_id, _ in packet.available_rows(issue_ns))
        keys.append(packet.operator_key(issue_ns))
    return selected, keys


def study(profile):
    if profile["layouts"].get("main") != []:
        raise ValueError("P0 requires a main-only reference named main with no helper rings")
    if profile["wind_north_mps"] <= 0:
        raise ValueError("P0 requires a positive northbound wind")
    layouts = configurations(profile)
    # The paired comparison may supply any subset of auxiliary arms in any order.
    layouts = {"main": layouts.pop("main"), **layouts}
    for stations in layouts.values():
        for station in stations:
            if (station.instrument or station.guide_plan_json is not None or station.guide_star_id != "zenith"
                    or station.aperture_m != profile["helper_aperture_m"] or station.position_enu_m[2] != 0):
                raise ValueError("P0 supports only profile-defined homogeneous optics, detector and clocks, a zenith guide and coplanar equal apertures")
    speed = profile["wind_north_mps"]
    max_r = max((np.hypot(*s.position_enu_m[:2])+s.aperture_m/2 for case in layouts.values() for s in case), default=0.)
    required_extent = max(max_r,profile["main_aperture_m"]/2) + speed * max(
        max(profile["exposure_end_ages_s"])+profile["exposure_s"], max(profile["leads_ms"])/1000)
    extent = profile["basis_extent_m"]
    if not math.isfinite(extent) or extent < required_extent - 1e-12:
        raise ValueError(f"fixed basis_extent_m must cover all layouts and times (at least {required_extent:g} m)")
    basis = FrozenBasis(profile["spline_components"], extent)
    n_ep = profile["test_episodes"]
    truth = np.random.default_rng(profile["atmosphere_seed"]).normal(size=(basis.size,n_ep))
    main = instrument(profile,True)
    helper = instrument(profile,False)
    Hm = sensor_rows(basis,main,[0,0],profile)
    n_ages = len(profile["exposure_end_ages_s"])
    sigma_main = np.tile(main[2],n_ages)
    y_main = Hm @ truth + sigma_main[:,None] * np.random.default_rng(profile["main_noise_seed"]).normal(size=(Hm.shape[0],n_ep))
    boot = np.random.default_rng(profile["bootstrap_seed"]).integers(n_ep,size=(profile["paired_bootstrap_draws"],n_ep))
    target = {}
    for lead in profile["leads_ms"]:
        shift = speed*lead/1000
        target[lead] = []
        for region in ("whole","incoming"):
            rule = profile["target_quadrature"]
            xy,w = pupil_quadrature(profile["main_aperture_m"]/2,shift,region == "incoming",
                                    rule["x_sections"],rule["y_points"])
            T = basis.sample(xy-[0,shift]) if len(w) else None
            target[lead].append((T,w))
    risks, arms = {}, {}
    for name, stations in layouts.items():
        active = [s for s in stations if s.enabled]
        operators = [Hm]
        signals = [y_main]
        sigmas = [sigma_main]
        serial = {f"{ring['id']}/{j}":s for ring in profile["layouts"][name]
                  for j,s in enumerate(ring["detector_serials"])}
        if set(serial) != {s.sensor_id for s in stations} or len(set(serial.values())) != len(stations):
            raise ValueError("a distinct physical detector serial is required for every installed station")
        packet_keys = []
        for station in active:
            Hs = sensor_rows(basis,helper,station.position_enu_m[:2],profile)
            sigma = np.tile(helper[2],n_ages)
            rng = np.random.default_rng([profile["helper_noise_seed"],serial[station.sensor_id]])
            reading = Hs @ truth + sigma[:,None]*rng.normal(size=(Hs.shape[0],n_ep))
            selected, keys = packet_rows(profile,station,helper,reading)
            operators.append(Hs[selected]); sigmas.append(sigma[selected]); signals.append(reading[selected])
            packet_keys.extend(keys)
        H = sparse.vstack(operators,format="csr")
        covariance = (H @ H.T).toarray() + np.diag(np.concatenate(sigmas)**2)
        estimate = H.T @ cho_solve(cho_factor(covariance,lower=True), np.vstack(signals))
        error = truth - estimate
        per_lead = {}
        for lead in profile["leads_ms"]:
            cell = {"direct_coverage":direct_area(active,profile,lead/1000)}
            piston = None
            for region,(T,w) in zip(("whole","incoming"),target[lead]):
                if T is None:
                    cell[region] = None
                    continue
                residual = T @ error
                if region == "whole":
                    piston = w @ residual
                risk = weighted_mse(residual,piston,w)
                risks[(name,lead,region)] = risk
                baseline = risks[("main",lead,region)]
                cell[region] = {"rmse_nm":float(np.sqrt(risk.mean())), **paired_summary(baseline,risk,boot)}
            per_lead[str(lead)] = cell
        arms[name] = {"nodes_installed":len(stations),"nodes_used":len(active),
                      "helper_electrons_per_issue":len(active)*n_ages*profile["helper_detected_electrons_per_exposure"],
                      "noise_detector_serial_by_station":serial,
                      "helper_packet_operator_keys_sha256":hashlib.sha256(json.dumps(packet_keys).encode()).hexdigest(),
                      "station_centres_m":{s.sensor_id:list(s.position_enu_m) for s in active}, "leads":per_lead}
    comparisons = {}
    for reference in ("in_pupil","uniform"):
        if reference not in arms or "narrow" not in arms:
            continue
        key = "narrow_vs_"+reference
        comparisons[key] = {}
        for lead in profile["leads_ms"]:
            comparisons[key][str(lead)] = {
                r:paired_summary(risks[reference,lead,r],risks["narrow",lead,r],boot)
                for r in ("whole","incoming") if (reference,lead,r) in risks}
    import shwfs_ao
    donor = Path(shwfs_ao.__file__).resolve().parents[2]
    commit = subprocess.check_output(["git","-C",str(donor),"rev-parse","HEAD"],text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(donor), "status", "--porcelain", "--", "src/shwfs_ao"], text=True)
    if dirty:
        raise ValueError("P0 requires an unmodified donor source tree")
    if commit != profile["donor_commit"]:
        raise ValueError(f"donor commit mismatch: {commit}")
    return {"profile":profile, "donor_commit":commit,"versions":{"numpy":np.__version__,"scipy":scipy.__version__},
            "latent_coefficients":basis.size,"main_geometry_hash":main[3],"aux_geometry_hash":helper[3],
            "main_telemetry_sha256_le_f64":hashlib.sha256(y_main.astype("<f8").tobytes()).hexdigest(),
            "main_rows_per_snapshot":len(main[2]),"helper_rows_per_snapshot":len(helper[2]),
            "estimator":"Population Gaussian LMMSE with known prior, geometry, wind and sensor-noise variance. No training or validation episodes.",
            "scoring":"Held-out independent Gaussian episodes, one issue each. Incoming denotes the geometric filled-aperture entrance crescent. Piston measured on the full target for both regions. Paired pointwise 95% episode bootstrap intervals on fractional MSE reductions; no resolved-horizon claim.",
            "domain":"Single coplanar zenith ground layer, fixed north wind. Radius below 58.5 m is a virtual diagnostic inside the ELT building proxy. No boiling, site optics, detector pixels, DM, WFS feedback, RTC or CNN.",
            "arms":arms,"paired_geometry_contrasts":comparisons}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",type=Path,default=Path(__file__).with_name("fixed_sector_pilot.json"))
    parser.add_argument("--output",type=Path,default=Path(__file__).with_name("fixed_sector_results.json"))
    opts = parser.parse_args()
    result = study(json.loads(opts.profile.read_text()))
    opts.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
