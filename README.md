# Distributed Predictive AO

Could a small telescope upwind of an observatory see a disturbance early enough to help the main telescope correct it? The idea is appealing. By the time the wind carries the disturbance into the main pupil, the adaptive optics (AO) system could have a correction ready.

The difficulty is the travel time. In the 39 m example below, a measurement of the incoming air can already be **more than 4 seconds old** when we use it to predict **3 milliseconds ahead**.

This repository tests how much those measurements add to a forecast made from the main wavefront sensor (WFS) alone. **At 3 and 10 ms, the two exterior layouts reduced whole-pupil mean squared error by less than 0.002%** in the two models based on Gemini South telemetry. On this evidence, I would set aside the proposed array for direct wavefront prediction. Whether auxiliary sensors could help estimate the wind and the evolution of turbulence remains open.

## Why the distance matters

Consider a 39 m telescope and eight 0.5 m auxiliary telescopes, or *helpers*, on a sector 65 m from its centre. For a ground layer moving straight from a helper towards the main telescope at 10 m/s, the shortest path between the edges of the two apertures is 45.25 m. The crossing takes 4.525 s.

The turbulence changes as it travels. Meanwhile, the main WFS keeps observing the wavefront across the pupil. Much of what the main telescope will see a few milliseconds later is already in its own measurements.

The simulation compares two linear minimum mean square error (LMMSE) predictors. Both have the same main WFS history and know the wind and turbulence statistics. One also receives the helper measurements. We remove the spatial mean (piston) from the optical path difference (OPD) across the pupil. The gain tells us what fraction of the main-only mean squared error (MSE) the helpers remove.

## What changes when the turbulence evolves?

The table shows the **whole-pupil MSE reduction** for the 39 m telescope with 48 lenslets across the main pupil. Each helper measures two average slopes. These runs use a single ground layer and the same 65 m layout throughout.

| Turbulence model | 3 ms | 10 ms | 500 ms |
| --- | ---: | ---: | ---: |
| Perfectly frozen flow | 0.118% | 0.091% | 29.90% |
| Scale-dependent decay, lifetimes multiplied by four | 0.00029% | 0.00020% | 1.49% |
| Scale-dependent decay calibrated to GeMS | 0.000011% | 0.0000066% | 0.041% |

Under frozen flow, the wind translates an unchanged pattern. Old measurements can still be useful half a second into the forecast. Once the pattern evolves, the apparent advantage largely disappears. In the last row, the helpers bring the 500 ms forecast error from **959.25 to 959.05 nm RMS**.

A second example uses an 8 m telescope with 0.5 m main subapertures and a line of helpers 16 m upwind of the centre. With the same scale-dependent decay, the gain reaches **6.07% at 500 ms** but only **0.0016% at 10 ms**. Even with the helpers, the 500 ms forecast still has an RMS error of 827 nm.

[Experiment and assumptions](reviews/evidence/decisive-test/README.md) · [39 m results at finer sampling](reviews/evidence/decisive-test/decisive_test_fine.json) · [8 m and other 39 m results](reviews/evidence/decisive-test/decisive_test.json)

### How far the observations take us

[Guesalaga et al. (2014), §4.5 and Fig. 16](https://arxiv.org/pdf/1402.6934#page=17) tracked peaks in the cross-correlation of WFS slopes from GeMS at Gemini South. At about 10 m/s, roughly half the original peak energy remained after 250 ms.

The [model](reviews/evidence/decisive-test/decisive_test.py) uses that observation in two ways. One assigns a common exponential decay rate to all spatial frequencies. The other matches the half-correlation time of a 0.5 m aperture's average tilt and lets larger structures live longer. The fourfold increase in the table is a separate sensitivity test. How much correlation survives a 45 m crossing is an extrapolation in all three cases.

These are offline forecasts. The study has yet to measure the gain in modes a deformable mirror can correct, the residual wavefront error in closed loop, or the effect on a science image.

## Why the first experiment looked more promising

The [pilot](experiments/fixed_sector_results.json) placed the helpers just outside the pupil, **20.2 m from the centre**, inside the footprint of the [ELT enclosure](https://elt.eso.org/telescope/dome/). It used a frozen synthetic layer and an 8 × 8 main WFS. At 500 ms, moving the same eight helpers from just inside the pupil to the upwind sector outside it reduced MSE by 8.69% across the pupil and 17.61% in the newly entering region.

The pilot compared two placements of the same sensors. The table above asks how much an exterior array adds to the main WFS alone. The pilot also left both predictors above the chosen skill threshold at its longest lead, so it could not establish how much further ahead either could predict.

![Pilot layouts and forecast errors for the virtual near-edge stations](docs/figures/fixed-sector-pilot.png)

The [ten-layer study](reviews/evidence/coherence-scaling/README.md) tested a different atmosphere and a 500 ms lead. Even with frozen flow and aligned winds, the 65 m sector reduced error variance in the newly entering region by only 3.61% with a common guide star. In separate tests, an incorrect wind estimate sometimes made the forecast worse.

## Next steps

Can we shorten the distance turbulence has to travel by changing where each helper looks? In the three proposed designs below, each helper would generate its own laser guide star (LGS) and measure the returning wavefront.

| Design | How it works | What to test |
| --- | --- | --- |
| C · Vertical Rayleigh | Each station points a 532 nm laser straight up. | When does a vertical beam sample low-altitude turbulence just before it enters the science beam? |
| D · Steerable Rayleigh | Each station steers its beam and selects the return altitude by timing the detector gate. | Can several range gates help distinguish low and intermediate layers? |
| F · Steerable sodium | Each telescope launches a 589 nm laser from the centre of its aperture and tracks its own beacon near 90 km. | How much do measurements of higher layers improve the forecast? |

The first comparison will measure the gain over the main WFS alone at 3 and 10 ms, excluding absolute tip and tilt from the laser measurements. A separate test will ask whether the helpers improve predictions by refining estimates of wind and turbulence decay.

## Explore the repository

| Where to start | What you will find |
| --- | --- |
| [Array layouts](src/dpao/layout.py) and [measurement records](src/dpao/measurement.py) | Fixed rings and sectors, guide directions, exposure times and which measurements are available when a forecast is issued. |
| [Inflow experiment](docs/p0-inflow-intervention.md) and [independent review](reviews/independent-v5-conclusion.md) | Why recovering an injected disturbance can still leave a larger error in the total wavefront. |
| [Architecture](docs/distributed-predictive-ao-architecture.md) and [roadmap](docs/simulation-roadmap.md) | The original design, including the proposed closed-loop experiments. Some stages remain unimplemented. |
| [Site and optics references](research/array-site-literature-index.md) | The helper telescope proposal by [Cunningham et al. (2012), §3.3](https://arxiv.org/pdf/1207.4892#page=4), enclosure geometry and related work. |

### Run the layout example

From the repository root, use Python 3.10 or later with PyYAML installed.

```sh
PYTHONPATH=src python3 -m dpao.layout configs/examples/upwind-sector.yaml
PYTHONPATH=src python3 -m unittest discover -s tests
```

### Reproduce the forecast results

The forecast scripts also need NumPy, SciPy and the [Shack-Hartmann AO simulation at commit 556c327](https://github.com/xhvoid/Shack-Hartmann-AO-Simulation/tree/556c3273cc5206e9759ad4b43a2f068912163da2). Set `ao_donor` to that checkout and use a Python environment with the dependencies installed. The commands below write to a fresh directory so the archived results stay intact.

```sh
ao_donor=/path/to/Shack-Hartmann-AO-Simulation
export PYTHONPATH="$ao_donor/src:src"
out=$(mktemp -d)
study=reviews/evidence/decisive-test
python3 -B "$study/decisive_test.py" "$out/decisive_test.json"
python3 -B "$study/decisive_test.py" "$out/decisive_test_fine.json" --only elt32s,elt48s
python3 -B experiments/fixed_sector_pilot.py --output "$out/fixed_sector_results.json"
```

The two short-lead study runs each used about 5 GB of memory in the original environment. The table above comes from `cases.elt48s.results` in the second file, under `65m_sector.whole.gain_over_main_percent` for each model and lead.
