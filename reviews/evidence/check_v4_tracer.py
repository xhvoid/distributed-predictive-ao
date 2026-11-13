"""Independent compact-tilt injection through the P0 measurement operator."""
from pathlib import Path
import json
import math
import sys

import numpy as np
from scipy import sparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments"))
import fixed_sector_pilot as pilot


class Tracer:
    """x-directed tilt inside 0.27 m, C1 smooth taper to zero at 0.45 m."""
    def __init__(self, centre):
        self.centre = np.array(centre)

    def sample(self, xy, axis=None):
        delta = xy - self.centre
        radius = np.linalg.norm(delta, axis=1)
        t = np.clip((radius - 0.27) / 0.18, 0, 1)
        envelope = 1 - 3*t**2 + 2*t**3
        if axis is None:
            field = delta[:,0] * envelope
        else:
            derivative = (6*t**2 - 6*t) / 0.18
            unit = np.divide(delta[:,axis], radius, out=np.zeros_like(radius), where=radius>0)
            field = (envelope if axis == 0 else 0) + delta[:,0]*derivative*unit
        return sparse.csr_matrix((100*field)[:,None])


def check():
    cfg = json.loads((ROOT/"experiments/fixed_sector_pilot.json").read_text())
    layouts = pilot.configurations(cfg)
    station = layouts["narrow"][3]
    xy = station.position_enu_m[:2]
    tracer = Tracer(xy)
    main, helper = pilot.instrument(cfg,True), pilot.instrument(cfg,False)
    def rows(optics, centre):
        return pilot.sensor_rows(tracer,optics,centre,cfg).toarray().ravel()
    main_max = float(np.max(np.abs(rows(main,(0,0)))))
    control_max = {name:max(float(np.max(np.abs(rows(helper,s.position_enu_m[:2]))))
                            for s in layouts[name]) for name in ("in_pupil","ground_null")}
    signed = rows(helper,xy)[:2]
    speed = cfg["wind_north_mps"]
    r = cfg["main_aperture_m"]/2
    centre_entry_s = (-math.sqrt(r*r-xy[0]**2)-xy[1])/speed
    first_contact_s = (-math.sqrt((r+.45)**2-xy[0]**2)-xy[1])/speed
    z = np.array(xy) + [0,0.5*speed]
    offsets = np.array([[-.1,0],[.1,0]])
    target = tracer.sample(z+offsets-[0,0.5*speed]).toarray().ravel()
    assert main_max == 0 and all(x==0 for x in control_max.values())
    np.testing.assert_allclose(signed,[100,0],atol=1e-10)
    np.testing.assert_allclose(target,[-10,10],atol=1e-10)
    assert np.linalg.norm(xy)-.45>r and np.linalg.norm(z)+.45<r
    assert np.linalg.norm(np.array(xy)-[0,0.5*speed])-.45>r
    return {"scope":"Noise-free signed witness, raw atmospheric OPD. Independent of the Gaussian pilot prior.",
            "sensor_id":station.sensor_id,"helper_xy_m":xy,"centre_enters_pupil_after_s":centre_entry_s,
            "support_first_contact_s":first_contact_s,
            "target_xy_m_500ms":z.tolist(),"fresh_upwind_slopes_nm_per_m":signed.tolist(),
            "max_abs_main_history_slope_nm_per_m":main_max,"max_abs_control_slopes_nm_per_m":control_max,
            "target_opd_nm_at_east_offsets_minus_plus_0p1m":target.tolist(),
            "reverse_transport_target_absent":True}


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
