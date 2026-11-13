"""Plot the 80/110 m site fixture at installation and after one 500 ms transport."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dpao.layout import EnvironmentEstimate, generate_layout


def draw():
    config = yaml.safe_load((ROOT / "configs/examples/upwind-sector.yaml").read_text())
    initial = EnvironmentEstimate(**config["initial_environment_estimate"])
    stations = generate_layout(config, initial)
    # The illustration is an explicit single, common, zenith NGS case. At
    # zenith the horizontal footprint is independent of launch/layer height.
    guide = config["sky"]["guide_stars"][0]
    assert guide["el_deg"] == 90 and all(s.guide_star_id == guide["id"] for s in stations)
    wind = initial.layer_winds_mps["high"]
    lead = 0.5
    fig, (site, layer) = plt.subplots(1, 2, figsize=(8.0, 4.0))
    fig.subplots_adjust(left=.08, right=.99, top=.86, bottom=.25, wspace=.16)
    for ax in (site, layer):
        ax.set(xlim=(-123, 66), ylim=(-76, 76), xlabel="East (m)", aspect="equal")
        ax.spines[["right", "top"]].set_visible(False)
        ax.tick_params(labelsize=8)
    site.set_ylabel("North (m)")
    layer.tick_params(labelleft=False)
    site.set_title("Fixed installation", loc="left", fontsize=12)
    layer.set_title("10 km layer, 500 ms ahead", loc="left", fontsize=12)
    base = config["site"]
    for key, colour in (("auxiliary_building", "#e2e7e8"), ("enclosure", "#b8c5ca")):
        site.add_patch(Circle((0,0), base[key]["diameter_m"]/2, fc=colour, ec="#899a9e", lw=.65))
    science_r = config["main_telescope"]["aperture_m"]/2
    for ax in (site,layer):
        ax.add_patch(Circle((0,0), science_r, fc="white", ec="#1e4450", lw=1.1))
    layer.text(0, 29, "Future science pupil", ha="center", fontsize=8)
    for s in stations:
        x,y,_ = s.position_enu_m
        site.plot(x,y,'o',ms=3.8, color="#17697b")
        suffix = s.sensor_id.split('/')
        site.annotate(suffix[0][0].upper()+suffix[1], (x,y), xytext=(4,2),
                      textcoords="offset points",fontsize=7.5,color="#16434e")
        p = (x + lead*wind[0], y + lead*wind[1])
        layer.plot([x,p[0]], [y,p[1]],color="#9caeb3",lw=.8)
        layer.add_patch(Circle((x,y),s.aperture_m/2,fc="#707a81",ec="none"))
        layer.add_patch(Circle(p,s.aperture_m/2,fc="#12677b",ec="none"))
        layer.plot(x,y,marker='x',ms=3,color="#707a81")
        layer.plot(*p,marker='o',ms=4,mfc="none",mec="#12677b",mew=.85)
    # This fixture has eastward reference flow. Its direction differs from the
    # northward ground wind used by any separate wake calculation.
    assert wind == (20.,0.) and initial.ground_wind_mps == (0.,10.)
    site.annotate("", (-35,65),(-86,65),arrowprops=dict(arrowstyle="->",color="#17697b",lw=1.4))
    site.text(-62,69,"Layer wind", fontsize=8,ha="center")
    layer.annotate("10 m travel",(-67,12),(-59,43),fontsize=8,
                   arrowprops=dict(arrowstyle="-",color="#617a81",lw=.6))
    markers=[Line2D([],[],ls='',marker='s',color='#b8c5ca',label='Enclosure'),
             Line2D([],[],ls='',marker='s',color='#e2e7e8',label='Building exclusion'),
             Line2D([],[],ls='',marker='x',color='#707a81',label='Measured patch'),
             Line2D([],[],ls='',marker='o',mfc='none',mec='#12677b',label='Transported patch')]
    fig.legend(handles=markers,loc="lower center",ncol=4,fontsize=8,frameon=False,
               bbox_to_anchor=(.52,.065),columnspacing=1.2,handletextpad=.3)
    fig.text(.5,.04,"I = inner ring, O = outer ring. Symbols locate the 0.5 m pupils; shaded site outlines are planning proxies.",
             ha="center",fontsize=8,color="#3a4e55")
    fig.savefig(ROOT/"docs/figures/fixed-sector-site.png",dpi=200,facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    draw()
