"""Immutable acquisition geometry, release times and row validity for helper telemetry."""

from dataclasses import dataclass
from math import isclose, isfinite, sqrt

from .layout import TelescopeState


@dataclass(frozen=True)
class SlopeFrame:
    station: TelescopeState
    start_ns: int
    end_ns: int
    available_ns: int
    guide_id: str | None
    guide_direction_enu: tuple | None
    calibration_id: str
    row_ids: tuple
    values: tuple
    valid: tuple
    unit: str
    noise_id: str
    quality_flags: tuple = ()
    invalid_reasons: tuple = ()
    pupil_roll_rad: float = 0.

    def __post_init__(self):
        times = (self.start_ns, self.end_ns, self.available_ns)
        if any(type(t) is not int for t in times) or not self.start_ns < self.end_ns <= self.available_ns:
            raise ValueError("require integer exposure start < end <= release")
        if not isinstance(self.station, TelescopeState):
            raise ValueError("measurement requires its acquisition TelescopeState")
        if self.start_ns < self.station.installation_ns:
            raise ValueError("exposure predates station installation")
        for field in ("row_ids", "values", "valid", "quality_flags", "invalid_reasons"):
            object.__setattr__(self, field, tuple(getattr(self, field)))
        if len(self.row_ids) != len(self.valid) or len(self.valid) != len(self.values):
            raise ValueError("row ids, slopes and validity must be aligned")
        if len(set(self.row_ids)) != len(self.row_ids) or any(not isinstance(k, str) or not k for k in self.row_ids):
            raise ValueError("row ids must be unique nonempty labels")
        if any(type(v) is not bool for v in self.valid):
            raise ValueError("valid is a boolean row mask")
        if not all(isinstance(s, str) and s for s in (self.calibration_id, self.unit, self.noise_id)):
            raise ValueError("define row calibration, units and noise model")
        if not self.station.enabled and any(self.valid):
            raise ValueError("disabled station cannot supply valid rows")
        if (not all(self.valid) or not self.valid) and not self.invalid_reasons:
            raise ValueError("record the cause of rejected or missing rows")
        if any(not isinstance(s, str) or not s for s in self.quality_flags + self.invalid_reasons):
            raise ValueError("quality and rejection reasons must be nonempty labels")
        if any(self.valid) and (not self.guide_id or self.guide_direction_enu is None):
            raise ValueError("valid rows require an identified acquisition direction")
        if self.guide_direction_enu is not None:
            ray = tuple(float(v) for v in self.guide_direction_enu)
            if len(ray) != 3 or not isclose(sqrt(sum(v*v for v in ray)), 1., abs_tol=1e-9):
                raise ValueError("guide direction must be an ENU unit vector")
            if any(self.valid) and ray[2] <= 0:
                raise ValueError("valid guide slopes require a direction above the horizon")
            object.__setattr__(self, "guide_direction_enu", ray)
        if not isfinite(self.pupil_roll_rad):
            raise ValueError("pupil roll must be finite")
        clean = tuple(float(x) if ok else None for x, ok in zip(self.values, self.valid))
        if any(ok and not isfinite(x) for x, ok in zip(clean, self.valid)):
            raise ValueError("valid slope values must be finite")
        object.__setattr__(self, "values", clean)

    def available_rows(self, issue_ns):
        """Return only acquired, released, valid (row_id, value) pairs."""
        if type(issue_ns) is not int:
            raise ValueError("issue_ns must be an integer")
        if self.available_ns > issue_ns:
            return ()
        return tuple((k, v) for k, v, ok in zip(self.row_ids, self.values, self.valid) if ok)

    def operator_key(self, issue_ns):
        """Exposure-specific contribution to a joint model/cache key.

        Callers also key the target time/basis, main configuration, atmospheric
        prior, actual release/selection policy and estimator version.
        """
        if type(issue_ns) is not int:
            raise ValueError("issue_ns must be an integer")
        if self.available_ns > issue_ns:
            raise ValueError("future packet unavailable at requested issue time")
        return (self.station.geometry_id, self.guide_id, self.guide_direction_enu,
                self.pupil_roll_rad, self.calibration_id, self.noise_id, self.unit,
                self.row_ids, self.valid, self.start_ns-issue_ns, self.end_ns-issue_ns,
                self.available_ns-issue_ns, self.quality_flags, self.invalid_reasons)
