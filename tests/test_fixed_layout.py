from copy import deepcopy
from dataclasses import replace
from math import degrees, sqrt
from pathlib import Path
import unittest

from dpao.layout import EnvironmentEstimate, generate_layout, wind_from_to_enu
from dpao.measurement import SlopeFrame


def fixture(count=3, **placement):
    return {"auxiliary_array": {"placement": {"mode": "upwind_sector", "sector_width_deg": 60,
            "wind_reference": {"mode": "selected_layer", "layer_id": "upper"}, **placement},
            "mobility": {"mode": "fixed_for_run"}, "defaults": {"height_m": 3, "aperture_m": 0.5},
            "rings": [{"id": "r", "radius_m": 80, "telescope_count": count}]}}


def angles(nodes):
    return [round(degrees(s.azimuth_rad) % 360, 8) for s in nodes]


FLOW = EnvironmentEstimate({"upper": (20, 0), "lower": (-20, 0)}, (0, -10), "oracle")


class FixedLayoutTests(unittest.TestCase):
    def test_v3_canonical_config(self):
        import yaml
        root = Path(__file__).resolve().parents[1]
        c = yaml.safe_load((root/"configs/examples/multi-ring.yaml").read_text())
        nodes = generate_layout(c)
        self.assertEqual(len(nodes), 18)
        self.assertEqual(sum(s.enabled for s in nodes), 17)
        self.assertEqual(nodes[6].sensor_id, "middle/2")
        self.assertEqual(angles(nodes[6:7]), [140.0])
        self.assertEqual(nodes[6].aperture_m, 0.3)
        self.assertEqual(nodes[6].position_enu_m[2], 6)
        self.assertEqual(nodes[6].guide_star_id, "g1")
        self.assertEqual(nodes[6].instrument["wfs"]["lenslets_across"], 3)
        self.assertNotIn("target_pitch_m", nodes[6].instrument["wfs"])
        self.assertEqual(nodes[6].instrument["detector"]["quantum_efficiency"], 0.75)
        c["auxiliary_array"]["rings"].reverse()
        self.assertEqual({s.sensor_id: s.geometry_id for s in nodes},
                         {s.sensor_id: s.geometry_id for s in generate_layout(c)})

    def test_sector_example(self):
        import yaml
        root = Path(__file__).resolve().parents[1]
        c = yaml.safe_load((root/"configs/examples/upwind-sector.yaml").read_text())
        states = generate_layout(c, EnvironmentEstimate(**c["initial_environment_estimate"]))
        self.assertEqual(angles(states), [150.,170.,190.,210.,160.,180.,200.,220.])

    def test_direction_and_boundary_cases(self):
        c = fixture()
        self.assertEqual(angles(generate_layout(c, FLOW)), [150, 180, 210])
        c["auxiliary_array"]["placement"]["wind_reference"]["layer_id"] = "lower"
        self.assertEqual(angles(generate_layout(c, FLOW)), [330, 0, 30])
        self.assertEqual(generate_layout(fixture(0)), ())
        empty = {"auxiliary_array": {"rings": []}}
        self.assertEqual(generate_layout(empty), ())
        self.assertEqual(angles(generate_layout(fixture(1), FLOW)), [180])
        v = wind_from_to_enu(2, 90)
        self.assertAlmostEqual(v[0], -2)
        self.assertAlmostEqual(v[1], 0)
        v = wind_from_to_enu(2, 0)
        self.assertAlmostEqual(v[1], -2)
        self.assertEqual(angles(generate_layout(fixture(wind_reference={"mode":"ground_wind"}), FLOW)), [60,90,120])

    def test_calm_unknown_reference_and_future_mobility(self):
        c = fixture(wind_reference={"mode": "ground_wind", "calm_threshold_mps": 0.1})
        calm = EnvironmentEstimate({}, (0,-0.05))
        with self.assertRaisesRegex(ValueError, "calm"):
            generate_layout(c, calm)
        c["auxiliary_array"]["placement"]["wind_reference"]["fallback_upwind_azimuth_deg"] = 10.
        self.assertEqual(angles(generate_layout(c, calm)), [340,10,40])
        with self.assertRaisesRegex(ValueError, "no initial wind estimate"):
            generate_layout(fixture())
        for future in ("ideal_reposition", "move_settle_observe"):
            c["auxiliary_array"]["mobility"]["mode"] = future
            with self.assertRaisesRegex(ValueError, "fixed_for_run"):
                generate_layout(c, calm)

    def test_each_ring_resolves_its_initial_wind_once(self):
        c = fixture(2)
        rings = c["auxiliary_array"]["rings"]
        rings.append({**rings[0], "id":"next", "radius_m":100,
                      "placement":{"wind_reference":{"layer_id":"lower"}}})
        c["auxiliary_array"]["rings"][1]["overrides"] = [{"slot":0,"enabled":False}]
        winds = {"upper":[20,0], "lower":[-20,0]}
        env = EnvironmentEstimate(winds)
        states = generate_layout(c, env)
        winds["upper"][0] = -20
        self.assertEqual(angles(states), [150,210,330,30])
        self.assertEqual(env.layer_winds_mps["upper"], (20.,0.))
        self.assertFalse(states[2].enabled)
        self.assertEqual(angles(generate_layout(c, EnvironmentEstimate(winds)))[:2], [330,30])
        self.assertEqual(angles(states)[:2], [150,210])

    def test_custom_sector_and_uniform_ring(self):
        c = fixture(wind_reference={"mode":"manual","upwind_azimuth_deg":350})
        ring = c["auxiliary_array"]["rings"][0]
        ring.update({"spacing":"custom","relative_azimuths_deg":[-30,5,25],"angular_offset_deg":5})
        self.assertEqual(angles(generate_layout(c)), [325,0,20])
        ring["relative_azimuths_deg"][1] = 33
        with self.assertRaisesRegex(ValueError, "outside"):
            generate_layout(c)
        ring["relative_azimuths_deg"][1] = 5
        ring["overrides"] = [{"slot": 0, "azimuth_deg": 90}]
        with self.assertRaisesRegex(ValueError, "outside its configured sector"):
            generate_layout(c)
        ring.pop("overrides")
        for mode, expected in [("uniform_ring",[5,125,245]),("custom_ring",[330,10,30])]:
            c["auxiliary_array"]["placement"]={"mode":mode}
            ring.pop("spacing",None)
            ring.pop("relative_azimuths_deg",None)
            if mode=="custom_ring":
                ring["relative_azimuths_deg"]=[-35,5,25]
            self.assertEqual(angles(generate_layout(c)), expected)

    def test_cannot_repair_conflicts_or_install_disabled_pads_over_buildings(self):
        c = fixture(min_station_separation_m=60)
        frozen = deepcopy(c)
        with self.assertRaisesRegex(ValueError, "r/1 and r/0"):
            generate_layout(c,FLOW)
        self.assertEqual(c,frozen)
        c = fixture(1)
        ring = c["auxiliary_array"]["rings"][0]
        ring["enabled"] = False
        ring["pad_radius_m"] = 2
        c["site"] = {"enclosure":{"shape":"opaque_cylinder","diameter_m":155}, "pad_clearance_m":1}
        with self.assertRaisesRegex(ValueError, "r/0: conflicts with enclosure"):
            generate_layout(c,FLOW)

    def test_terrain_and_allowed_or_excluded_pads(self):
        c = fixture(1,wind_reference={"mode":"manual","upwind_azimuth_deg":0})
        c["site"] = {"terrain":{"kind":"plane","slope_enu_xy":[0.1,0],"origin_height_m":5},
                     "allowed_pads":[{"centre_enu_xy_m":[80,0],"radius_m":1}]}
        self.assertAlmostEqual(generate_layout(c)[0].position_enu_m[2], 16)
        c["auxiliary_array"]["rings"][0]["radius_m"]=82
        with self.assertRaisesRegex(ValueError, "outside allowed"):
            generate_layout(c)
        c["site"].pop("allowed_pads")
        c["site"]["forbidden_disks"] = [{"id":"terrain_exclusion","centre_enu_xy_m":[82,0],"radius_m":2}]
        with self.assertRaisesRegex(ValueError,"terrain_exclusion"):
            generate_layout(c)

    def test_initial_estimate_release_and_oracle_provenance(self):
        c = fixture(1)
        estimate = EnvironmentEstimate({"upper": (1,0)}, source="oracle", available_ns=10)
        with self.assertRaisesRegex(ValueError, "unavailable"):
            generate_layout(c, estimate)
        c["auxiliary_array"]["mobility"]["start_ns"] = 10
        node, = generate_layout(c, estimate)
        self.assertEqual((node.estimate_available_ns, node.installation_ns, node.environment_source),
                         (10,10,"oracle"))
        self.assertIn('"layer_id":"upper"',node.wind_reference_json)

    def test_inline_guide_overrides_catalogue_and_preserves_epoch_and_strength(self):
        c = fixture(1)
        c["sky"] = {"guide_stars":[{"id":"g0","az_deg":0,"el_deg":90,"magnitude_ab":10}]}
        c["auxiliary_array"]["defaults"]["guide_star_id"] = "g0"
        guide = {"id":"virtual","epoch":123,"az_deg":15,"el_deg":80,"magnitude_ab":9}
        c["auxiliary_array"]["rings"][0]["overrides"] = [{"slot":0,"guide_direction":guide}]
        node, = generate_layout(c,FLOW)
        self.assertEqual(node.guide_star_id, "virtual")
        self.assertIn('"epoch":123',node.guide_plan_json)
        guide.pop("epoch")
        with self.assertRaisesRegex(ValueError, "epoch"):
            generate_layout(c,FLOW)

    def test_offset_inheritance_and_provenance(self):
        conf = fixture(1, angular_offset_deg=17)
        ring = conf["auxiliary_array"]["rings"][0]
        self.assertEqual(angles(generate_layout(conf, FLOW)), [197])
        ring["placement"] = {"angular_offset_deg": 22}
        self.assertEqual(angles(generate_layout(conf, FLOW)), [202])
        ring["overrides"] = [{"slot": 0, "placement": {"angular_offset_deg": 35}}]
        node, = generate_layout(conf, FLOW)
        self.assertEqual(angles([node]), [215])
        faster = EnvironmentEstimate({"upper": (50,0)})
        self.assertNotEqual(node.wind_reference_json, generate_layout(conf, faster)[0].wind_reference_json)
        ring["angular_offset_deg"] = 42
        with self.assertRaisesRegex(ValueError, "conflicting"):
            generate_layout(conf, FLOW)

    def test_invalid_catalogue_and_instrument(self):
        conf = fixture(1)
        conf["sky"] = {"epoch":"t", "guide_stars":[{"id":"bad", "az_deg":0, "el_deg":123, "magnitude_ab":9}]}
        conf["auxiliary_array"]["defaults"]["guide_star_id"] = "bad"
        with self.assertRaisesRegex(ValueError, "elevation"):
            generate_layout(conf,FLOW)
        conf["sky"]["guide_stars"][0]["el_deg"] = 75
        conf["auxiliary_array"]["defaults"]["detector"] = {"quantum_efficiency": -1}
        with self.assertRaisesRegex(ValueError, "quantum_efficiency"):
            generate_layout(conf,FLOW)

    def test_malformed_inputs(self):
        c = fixture()
        ring = c["auxiliary_array"]["rings"][0]
        for count in [-2,1.5,True]:
            with self.subTest(count=count):
                with self.assertRaisesRegex(ValueError, "nonnegative integer"):
                    generate_layout(fixture(count), FLOW)
        ring["overrides"]=[{"slot":0}, {"slot":0}]
        with self.assertRaisesRegex(ValueError, "invalid override slot"):
            generate_layout(c,FLOW)
        for w in [0,360,float("nan")]:
            with self.assertRaises(ValueError):
                generate_layout(fixture(sector_width_deg=w), FLOW)


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.station = generate_layout(fixture(1),FLOW)[0]
        self.raw = [0.,99.]
        self.frame = SlopeFrame(self.station,1,3,4,"guide",(0.,0.,1.),"sh-v1",["x","y"],
                                self.raw,[True,False],"rad","noise-v1",["ok_x"],["bad_y"])

    def test_capture_is_immutable_and_missing_is_distinct_from_zero(self):
        self.raw[0]=99.
        changed = replace(self.station,position_enu_m=(999.,0.,0.))
        self.assertEqual(self.frame.station.position_enu_m, self.station.position_enu_m)
        self.assertNotEqual(changed.geometry_id,self.frame.station.geometry_id)
        self.assertEqual(self.frame.values,(0.,None))
        self.assertEqual(self.frame.available_rows(3), ())
        self.assertEqual(self.frame.available_rows(4), (("x",0.),))
        with self.assertRaisesRegex(ValueError,"future packet"):
            self.frame.operator_key(3)

    def test_causal_operator_cache_changes_with_age_pointing_noise_or_position(self):
        f = self.frame
        key = f.operator_key(4)
        self.assertNotEqual(key, f.operator_key(5))
        for changed in (replace(f, guide_direction_enu=(0,1/sqrt(2),1/sqrt(2))),
                        replace(f, noise_id="noise-v2"), replace(f,pupil_roll_rad=0.2),
                        replace(f,station=replace(self.station,aperture_m=0.8))):
            self.assertNotEqual(key, changed.operator_key(4))
        with self.assertRaises(ValueError):
            replace(f,valid=(True,True),values=(float("nan"),10))

    def test_issue_and_acquisition_times_and_valid_sky(self):
        with self.assertRaisesRegex(ValueError, "predates"):
            replace(self.frame, station=replace(self.station, installation_ns=100))
        for method in (self.frame.operator_key, self.frame.available_rows):
            with self.assertRaisesRegex(ValueError, "integer"):
                method(float("nan"))
        with self.assertRaisesRegex(ValueError, "above the horizon"):
            replace(self.frame, guide_direction_enu=(0,0,-1))

    def test_complete_outage_and_noncausal_packet(self):
        f = replace(self.frame,station=replace(self.station,enabled=False),
                    guide_id=None,guide_direction_enu=None,valid=(False,False),invalid_reasons=("disabled",))
        self.assertEqual(f.available_rows(20),())
        with self.assertRaises(ValueError):
            replace(f,invalid_reasons=())
        with self.assertRaises(ValueError):
            replace(self.frame,end_ns=5)


if __name__ == "__main__":
    unittest.main()
