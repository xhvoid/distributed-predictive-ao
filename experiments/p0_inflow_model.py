"""Observation-level intervention for the fixed P0 narrow sector.

All designs use OPD in nm, positions in m and OPD gradients in nm/m.
The main WFS, background response, time samples and noise are shared. The
two array arms have separate population Wiener fits to their actual likelihood.
"""
from dataclasses import dataclass
from hashlib import sha256
import json

import numpy as np
from scipy import sparse
from scipy.linalg import cho_solve, cholesky, solve_triangular

import fixed_sector_pilot as pilot


class InflowMarks:
    """Compact local tilts, with independent unit-normal east/north coefficients."""

    def __init__(self, centres_m, rms_gradient_nm_per_m, core_radius_m, support_radius_m, active_slots):
        self.centres_m = np.asarray(centres_m, dtype=float)
        self.gradient = float(rms_gradient_nm_per_m)
        if not np.isfinite(self.gradient) or self.gradient < 0:
            raise ValueError("RMS tilt coefficient must be finite and nonnegative")
        if not 0 <= core_radius_m < support_radius_m or not np.isfinite(support_radius_m):
            raise ValueError("support radius must be finite and larger than the nonnegative core radius")
        self.core_radius_m = float(core_radius_m)
        self.support_radius_m = float(support_radius_m)
        self.active_slots = tuple(range(len(centres_m))) if active_slots is None else tuple(active_slots)
        if len(set(self.active_slots)) != len(self.active_slots) or any(
                type(slot) is not int or not 0 <= slot < len(centres_m) for slot in self.active_slots):
            raise ValueError("active mark slots must be unique valid station indices")
        self.size = 2 * len(self.centres_m)

    def sample(self, xy, axis=None):
        """OPD, or its derivative along axis, for each unit-amplitude mark."""
        if axis not in (None, 0, 1):
            raise ValueError("derivative axis must be east (0) or north (1)")
        xy = np.asarray(xy)
        row_parts, col_parts, value_parts = [], [], []
        width = self.support_radius_m - self.core_radius_m
        for station_index in self.active_slots:
            centre = self.centres_m[station_index]
            delta = xy - centre
            radii = np.hypot(delta[:, 0], delta[:, 1])
            inside = np.flatnonzero(radii < self.support_radius_m)
            if not len(inside):
                continue
            delta = delta[inside]
            radii = radii[inside]
            t = np.clip((radii - self.core_radius_m) / width, 0, 1)
            taper = 1 - 3*t**2 + 2*t**3
            if axis is None:
                columns = delta * taper[:, None]
            else:
                radial_component = np.divide(delta[:, axis], radii,
                                             out=np.zeros_like(radii), where=radii > 0)
                taper_grad = (6*t**2 - 6*t) * radial_component / width
                columns = delta * taper_grad[:, None]
                columns[:, axis] += taper
            row_parts.append(np.repeat(inside, 2))
            col_parts.append(np.tile([2*station_index, 2*station_index+1], len(inside)))
            value_parts.append((self.gradient * columns).ravel())
        if not row_parts:
            return sparse.csr_matrix((len(xy), self.size))
        result = sparse.csr_matrix((np.concatenate(value_parts),
                                    (np.concatenate(row_parts), np.concatenate(col_parts))),
                                   shape=(len(xy), self.size))
        result.eliminate_zeros()
        return result


def _digest(array):
    return sha256(np.ascontiguousarray(array, dtype="<f8").tobytes()).hexdigest()


@dataclass
class PairedDraws:
    errors: dict
    telemetry: dict


class InflowModel:
    """Population-Gaussian model with one real measurement history per issue."""

    def __init__(self, profile, rms_gradient_nm_per_m, core_radius_m, support_radius_m, active_slots):
        self.profile = profile
        stations = pilot.configurations(profile)["narrow"]
        if len(stations) != 8 or not all(station.enabled for station in stations):
            raise ValueError("intervention uses the frozen P0 eight-station narrow layout")
        if any(station.guide_star_id != "zenith" or station.guide_plan_json is not None
               or station.instrument or station.position_enu_m[2] != 0
               or station.aperture_m != profile["helper_aperture_m"] for station in stations):
            raise ValueError("P0 requires its published homogeneous zenith helper configuration")
        self.stations = stations
        self.centres_m = np.array([station.position_enu_m[:2] for station in stations])
        self.background = pilot.FrozenBasis(profile["spline_components"], profile["basis_extent_m"])
        self.marks = InflowMarks(self.centres_m, rms_gradient_nm_per_m, core_radius_m, support_radius_m, active_slots)
        self.n_coefficients = self.background.size + self.marks.size
        self.speed = profile["wind_north_mps"]
        main_r = profile["main_aperture_m"]/2
        if (self.speed <= 0 or np.any(self.centres_m[:, 1] >= 0)
                or np.min(np.linalg.norm(self.centres_m, axis=1)) - self.marks.support_radius_m <= main_r):
            raise ValueError("all issue-time supports must be strictly outside and upstream of the pupil")
        main_optics = pilot.instrument(profile, True)
        helper_optics = pilot.instrument(profile, False)
        self.optics_hashes = {"main": main_optics[3], "helpers": helper_optics[3]}
        main_H = pilot.sensor_rows(self.background, main_optics, [0, 0], profile)
        main_J = pilot.sensor_rows(self.marks, main_optics, [0, 0], profile)
        if main_J.nnz and np.any(main_J.data):
            raise ValueError("the main history already measures the injected perturbation")
        H_rows, J_rows = [main_H], [main_J]
        n_ages = len(profile["exposure_end_ages_s"])
        sigma = [np.tile(main_optics[2], n_ages)]
        serials = {f"{ring['id']}/{idx}": serial for ring in profile["layouts"]["narrow"]
                   for idx, serial in enumerate(ring["detector_serials"])}
        self.serials = [serials[s.sensor_id] for s in stations]
        if len(set(self.serials)) != len(stations):
            raise ValueError("each fixed station requires a distinct physical detector")
        keys = []
        self.helper_rows = []
        self.fresh_responses = []
        for i, station in enumerate(stations):
            H = pilot.sensor_rows(self.background, helper_optics, self.centres_m[i], profile)
            J = pilot.sensor_rows(self.marks, helper_optics, self.centres_m[i], profile)
            selected, frame_keys = pilot.packet_rows(profile, station, helper_optics, np.zeros((H.shape[0], 1)))
            if selected != list(range(H.shape[0])):
                raise ValueError("this P0 intervention requires the registered complete exposure history")
            fresh = profile["exposure_end_ages_s"].index(0)
            rows_per_frame = len(helper_optics[2])
            fresh_block = J.toarray()[fresh*rows_per_frame:(fresh+1)*rows_per_frame]
            witness = np.zeros((2, self.marks.size))
            if i in self.marks.active_slots:
                witness[:, 2*i:2*i+2] = self.marks.gradient * np.eye(2)
            if self.marks.core_radius_m >= station.aperture_m/2 + self.speed*profile["exposure_s"]:
                np.testing.assert_allclose(fresh_block, witness, rtol=1e-12, atol=1e-12)
            self.fresh_responses.append(fresh_block[:, 2*i:2*i+2].tolist())
            self.helper_rows.append(len(selected))
            H_rows.append(H[selected])
            J_rows.append(J[selected])
            sigma.append(np.tile(helper_optics[2], n_ages)[selected])
            keys.extend(frame_keys)
        self.packet_hash = sha256(json.dumps(keys).encode()).hexdigest()
        self.H = sparse.vstack(H_rows, format="csr")
        self.J = sparse.vstack(J_rows, format="csr")
        self.sigma = np.concatenate(sigma)
        self.main_rows = main_H.shape[0]
        zeros = sparse.csr_matrix(self.J.shape)
        self.operators = {
            "main": sparse.hstack((main_H, main_J), format="csr"),
            "off": sparse.hstack((self.H, zeros), format="csr"),
            "on": sparse.hstack((self.H, self.J), format="csr"),
        }
        self.cholesky = {}
        for name, operator in self.operators.items():
            covariance = (operator @ operator.T).toarray()
            covariance.flat[::len(covariance)+1] += self.sigma[:len(covariance)]**2
            self.cholesky[name] = cholesky(covariance, lower=True)

    def target(self, xy, lead_s):
        issue_xy = np.asarray(xy) - [0, self.speed * lead_s]
        return sparse.hstack((self.background.sample(issue_xy), self.marks.sample(issue_xy)), format="csr")

    def population_gain_factors(self):
        """Off minus on coefficient posterior covariance = plus plus^T − minus minus^T.

        Conditional on the marks, the background sees the off-arm likelihood.
        On-arm posterior marks have covariance S=(I+J^T C_off^-1 J)^-1;
        conditional background-mean sensitivity to marks is -K_off J.
        """
        J = self.J.toarray()
        Cinv_J = cho_solve((self.cholesky["off"], True), J)
        info = np.eye(self.marks.size) + J.T @ Cinv_J
        # If info=L L^T then S=L^-T L^-1.
        inverse_L = solve_triangular(cholesky(info, lower=True), np.eye(self.marks.size), lower=True)
        plus = np.vstack((np.zeros((self.background.size, self.marks.size)), np.eye(self.marks.size)))
        minus = np.vstack((-self.H.T @ Cinv_J, np.eye(self.marks.size))) @ inverse_L.T
        return plus, minus

    def draw(self, n_episodes, seeds):
        """Independent episode columns with identical noise and truth within each pair."""
        if type(n_episodes) is not int or n_episodes < 1:
            raise ValueError("episode count must be a positive integer")
        if set(seeds) != {"background", "injection", "main_noise", "helper_noise"}:
            raise ValueError("specify background, injection, main_noise and helper_noise seeds")
        if len(set(seeds.values())) != len(seeds):
            raise ValueError("independent physical sources require separate random streams")
        background = np.random.default_rng(seeds["background"]).normal(size=(self.background.size, n_episodes))
        marks = np.random.default_rng(seeds["injection"]).normal(size=(self.marks.size, n_episodes))
        truth = np.vstack((background, marks))
        noises = [np.random.default_rng(seeds["main_noise"]).normal(size=(self.main_rows, n_episodes))]
        for serial, nrows in zip(self.serials, self.helper_rows):
            rng = np.random.default_rng([seeds["helper_noise"], serial])
            noises.append(rng.normal(size=(nrows, n_episodes)))
        noise = np.vstack(noises) * self.sigma[:, None]
        off = self.H @ background + noise
        injected_reading = self.J @ marks
        on = off + injected_reading
        main = off[:self.main_rows]
        np.testing.assert_array_equal(main, on[:self.main_rows])
        signal_discrepancy = np.max(np.abs((on - off) - injected_reading))
        np.testing.assert_allclose(on - off, injected_reading, rtol=1e-12, atol=1e-12)
        errors = {}
        for name, observed in (("main", main), ("off", off), ("on", on)):
            dual = cho_solve((self.cholesky[name], True), observed)
            errors[name] = truth - self.operators[name].T @ dual
        return PairedDraws(errors, {
            "truth_sha256_le_f64": _digest(truth),
            "main_telemetry_sha256_le_f64": _digest(main),
            "shared_noise_sha256_le_f64": _digest(noise),
            "helper_signal_difference_sha256_le_f64": _digest(injected_reading[self.main_rows:]),
            "max_abs_summed_signal_difference_roundoff_nm_per_m": float(signal_discrepancy),
        })

    def describe(self):
        profile = self.profile
        J = self.J.toarray()
        n_ages = len(profile["exposure_end_ages_s"])
        by_age = J[self.main_rows:].reshape(len(self.stations), n_ages, 2, self.marks.size)
        return {
            "detector_serial_by_station": dict(zip([s.sensor_id for s in self.stations], self.serials)),
            "station_centres_enu_xy_m": self.centres_m.tolist(),
            "main_rows_in_history": self.main_rows,
            "helper_rows_in_history": self.J.shape[0] - self.main_rows,
            "background_coefficients": self.background.size,
            "injection_gradient_core_rms_nm_per_m_per_axis": self.marks.gradient,
            "injection_core_radius_m": self.marks.core_radius_m,
            "injection_support_radius_m": self.marks.support_radius_m,
            "active_mark_slots": list(self.marks.active_slots),
            "independent_injection_coefficients": self.marks.size,
            "main_injection_response_max_abs_nm_per_m": float(np.max(np.abs(J[:self.main_rows]))),
            "helper_injection_row_norm_max_by_exposure_end_age_s": {
                str(age): float(np.max(np.linalg.norm(by_age[:, i], axis=-1)))
                for i, age in enumerate(profile["exposure_end_ages_s"])},
            "fresh_helper_response_per_unit_tilt_nm_per_m": self.fresh_responses,
            "expected_helper_electrons_per_issue": len(self.stations) * n_ages * profile["helper_detected_electrons_per_exposure"],
            "geometry_hashes": self.optics_hashes,
            "helper_packet_operator_keys_sha256": self.packet_hash,
        }


def build_model(profile, rms_gradient_nm_per_m=100., core_radius_m=0.27, support_radius_m=0.45,
                active_slots=None):
    return InflowModel(profile, rms_gradient_nm_per_m, core_radius_m, support_radius_m, active_slots)
