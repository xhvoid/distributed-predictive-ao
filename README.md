# Distributed Upwind Wavefront Sensing for Predictive Adaptive Optics

Can auxiliary telescopes see an atmospheric disturbance before it enters the main pupil, and does that observation improve a forecast beyond what the main wavefront sensor (WFS) already provides? This repository studies the question first at **10, 50, 100, 250 and 500 ms** with Wiener/LMMSE prediction. A separate closed-loop study must establish the effect on delivered wavefront error (WFE), Strehl and the point-spread function (PSF).

## What the first comparison found

In an ideal single-layer simulation with a 39 m filled pupil, eight 0.5 m helpers and a fixed northbound wind, moving the same detectors from just inside the southern pupil edge to just outside it improved the **500 ms** forecast both over the whole pupil and over the newly entering region. Here 500 ms is a forecast lead under frozen translation, not a demonstrated useful horizon or a control latency. At the five tested leads both this arm and the main-only reference stay above the registered 0.05 skill threshold; a retrospective paired analysis puts even the lowest simultaneous lower bound above 0.61. Both horizons are therefore right-censored at 500 ms, and P0 cannot show a horizon extension. The result depends on prediction time: at 10 ms the same change worsened the whole-pupil score relative to the in-pupil control. That short-lead ordering depends on the coarse 8 × 8 main WFS (4.875 m lenslets). When the main sampling is refined to 16 × 16 or 32 × 32 (2.44 m and 1.22 m lenslets) with the P0 flux and centroid-noise law, the 10 ms whole-pupil ordering reverses, and the in-pupil arm's 500 ms whole-pupil gain over main-only falls from 3.87% to 0.37% and 0.12%. [Independent review v5](reviews/independent-v5-review.md) · [Adjudication](reviews/adjudication-v5.md) The near-edge stations are virtual and fall inside the ELT building envelope. The separate exterior ground-layer control has zero direct coverage at every tested lead.

| P0 arm, 500 ms | Used helpers | Whole-pupil RMSE (nm) | Incoming-region RMSE (nm) |
| --- | ---: | ---: | ---: |
| Main WFS only | 0 | 44.26 | 78.07 |
| Uniform ring, 65 m ground-layer null | 8 | 44.26 | 78.08 |
| Inside pupil, 18.5 m, 36° sector | 8 | 43.38 | 76.96 |
| Uniform ring, 20.2 m | 8 | 42.82 | 73.75 |
| Upwind sector, 20.2 m, 36° | 8 | 41.45 | 69.85 |
| Upwind sector, 20.2 m, 110° | 8 | 40.89 | 67.73 |
| Two upwind sectors, 20.2 and 23.6 m | 8 | 40.93 | 67.55 |

The narrow outer sector reduced mean squared error relative to the equally illuminated **in-pupil** sector by **8.69% over the whole pupil** and **17.61% on its incoming region**. The respective paired, pointwise 95% intervals were 7.29–10.06% and 15.22–19.99%, across 256 independent synthetic realizations. Because the prior is known, the population values can also be computed: 8.09% and 16.18% with the pilot's spatial scoring rule, and 8.07% and 16.18% with refined spatial integration. Both lie inside the pointwise intervals. The in-pupil sector is not a neutral control: its helpers also resolve structure that the coarse main WFS misses. Each nonempty arm used the same four 1 ms exposure windows and 12,800 expected detected helper electrons per issue. The incoming score uses the geometric entrance crescent traced from the physical main aperture, with piston removed over the whole pupil. A different diagnostic includes holes from rejected main lenslets, which can change the short-lead ranking. At the same radius, narrow versus uniform reduced 500 ms whole and incoming MSE by 6.29% and 10.29%. In a signed tracer check, the disturbance first touched the southern pupil edge after 25.03 ms and its centre entered after 70.07 ms. [Tracer evidence](reviews/evidence/v4-tracer.json) The experiment uses a known Gaussian spline prior, frozen translation, idealized centroid noise and the donor’s SH lenslet geometry. It measures offline OPD forecast error. Physical von Kármán turbulence, a calibrated DM target, site losses and the operational loop belong to L01 and later stages. [All leads, paired contrasts and assumptions](experiments/fixed_sector_results.json) · [Experiment configuration](experiments/fixed_sector_pilot.json)

![Fixed-sector commissioning geometry and forecast comparisons](docs/figures/fixed-sector-pilot.png)

## What the same-geometry signal switch found

At the same eight narrow-sector stations, 1,024 paired episodes kept the guides, ordinary slope measurements, photons, detector noise and injected truth fixed. The only measurement change allowed the helpers to sense eight incoming compact tilts. At 500 ms the incoming disturbances’ own MSE fell by 79.61%. For the summed science wavefront, the physical-entry RMSE was 79.63 nm with main data alone, 71.59 nm when helpers measured the background alone, and 72.96 nm when helpers sensed both signals. Their mixed slopes made the background harder to estimate. At 500 ms, enabling the helper response to the registered marks increased physical-entry error by 197.72 nm² (paired difference −197.72 nm², simultaneous 95% interval −246.54 to −148.90).

Read this as a property of the chosen injection, not as a measure of how much directly sensed incoming air contributes to a forecast. The blind arm is an oracle instrument: it receives the helper slopes with the injected part removed, which no real sensor can do, so blind and visible are not information-nested. At 10 ms no patch has reached the scored pupil; the marks then act as independent measurement contamination, and theory says the population contrast cannot be positive. Once marks enter the target, the sign has to be computed and depends on the injection amplitude: on the physical entry region at 100 ms it turns positive between 100 and 200 nm/m. The negative intervals in all 15 cells hold for the registered 100 nm/m injection; they do not show robustness across injections. At 500 ms the injected field holds about 0.14% of the main-only entry-region error, and its recovery equals about 0.75% of the main-to-visible gain. Attribution to naturally occurring incoming turbulence remains open, and this experiment cannot apportion the earlier geometry gain, which concerns a different population. [Measurements, intervals and error decomposition](docs/p0-inflow-intervention.md) · [Independent review v5, finding F3](reviews/independent-v5-review.md) · [Adjudication](reviews/adjudication-v5.md) · [Printable experiment report](output/pdf/p0-inflow-intervention.pdf)

## What can be seen from an exterior site

For an aligned ground-layer helper at 65 m from the centre of a 39 m pupil, first contact requires 65 − 19.5 − 0.25 = 45.25 m of transport. At 10 m/s that takes **4.525 s**. With 3 s of history and a 500 ms lead the patch still misses by **10.25 m**. L01 retains this null. At 10 km, pointing 4 mrad inward shifts an auxiliary footprint by 40 m. In ideal L01 the steered eight-station history directly covers an additional **1.046% of the whole future pupil** at 500 ms, equivalent to **3.239% of its newly entering region**. These are geometric area fractions. The measured P0 errors above come from a different single-ground-layer experiment. [L01 independent geometry checks](reviews/evidence/results-v3.json) · [Multiple-aperture geometry](https://arxiv.org/pdf/astro-ph/9912181#page=24)

The illustration below uses a different site fixture, with two fixed sectors at 80 and 110 m and all guides at zenith. The 20 m/s high-layer wind translates each footprint by 10 m in 500 ms. Even though all eight pads lie upwind, their **fresh** patches miss the science pupil at that lead. Other guide directions and older samples require their own per-layer ray and transport calculation. [Sector configuration](configs/examples/upwind-sector.yaml) · [ESO enclosure dimensions](https://elt.eso.org/telescope/dome/)

![Station positions around the exclusion envelope and their transported footprints at a common zenith guide](docs/figures/fixed-sector-site.png)

## Configuration and measurement ownership

- **Geometry.** Set the main aperture, pupil mask and sampling, WFS, DM and science wavelength. Scale presets in the design include 8.2, 12 and 39 m. Each entry in the ring list specifies its radius, number of stations, height, default aperture and overrides. Each station can have its own WFS, detector, exposure and guide. Ring count and atmospheric layer count are independent. The [original three-ring fixture](configs/examples/multi-ring.yaml) has 18 installed stations, 17 enabled and a separate [visibility map](docs/figures/multi-ring-visibility.png).
- **Placement.** Choose uniform_ring, custom_ring or upwind_sector. A sector resolves from a manual upwind azimuth, the estimated wind of one named layer or an explicitly selected ground wind. Meteorological bearings specify where wind comes from. ENU velocities point where air travels. All final positions must pass pad, minimum-separation and site checks. [ECMWF wind convention](https://confluence.ecmwf.int/pages/viewpage.action?pageId=133262398)
- **Mobility and history.** The executable policy is fixed_for_run. A later wind change moves turbulence while the pads stay where they were installed. An immutable exposure record carries its acquisition position, pointing, time interval, release, calibration, row mask, noise identity and status. Missing rows drop out of the predictor. A future positioning policy can publish a new state without reinterpreting older samples. [Layout resolver](src/dpao/layout.py) · [Measurement interface](src/dpao/measurement.py)
- **Main AO.** The main WFS continues measuring residuals and the existing controller drives the calibrated main DM. A helper change updates its own registration and affected forecast operators. A changed main pupil, WFS sampling or DM invalidates the corresponding main calibration. Closed-loop arms share atmospheric truth, noise-generation rules and main hardware; each arm acquires its own residual telemetry. [Calibration and timing specification](docs/distributed-predictive-ao-architecture.md)

## Reproduce and extend the experiment

The core resolver accepts Python mappings. From the repository root, its YAML example uses PyYAML. The pilot fixes zenith guides, a shared instrument definition, synchronous exposure history and ideal mount pointing. Configurations that need other guide or sensor responses require the physical forward model. The forecast runner also requires NumPy, SciPy and the native donor source at commit 556c3273cc5206e9759ad4b43a2f068912163da2. Set the checkout path for your installation. Write a replay to a separate output and compare it with the published result. [Pinned AO source](https://github.com/xhvoid/Shack-Hartmann-AO-Simulation/tree/556c3273cc5206e9759ad4b43a2f068912163da2)

~~~sh
PYTHONPATH=src python3 -m dpao.layout configs/examples/upwind-sector.yaml
PYTHONPATH=src python3 -m unittest discover -s tests
ao_donor=/path/to/Shack-Hartmann-AO-Simulation
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  PYTHONPATH="$ao_donor/src:src" "$ao_donor/.venv/bin/python" \
  experiments/fixed_sector_pilot.py --output /tmp/fixed-sector-replay.json
~~~

The next experiment uses the physical multilayer phase screens, paired main-only and distributed Wiener predictors, an incoming-region tracer and a same-photon in-pupil control. Sector width, radius, wind-reference error and guide pointing can change the ranking. Later phases introduce measured decorrelation, nonideal guides, dome obscuration and wake, then actual application-time predictive control and a matched neural comparator.

| Document | Scope |
| --- | --- |
| [P0 same-geometry inflow intervention](docs/p0-inflow-intervention.md) · [PDF](output/pdf/p0-inflow-intervention.pdf) | All five leads, three scoring regions and the signed contribution of the injected signal. |
| [Technical development specification](docs/distributed-predictive-ao-architecture.md) · [PDF](output/pdf/distributed-predictive-ao-architecture.pdf) | Model definitions and references, interfaces, donor reuse and qualification gates. |
| [Simulation roadmap](docs/simulation-roadmap.md) · [PDF](output/pdf/simulation-roadmap.pdf) | Registered controls, scoring masks, fair budgets, phase sequence and science endpoints. |
| [Array and site literature index](research/array-site-literature-index.md) · [PDF](output/pdf/array-site-literature-index.pdf) | Evidence for spatial transport, covariance, seeing, calibration, site constraints and fixed-sector interpretation. |
| [Weather and ocean analogues](research/distributed-sensing-weather-ocean.md) · [PDF](output/pdf/distributed-sensing-weather-ocean.pdf) | Measured forecast gains, reversals and implications for the control experiment. |
| [First independent review](reviews/independent-v3-review.md) · [Second independent review](reviews/independent-v4-review.md) | Findings, evidence and limits of each reviewed revision. |

[Printable project overview](output/pdf/project-overview.pdf)
