"""Generate a fixed installation once, from an initial wind estimate.

Physical azimuths are counterclockwise from east. Wind vectors point downwind.
All stations, including disabled installed hardware, participate in pad checks.
"""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from math import atan2, cos, degrees, dist, hypot, isclose, isfinite, radians, sin
from types import MappingProxyType
import json


def _number(value, label, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    if minimum is not None and value < minimum:
        raise ValueError(f"{label} must be at least {minimum}")
    return float(value)


def _vector(value, size, label):
    if not isinstance(value, (tuple, list)) or len(value) != size:
        raise ValueError(f"{label} must contain {size} coordinates")
    return tuple(_number(x, label) for x in value)


def _canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def wind_from_to_enu(speed_mps, from_deg):
    """Convert meteorological wind-from (clockwise from north) into ENU flow."""
    speed = _number(speed_mps, "wind speed", 0)
    az = radians(_number(from_deg, "wind from azimuth"))
    return -speed * sin(az), -speed * cos(az)


@dataclass(frozen=True)
class EnvironmentEstimate:
    layer_winds_mps: Mapping = field(default_factory=dict)
    ground_wind_mps: tuple | None = None
    source: str = "estimated"
    available_ns: int = 0

    def __post_init__(self):
        if type(self.available_ns) is not int:
            raise ValueError("wind estimate available_ns must be an integer")
        if self.source not in ("estimated", "oracle"):
            raise ValueError("environment source must be estimated or oracle")
        winds = {k: _vector(v, 2, f"layer {k} wind") for k, v in self.layer_winds_mps.items()}
        object.__setattr__(self, "layer_winds_mps", MappingProxyType(winds))
        if self.ground_wind_mps is not None:
            object.__setattr__(self, "ground_wind_mps", _vector(self.ground_wind_mps, 2, "ground wind"))


@dataclass(frozen=True)
class TelescopeState:
    sensor_id: str
    position_enu_m: tuple
    azimuth_rad: float
    aperture_m: float
    enabled: bool
    guide_star_id: str | None
    instrument_json: str
    pad_radius_m: float
    min_station_separation_m: float
    placement_mode: str
    reference_upwind_rad: float | None
    guide_plan_json: str | None = None
    wind_reference_json: str | None = None
    environment_source: str | None = None
    estimate_available_ns: int | None = None
    installation_ns: int = 0
    geometry_id: str = field(init=False)

    def __post_init__(self):
        # A new state can be constructed for a later exposure. Previous packets keep this object.
        position = _vector(self.position_enu_m, 3, "station position")
        object.__setattr__(self, "position_enu_m", position)
        manifest = [self.sensor_id, position, self.aperture_m, self.instrument_json]
        object.__setattr__(self, "geometry_id", sha256(_canonical(manifest).encode()).hexdigest())

    @property
    def instrument(self):
        """Return a detached copy of the resolved WFS, detector, optics, pupil and clock."""
        return json.loads(self.instrument_json)


def _merge(base, patch):
    result = dict(base)
    if "guide_direction" in patch:
        if "guide_star_id" in patch:
            raise ValueError("select either guide_star_id or guide_direction at each scope")
        result.pop("guide_star_id", None)
        result.pop("guide_direction", None)
    elif "guide_star_id" in patch:
        result.pop("guide_direction", None)
    for key, value in patch.items():
        if isinstance(value, Mapping) and isinstance(result.get(key), Mapping):
            previous = result[key]
            if key == "wfs" and value.get("lenslet_policy", previous.get("lenslet_policy")) != previous.get("lenslet_policy"):
                previous = {k: v for k, v in previous.items() if k not in ("lenslets_across", "target_pitch_m")}
            if key == "wind_reference" and "mode" in value and value["mode"] != previous.get("mode"):
                previous = {}
            result[key] = _merge(previous, value)
        else:
            result[key] = value
    return result


def _upwind(reference, environment):
    mode = reference.get("mode")
    if mode == "manual":
        return _number(reference.get("upwind_azimuth_deg"), "manual upwind_azimuth_deg"), dict(reference)
    if mode == "selected_layer":
        layer = reference.get("layer_id")
        wind = environment.layer_winds_mps.get(layer)
        if wind is None:
            raise ValueError(f"no initial wind estimate for selected layer {layer!r}")
    elif mode == "ground_wind":
        wind = environment.ground_wind_mps
        if wind is None:
            raise ValueError("no initial ground wind estimate")
    else:
        raise ValueError(f"unknown wind reference {mode!r}")
    threshold = _number(reference.get("calm_threshold_mps", 1e-6), "calm_threshold_mps", 0)
    calm = hypot(*wind) <= threshold
    evidence = {**reference, "wind_enu_mps": wind, "calm_threshold_mps": threshold, "used_fallback": calm}
    if calm:
        if "fallback_upwind_azimuth_deg" not in reference:
            raise ValueError(f"{mode}: calm wind has no fallback_upwind_azimuth_deg")
        return _number(reference["fallback_upwind_azimuth_deg"], "calm wind fallback"), evidence
    return degrees(atan2(wind[1], wind[0])) + 180.0, evidence


def _placement(scope):
    """Normalize legacy direct fields and nested placement fields before inheritance."""
    result = dict(scope.get("placement", {}))
    for name in ("spacing", "angular_offset_deg", "relative_azimuths_deg", "min_station_separation_m", "sector_width_deg", "wind_reference"):
        if name in scope:
            if name in result and result[name] != scope[name]:
                raise ValueError(f"conflicting nested and direct placement field {name}")
            result[name] = scope[name]
    return result


def _angle(placement, station, idx, count, environment):
    spacing = placement.get("spacing")
    mode = placement.get("mode") or ("custom_ring" if spacing == "custom" else "uniform_ring")
    offset = _number(placement.get("angular_offset_deg", 0), "angular_offset_deg")
    custom = placement.get("relative_azimuths_deg")
    centre, reference, evidence = offset, None, None
    if mode == "upwind_sector":
        reference, evidence = _upwind(placement.get("wind_reference", {}), environment)
        evidence["resolved_angular_offset_deg"] = offset
        centre += reference
        width = _number(placement.get("sector_width_deg"), "sector_width_deg")
        if not 0 < width < 360:
            raise ValueError("sector_width_deg must lie strictly between 0 and 360")
    elif mode not in ("uniform_ring", "custom_ring"):
        raise ValueError(f"unsupported placement strategy {mode!r}")

    spacing = spacing or ("custom" if mode == "custom_ring" else "uniform")
    if spacing == "custom":
        if mode == "uniform_ring" or custom is None or len(custom) != count:
            raise ValueError("custom spacing needs a custom ring or sector with exactly one angle per slot")
        step = _number(custom[idx], "relative_azimuths_deg")
        if mode == "upwind_sector" and (abs(step) > width/2 or (count == 1 and step != 0)):
            raise ValueError("custom sector angle outside interval or single node away from centre")
    elif spacing in ("uniform", "uniform_angle") and mode != "custom_ring":
        if custom is not None:
            raise ValueError("uniform spacing cannot also specify custom angles")
        if mode == "upwind_sector":
            step = (idx/(count-1) - 0.5) * width if count > 1 else 0.0
        else:
            step = 360.0 * idx / count
    else:
        raise ValueError(f"incompatible spacing {spacing!r} for {mode}")
    angle = _number(station.get("azimuth_deg", centre + step), "station azimuth") % 360
    if mode == "upwind_sector":
        deviation = abs((angle - centre + 180.) % 360. - 180.)
        limit = width/2 if count > 1 else 0.
        if deviation > limit and not isclose(deviation, limit, abs_tol=1e-12):
            raise ValueError("absolute station azimuth lies outside its configured sector")
    return mode, radians(angle), None if reference is None else radians(reference % 360), evidence


def _terrain_height(site, x, y):
    terrain = site.get("terrain", "flat")
    if terrain == "flat":
        return 0.
    if isinstance(terrain, Mapping) and terrain.get("kind") == "plane":
        sx, sy = _vector(terrain.get("slope_enu_xy"), 2, "terrain slope")
        return _number(terrain.get("origin_height_m", 0), "terrain origin height") + sx*x + sy*y
    raise ValueError("supply flat terrain or a registered planar terrain profile")


def _disk(disk):
    centre = _vector(disk.get("centre_enu_xy_m", [0, 0]), 2, "pad centre")
    radius = _number(disk.get("radius_m"), "pad radius", 0)
    return centre, radius


def _validate_site(stations, site):
    clearance = _number(site.get("pad_clearance_m", 0), "pad_clearance_m", 0)
    obstacles = [(d["id"], *_disk(d)) for d in site.get("forbidden_disks", [])]
    for name in ("enclosure", "auxiliary_building"):
        if name in site:
            solid = site[name]
            if solid.get("shape") != "opaque_cylinder":
                raise ValueError(f"unsupported installation footprint for {name}")
            centre = _vector(solid.get("centre_enu_xy_m", [0, 0]), 2, name)
            obstacles.append((name, centre, _number(solid["diameter_m"], name, 0) / 2))
    allowed = site.get("allowed_pads")
    allowed_disks = None if allowed is None else [_disk(d) for d in allowed]
    for i, station in enumerate(stations):
        xy = station.position_enu_m[:2]
        margin = station.pad_radius_m + clearance
        for name, centre, radius in obstacles:
            if dist(xy, centre) <= radius + margin:
                raise ValueError(f"{station.sensor_id}: conflicts with {name} footprint and clearance")
        if allowed_disks is not None and not any(dist(xy, c) + margin <= r for c, r in allowed_disks):
            raise ValueError(f"{station.sensor_id}: outside allowed installation pads")
        for other in stations[:i]:
            sep = max(station.min_station_separation_m, other.min_station_separation_m,
                      station.pad_radius_m + other.pad_radius_m)
            actual = dist(xy, other.position_enu_m[:2])
            if actual == 0 or (actual < sep and not isclose(actual, sep, rel_tol=1e-12)):
                raise ValueError(f"{station.sensor_id} and {other.sensor_id}: separation {actual:g} m, required {sep:g} m")


def _overrides(ring, count):
    result = {}
    for entry in ring.get("overrides", ()):
        idx = entry.get("slot")
        if type(idx) is not int or not 0 <= idx < count or idx in result:
            raise ValueError(f"{ring['id']}: duplicate or invalid override slot {idx!r}")
        result[idx] = entry
    return result


def _guide_plan(station, catalogue, epoch):
    plan = station.get("guide_direction")
    if plan is None:
        label = station.get("guide_star_id")
        if label is None or catalogue is None:
            return label, None
        if label not in catalogue:
            raise ValueError(f"unknown guide {label!r}")
        plan = {"epoch": epoch, **catalogue[label]}
    label = plan.get("id")
    if not isinstance(label, str) or not label or plan.get("epoch") is None:
        raise ValueError("guide direction requires an id and epoch")
    _number(plan.get("az_deg"), "guide sky azimuth")
    el = _number(plan.get("el_deg"), "guide sky elevation")
    if not -90 <= el <= 90:
        raise ValueError("guide sky elevation outside [-90,90]")
    if "magnitude_ab" in plan:
        _number(plan["magnitude_ab"], "guide AB magnitude")
    elif not plan.get("source_flux_id"):
        raise ValueError("guide direction requires magnitude_ab or source_flux_id")
    return label, _canonical(plan)


def _validate_instrument(instrument):
    for section, keys in (("wfs", ("lenslets_across", "intervals_per_lenslet")),
                          ("detector", ("pixels_per_lenslet_side",))):
        for key in keys:
            value = instrument.get(section, {}).get(key)
            if value is not None and (type(value) is not int or value <= 0):
                raise ValueError(f"{key} must be a positive integer")
    for section, key in (("wfs", "min_fill_fraction"), ("detector", "quantum_efficiency"),
                         ("optics", "throughput_excluding_qe")):
        if key in instrument.get(section, {}) and _number(instrument[section][key], key, 0) > 1:
            raise ValueError(f"{key} exceeds one")
    for section, key in (("wfs", "target_pitch_m"), ("clock", "frequency_hz"), ("clock", "exposure_ms")):
        if key in instrument.get(section, {}) and _number(instrument[section][key], key, 0) == 0:
            raise ValueError(f"{key} must be positive")
    for section, key in (("detector", "read_noise_e_rms"), ("clock", "readout_ms")):
        if key in instrument.get(section, {}):
            _number(instrument[section][key], key, 0)



def generate_layout(config, environment=None):
    """Resolve an installation at run start. Return all installed states, including disabled nodes.

    The caller supplies the causal estimate or labelled oracle. This resolver never reads
    the atmosphere truth or the wake field. Measurements cannot update this tuple.
    """
    array = config["auxiliary_array"]
    if array.get("layout", "circumferential") != "circumferential" or array.get("topology", "multi_ring") != "multi_ring":
        raise ValueError("only a circumferential ring topology is supported")
    if array.get("mobility", {}).get("mode", "fixed_for_run") != "fixed_for_run":
        raise ValueError("only fixed_for_run mobility is implemented")
    if "rings" not in array or "telescopes" in array or "telescope_count" in array:
        raise ValueError("supply the canonical auxiliary_array.rings list")
    env = EnvironmentEstimate() if environment is None else environment
    if not isinstance(env, EnvironmentEstimate):
        raise ValueError("layout requires an EnvironmentEstimate")
    start_ns = array.get("mobility", {}).get("start_ns", 0)
    if type(start_ns) is not int or env.available_ns > start_ns:
        raise ValueError("initial environment estimate unavailable at fixed installation time")
    site = config.get("site", {})
    stars = config.get("sky", {}).get("guide_stars")
    catalogue = None if stars is None else {g["id"]:g for g in stars}
    if catalogue is not None and len(catalogue) != len(stars):
        raise ValueError("duplicate guide catalogue identifiers")
    epoch = config.get("sky", {}).get("epoch")
    defaults = array.get("defaults", {})
    stations, ring_ids = [], set()
    for ring in array["rings"]:
        name = ring.get("id")
        if not isinstance(name, str) or not name or "/" in name or name in ring_ids:
            raise ValueError(f"invalid or duplicate ring id {name!r}")
        ring_ids.add(name)
        count = ring.get("telescope_count")
        if type(count) is not int or count < 0:
            raise ValueError(f"{name}: telescope_count must be a nonnegative integer")
        overrides = _overrides(ring, count)
        ring_defaults = _merge(defaults, ring)
        base_placement = _merge(_merge(_placement(defaults), _placement(array)), _placement(ring))
        for idx in range(count):
            entry = overrides.get(idx, {})
            station = _merge(ring_defaults, entry)
            placement = _merge(base_placement, _placement(entry))
            mode, angle, reference, ref_spec = _angle(placement, station, idx, count, env)
            radius = _number(station.get("radius_m"), "radius_m", 0)
            aperture = _number(station.get("aperture_m"), "aperture_m", 0)
            if radius == 0 or aperture == 0:
                raise ValueError(f"{name}/{idx}: radius and aperture must be positive")
            x, y = radius * cos(angle), radius * sin(angle)
            height = _terrain_height(site, x, y) + _number(station.get("height_m", 0), "mounting height", 0)
            guide, guide_plan = _guide_plan(station, catalogue, epoch)
            pad = max(aperture/2, _number(station.get("pad_radius_m", 0), "pad_radius_m", 0))
            separation = _number(placement.get("min_station_separation_m", 0), "min_station_separation_m", 0)
            instrument = {k: station[k] for k in ("wfs", "detector", "optics", "pupil", "clock") if k in station}
            _validate_instrument(instrument)
            wfs = instrument.get("wfs", {})
            if ((wfs.get("lenslet_policy") == "fixed_count" and "target_pitch_m" in wfs)
                    or (wfs.get("lenslet_policy") == "target_pitch" and "lenslets_across" in wfs)):
                raise ValueError(f"{name}/{idx}: conflicting lenslet policy fields")
            switches = (array.get("enabled", True), ring.get("enabled", True), station.get("enabled", True))
            if any(type(v) is not bool for v in switches):
                raise ValueError(f"{name}/{idx}: enabled must be boolean")
            uses_estimate = ref_spec is not None and ref_spec["mode"] != "manual"
            stations.append(TelescopeState(f"{name}/{idx}", (x, y, height), angle, aperture, all(switches), guide,
                                          _canonical(instrument), pad, separation, mode, reference,
                                          guide_plan_json=guide_plan,
                                          wind_reference_json=_canonical(ref_spec) if ref_spec else None,
                                          environment_source=env.source if uses_estimate else None,
                                          estimate_available_ns=env.available_ns if uses_estimate else None,
                                          installation_ns=start_ns))
    _validate_site(stations, site)
    return tuple(stations)


def main():
    """Load a config and print the installed station manifest."""
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="YAML or JSON fixed installation")
    args = parser.parse_args()
    data = args.config.read_text()
    if args.config.suffix.lower() == ".json":
        config = json.loads(data)
    else:
        try:
            import yaml
        except ImportError:
            parser.error("YAML input requires PyYAML; install the examples extra or use JSON")
        config = yaml.safe_load(data)
    env = EnvironmentEstimate(**config.get("initial_environment_estimate", {}))
    states = generate_layout(config, env)
    manifest = []
    for state in states:
        entry = asdict(state)
        for key in ("instrument", "guide_plan", "wind_reference"):
            encoded = entry.pop(key + "_json")
            entry[key] = json.loads(encoded) if encoded is not None else None
        manifest.append(entry)
    print(json.dumps({"id":config.get("id"), "installed":len(states),
                      "enabled":sum(s.enabled for s in states), "stations":manifest}, indent=2))


if __name__ == "__main__":
    main()
