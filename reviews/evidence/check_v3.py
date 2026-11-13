"""Independent, bounded v3 review fixtures. Run with the pinned donor's Python."""
import argparse
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import runpy
import subprocess
import sys

import numpy as np
from scipy.linalg import solve_discrete_lyapunov


def interval_area(y, target_half, centres, speed, lead, history, outside_main):
    # Frozen disks swept continuously along +x. Integrate their clipped union
    # against y. The main swept footprint starts upstream-most at speed*lead-half.
    right = np.minimum(target_half, speed * lead - target_half) if outside_main else target_half
    intervals = []
    for x0, y0 in centres:
        cross2 = 0.25**2 - (y - y0)**2
        half = np.sqrt(np.maximum(0, cross2))
        lo = np.maximum(-target_half, x0 + speed * lead - half)
        hi = np.minimum(right, x0 + speed * (lead + history) + half)
        valid = (cross2 > 0) & (hi > lo)
        intervals.append((np.where(valid, lo, right), np.where(valid, hi, right)))
    lo, hi = (np.asarray(item) for item in zip(*intervals))
    order = lo.argsort(axis=0)
    lo, hi = (np.take_along_axis(item, order, axis=0) for item in (lo, hi))
    end = -target_half
    total = np.zeros_like(y)
    for left, stop in zip(lo, hi):
        total += np.maximum(0, stop - np.maximum(end, left))
        end = np.maximum(end, stop)
    return float(np.sum(total) * (y[1] - y[0]) / (math.pi * 19.5**2))


def coverage(samples, radius, speed, lead, history):
    step = 39 / samples
    y = -19.5 + (np.arange(samples) + 0.5) * step
    half = np.sqrt(19.5**2 - y**2)
    angle = 2 * np.pi * np.arange(8) / 8
    centres = list(zip(radius * np.cos(angle), radius * np.sin(angle)))
    all_fraction, new_fraction = [
        interval_area(y, half, centres, speed, lead, history, new) for new in (False, True)
    ]
    sep = speed * lead
    area_main = math.pi * 19.5**2
    disk_lens = 2 * 19.5**2 * math.acos(sep/39) - 0.5 * sep * math.sqrt(39**2 - sep**2)
    incoming = 1 - disk_lens / area_main
    return dict(all=all_fraction, new=new_fraction, incoming=incoming, share_of_incoming=new_fraction/incoming)


def clear_count(config, elevation):
    # All rays point west. Bound every point in the aperture by contracting
    # and expanding both cylinders by the aperture radius in xy and in z.
    counts = [0, 0]
    for ring in config['auxiliary_array']['rings']:
        n = ring['telescope_count']
        custom = ring.get('relative_azimuths_deg', [360 * i / n for i in range(n)])
        for i, relative in enumerate(custom):
            data = {**ring, **next((o for o in ring.get('overrides', []) if o['slot'] == i), {})}
            if not data['enabled']:
                continue
            az = math.radians(data.get('azimuth_deg', relative + ring['angular_offset_deg']))
            x, y = data['radius_m'] * math.cos(az), data['radius_m'] * math.sin(az)
            for j, sign in enumerate([-1, 1]):
                margin = sign * data['aperture_m'] / 2
                blocked = False
                for key in ('auxiliary_building', 'enclosure'):
                    solid = config['site'][key]
                    length = (solid['height_m'] + margin - data['height_m']) / math.tan(math.radians(elevation))
                    closest = min(max(0, x), max(0, length))
                    blocked |= length >= 0 and math.hypot(x-closest, y) <= solid['diameter_m']/2 + margin
                counts[j] += int(not blocked)
    return counts


def donor_checks(donor):
    sys.path.insert(0, str(donor / 'src'))
    from shwfs_ao.core.geometry import build_pupil_geometry
    from shwfs_ao.backends.native.dm import square_grid_actuator_layout, gaussian_influence_functions
    from shwfs_ao.backends.native.modes import polar_pupil_coordinates, generate_zernike_modes
    from shwfs_ao.wfs.shack_hartmann.geometry import build_shack_hartmann_geometry
    fx = runpy.run_path(str(donor / 'tests/wfs/test_physical_sensor_background.py'))
    def local(d, samples, count, fill):
        return build_shack_hartmann_geometry(telescope_diameter_m=d, pupil_shape=(samples, samples),
                                             n_lenslets_across=count, min_fill_fraction=fill)
    from shwfs_ao.wfs.shack_hartmann.geometric import NativeGeometricShackHartmannSensor
    slopes = {}
    for d, samples, count in ((2.,97,12), (.5,25,3)):
        geom = local(d, samples, count, 0.35)
        grid = geom.pupil_geometry
        inputs = 2e-6 * grid.x_m - 3e-6 * grid.y_m
        wfs = NativeGeometricShackHartmannSensor(geom)
        vectors = [wfs.measure(inputs, random_streams=fx['NamedRandomStreams'](1),
                                include_noise=enabled).vector for enabled in (False, True)]
        expected = np.array([2e-6 if key.endswith(':x') else -3e-6 for key in vectors[0].row_ids])
        slopes[d] = dict(rows=len(expected), all_valid=bool(np.all(vectors[0].valid_rows)),
                         max_abs_error_rad=float(np.max(np.abs(vectors[0].values-expected))),
                         noise_switch_equal=bool(np.array_equal(vectors[0].values,vectors[1].values)))
    rows = {}
    for d in [0.3, 0.5, 0.8, 1.0]:
        count = round(d/0.1)
        rows[d] = 2 * local(d, 8*count+1, count, 0.35).n_subapertures
    pitch = {}
    for d in [8.2, 12.0, 39.0]:
        grid = build_pupil_geometry(telescope_diameter_m=d, pupil_shape=(41,41))
        pitch[d] = float(grid.x_m[0,1]-grid.x_m[0,0])
    totals = {}
    for d in [0.5, 1.0]:
        geom = local(d, 30, 3, 0.3)
        optics = fx['NativeShackHartmannOptics'](geom, fx['WAVELENGTH'], pad_factor=2, detector_window_px=15)
        config = fx['_physical']()
        for source in (config.source, fx['SourceBudgetConfig'](kind='detected_electrons', detected_e_per_full_subap_frame=500)):
            rng = fx['with_detector_physics_domains'](fx['NamedRandomStreams'](4))
            sensor = fx['PhysicalShackHartmannSensor'].calibrate(geom, optics, replace(config, source=source),
                                          wfs_wavelength_m=fx['WAVELENGTH'], random_streams=rng)
            totals.setdefault(source.kind, {})[d] = float(sensor.detected_e_per_subap.sum())
    p = build_pupil_geometry(telescope_diameter_m=2.0, pupil_shape=(97,97))
    x, y, mask = p.x_m, p.y_m, p.pupil_mask
    centres, spacing, _ = square_grid_actuator_layout(2.0, 13)
    f = gaussian_influence_functions(x,y,mask,centres,spacing)[:,mask].T
    modes = generate_zernike_modes(*polar_pupil_coordinates(x,y,2.0), mask, max_radial_order=7)
    z = np.column_stack([value[mask] for value in modes.values()])
    f = f - f.mean(axis=0)
    z -= z.mean(axis=0)
    fitted = f @ np.linalg.lstsq(f, z, rcond=1e-10)[0]
    relative = np.linalg.norm(z-fitted, axis=0) / np.linalg.norm(z, axis=0)
    return dict(source_commit=subprocess.check_output(['git','-C',str(donor),'rev-parse','HEAD'],text=True).strip(),
                pitch_m=pitch, tilt=slopes, sh_rows=rows, photoelectrons_per_frame=totals, actuators=len(centres),
                q=int(np.linalg.matrix_rank(fitted,rtol=1e-10)), mode_count=len(modes),
                fractional_fit_residual_range=[float(relative.min()),float(relative.max())],
                first_two_fit_residuals=relative[:2].tolist())


def run(donor):
    root = Path(__file__).resolve().parents[2]
    config = json.loads(subprocess.check_output(['ruby', '-ryaml', '-rjson', '-e',
        'puts JSON.generate(YAML.safe_load(File.read(ARGV.fetch(0))))', str(root/'configs/examples/multi-ring.yaml')], text=True))
    arch = (root/'docs/distributed-predictive-ao-architecture.md').read_text()
    blocks = [json.loads(b) for b in re.findall(r'~~~json\s+(.*?)\s+~~~', arch, re.S)]
    l01 = next(b for b in blocks if b.get('id')=='L01')
    assert [b['wind_xy_mps'] for b in l01['known_layers']] == [[0,10],[20,0]]
    assert l01['history_budget_s']==3 and l01['main_telescope']['aperture_m']==39
    ring = l01['auxiliary_array']['rings'][0]
    assert (ring['radius_m'],ring['aperture_m'],ring['telescope_count']) == (65,0.5,8)
    assert l01['nominal_helper_pointing']['inward_rad']==0.004
    leads = l01['lead_ms']
    geometry = {}
    error = 0
    for label,radius,speed in [('ground',65,10),('steered_high',25,20),('common_high',65,20)]:
        geometry[label] = {}
        for ms in leads:
            high = coverage(78000,radius,speed,ms/1000,3)
            low = coverage(39000,radius,speed,ms/1000,3)
            error = max(error,*[abs(high[k]-low[k]) for k in ('all','new')])
            geometry[label][ms]=high
    # Independent covariance fixtures and a rank-deficient three-column test.
    cross = np.full(2, 0.3)
    colocated_cov = np.eye(2) + np.ones((2, 2))
    skills = [float(cross[:n] @ np.linalg.solve(colocated_cov[:n, :n], cross[:n]))
              for n in (1, 2)]
    variances = []
    for transition in [np.array([[0.5]]), np.array([[1.0, -0.5], [1.0, 0.0]])]:
        noise = np.zeros_like(transition)
        noise[0, 0] = 0.5**2
        variances.append(float(solve_discrete_lyapunov(transition, noise)[0, 0]))
    assert all(value['all'] == 0 for value in geometry['ground'].values())
    assert geometry['steered_high'][500]['new'] > geometry['common_high'][500]['new'] > 0
    B=np.array([[1.,2.,0.],[0.,0.,0.],[0.,0.,1.]])
    Q=np.linalg.qr(B)[0][:,:2]
    lost=float(np.linalg.norm(B[:,2]-Q@(Q.T@B[:,2])))
    return dict(python=platform.python_version(),numpy=np.__version__,parsed_architecture_blocks=len(blocks),
                architecture_sha256=hashlib.sha256(arch.encode()).hexdigest(),
                ground_first_contact_s=(65-19.5-.25)/10, ground_best_gap_m=65-19.5-.25-10*3.5,
                registered_leads_ms=leads,coverage=geometry,
                quadrature_max_abs_change_in_pupil_fraction=error,
                sky_clear_contracted_and_expanded={E:clear_count(config,E) for E in (30,80)},
                single_site_double_read_skills=skills,
                delay_noise_variances=variances, lost_unit_mode_after_first_two_qr_columns=lost,
                donor=donor_checks(donor))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('donor',type=Path)
    args=parser.parse_args()
    print(json.dumps(run(args.donor.resolve()),indent=2))
