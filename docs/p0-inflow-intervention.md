# Can the P0 helpers use the arriving disturbance?

**Same-geometry Wiener/LMMSE intervention · 13 November 2026**

At 500 ms, enabling the helper response reduced the error variance of the injected disturbance itself by **79.61%** (pointwise 95% CI 79.04–80.16%). The total physical-entry wavefront RMSE nevertheless rose from **71.59 to 72.96 nm**. Each helper delivers just two average slopes per exposure. Those slopes carried both the compact injected tilt and the pre-existing background. The loss of background precision outweighed the recovered disturbance.

With the helper response enabled, the full array still improved on the main WFS alone: the corresponding physical-entry RMSE was **79.63 nm** with main telemetry only. Dividing the switch's paired difference (−197.72 nm²) by that main-to-visible improvement gives a signed ratio of −19.42% at 500 ms (pointwise 95% CI −23.67% to −15.50%).

This ratio describes this synthetic switch and comparator; it is not an attribution share. The blind arm is an oracle instrument: it receives the helper slopes with the injected part removed, which no real sensor can do. Blind and visible are not information-nested. Neither the ratio nor the 500 ms sign follows from non-nesting alone: the sign is a computed outcome for this injection amplitude and lead. The injected field holds about 0.14% of the main-only entry-region error at 500 ms. The earlier layout comparison's 17.61% entrance-region improvement has a different truth population and comparator. Its share attributable to naturally occurring incoming turbulence remains undetermined, and this experiment cannot determine it. [Independent review v5, finding F3](../reviews/independent-v5-review.md) [Earlier comparison](../README.md) · [Second-round attribution rule](distributed-predictive-ao-architecture.md) · [Registered configuration](../experiments/p0_inflow_protocol.json)

## What changed between the paired forecasts

Eight 0.5 m helpers remain at radius 20.2 m in the original 36° upwind sector. The filled science pupil is 39 m across. All guides are at zenith. A single frozen ground layer moves north at 10 m/s. The sensors retain their physical serials, active lenslets, 1 ms shutters ending 0, 50, 500 and 2,999 ms before issue, and the same standard-normal noise draws. Each helper exposure has 400 expected detected source electrons, for 12,800 per issue across all helpers. The main WFS supplies 416 history rows; the eight helpers supply 64. One lenslet per helper provides an east and north slope. [P0 instrument and background profile](../experiments/fixed_sector_pilot.json) · [Shack–Hartmann space/time integration, §2.A](https://arxiv.org/pdf/1410.6055#page=5)

Each episode adds eight advected, compact disturbances, centred on the resolved helper positions at issue. Each disturbance is a local east/north linear tilt with two independent, zero-mean Gaussian coefficients. The tilt-coefficient RMS is 100 nm/m per axis. The taper is unity through 0.27 m, follows 1 − 3s² + 2s³ over the normalized transition, and vanishes at radius 0.45 m. The same 16 coefficients persist through the observation history and all five forecasts in an episode. Their amplitudes and spatial scales define this synthetic population. All patches are outside the main pupil and its available history at issue. First contact across patches occurs at 25.03–26.30 ms. The patches are fully inside by 121.31 ms and lie within the material that entered since issue. [Forward model](../experiments/p0_inflow_model.py)

Let b contain the background spline coefficients, a the independent injected coefficients, H the ordinary slope response and J the response to the injected field. All three forecasts score the same future optical path difference (OPD), including b and a. The main measurements are identical, and their J rows vanish. The two auxiliary conditions read H b + n (blind to the injection) and H b + J a + n (visible). The simulation can suppress just J a while preserving the background. This gives the blind condition access to uncontaminated background slopes. The visible condition receives the ordinary summed slope, with no additional measurement channel. Each arm uses its matched population Wiener estimator and identical knowledge of the prior, wind, transport and geometry. The predictor does not receive the realized coefficients. [Measurement and population covariance implementation](../experiments/p0_inflow_model.py)

## Forecast error at each lead

The whole-pupil score includes all illuminated points. Physical entry is the future pupil outside the transported physical main aperture history. The valid-sampling gap is the future pupil outside the transported support of retained main lenslets at the four actual shutter windows. It includes the physical-entry crescent and unsampled portions inside the geometric aperture. Each score uses one piston reference from the whole pupil before restricting and area-weighting the residual. RMSE is the square root of mean episode risk, in nm OPD. [Mask integration](../experiments/p0_inflow_regions.py)

| Lead | Region | Main-only RMSE [95% CI] | Blind RMSE [95% CI] | Visible RMSE [95% CI] |
| --- | --- | --- | --- | --- |
| 10 ms | Whole pupil | 33.42 [33.29, 33.55] | 32.75 [32.63, 32.88] | 32.78 [32.66, 32.91] |
| 10 ms | Physical entry | 39.05 [38.66, 39.45] | 35.63 [35.27, 35.99] | 36.35 [35.99, 36.71] |
| 10 ms | Valid-sampling gap | 36.87 [36.34, 37.40] | 35.87 [35.34, 36.40] | 36.05 [35.52, 36.58] |
| 50 ms | Whole pupil | 33.59 [33.46, 33.72] | 32.86 [32.74, 32.99] | 32.90 [32.78, 33.03] |
| 50 ms | Physical entry | 41.80 [41.37, 42.22] | 37.63 [37.25, 38.01] | 38.26 [37.88, 38.64] |
| 50 ms | Valid-sampling gap | 39.46 [39.03, 39.91] | 36.88 [36.46, 37.31] | 37.26 [36.83, 37.69] |
| 100 ms | Whole pupil | 33.95 [33.82, 34.08] | 33.09 [32.96, 33.21] | 33.13 [33.01, 33.26] |
| 100 ms | Physical entry | 45.77 [45.31, 46.23] | 40.50 [40.08, 40.91] | 41.00 [40.59, 41.41] |
| 100 ms | Valid-sampling gap | 43.30 [42.87, 43.74] | 39.25 [38.84, 39.64] | 39.63 [39.23, 40.03] |
| 250 ms | Whole pupil | 36.26 [36.12, 36.41] | 34.62 [34.49, 34.75] | 34.79 [34.66, 34.92] |
| 250 ms | Physical entry | 58.81 [58.18, 59.46] | 50.56 [50.03, 51.10] | 51.74 [51.22, 52.30] |
| 250 ms | Valid-sampling gap | 56.28 [55.69, 56.88] | 48.82 [48.33, 49.32] | 49.88 [49.40, 50.39] |
| 500 ms | Whole pupil | 44.65 [44.36, 44.95] | 41.83 [41.59, 42.08] | 42.24 [41.99, 42.50] |
| 500 ms | Physical entry | 79.63 [78.70, 80.60] | 71.59 [70.80, 72.42] | 72.96 [72.16, 73.79] |
| 500 ms | Valid-sampling gap | 77.30 [76.41, 78.23] | 69.61 [68.85, 70.40] | 70.92 [70.15, 71.71] |

The arm intervals are pointwise. To test the signal switch, we paired the risk difference across the same 1,024 independent episodes and used a two-sided simultaneous 95% interval across all 15 lead–region cells. This is the registered decision family for this P0 intervention. It supplies no horizon-extension decision for L01. [Episode risks](../experiments/p0_inflow_episode_risks.npz) · [Complete numerical results](../experiments/p0_inflow_results.json)

## Paired effect of sensing the injected signal

The signed reduction is the blind MSE minus the visible MSE, in nm². A negative value means that enabling the response raised total wavefront error. The last column divides this contrast by main-only MSE minus visible MSE for the same injected truth. All 15 denominators were positive with pointwise 95% lower bounds above zero. Because the blind arm cannot be realized and is not nested with the visible arm, this ratio is a signed descriptive quantity for this switch in this experiment. It is not the share of the array gain attributable to the injected signal, and it can be negative.

| Lead | Region | MSE reduction [simultaneous 95% CI], nm² | Reduction vs blind, % | Ratio to main-to-visible gain [pointwise 95% CI], % |
| --- | --- | --- | --- | --- |
| 10 ms | Whole pupil | -2.00 [-2.65, -1.35] | -0.19 | -4.77 [-6.00, -3.57] |
| 10 ms | Physical entry | -52.37 [-61.12, -43.61] | -4.13 | -25.77 [-29.93, -21.95] |
| 10 ms | Valid-sampling gap | -12.62 [-15.52, -9.71] | -0.98 | -21.01 [-25.91, -16.75] |
| 50 ms | Whole pupil | -2.61 [-3.34, -1.88] | -0.24 | -5.70 [-6.98, -4.45] |
| 50 ms | Physical entry | -47.81 [-57.89, -37.73] | -3.38 | -16.90 [-20.05, -13.94] |
| 50 ms | Valid-sampling gap | -27.91 [-33.85, -21.97] | -2.05 | -16.50 [-19.60, -13.59] |
| 100 ms | Whole pupil | -3.17 [-4.03, -2.30] | -0.29 | -5.80 [-7.08, -4.55] |
| 100 ms | Physical entry | -41.00 [-52.59, -29.41] | -2.50 | -9.90 [-12.22, -7.68] |
| 100 ms | Valid-sampling gap | -30.16 [-38.62, -21.70] | -1.96 | -9.91 [-12.21, -7.71] |
| 250 ms | Whole pupil | -11.78 [-13.71, -9.84] | -0.98 | -11.23 [-12.82, -9.70] |
| 250 ms | Physical entry | -121.45 [-142.04, -100.85] | -4.75 | -15.54 [-17.94, -13.29] |
| 250 ms | Valid-sampling gap | -105.34 [-123.17, -87.50] | -4.42 | -15.51 [-17.90, -13.27] |
| 500 ms | Whole pupil | -34.64 [-42.89, -26.39] | -1.98 | -16.54 [-19.92, -13.36] |
| 500 ms | Physical entry | -197.72 [-246.54, -148.90] | -3.86 | -19.42 [-23.67, -15.50] |
| 500 ms | Valid-sampling gap | -183.53 [-228.82, -138.23] | -3.79 | -19.39 [-23.63, -15.49] |

![Paired effects of sensing the injected signal over all 15 lead and region combinations](figures/p0-inflow-effect.png)

Points show empirical MSE differences. Bars give simultaneous 95% intervals. The panels use the same vertical scale. Every interval lies below zero, including the prespecified 500 ms physical-entry endpoint. These intervals are a finite-sample result for the registered injection. At 10 ms no patch has reached the scored pupil, so theory gives a nonpositive population contrast, strictly negative for this geometry at positive amplitude. From 50 ms on, marks have entered the scored region, no sign theorem applies, and the sign depends on the injection amplitude (shown at 100 and 500 ms; see Sensitivity and verification).

## Which part of the OPD became easier to predict?

Scoring the injected OPD alone isolates recovery of the compact disturbances. It has zero target energy at 10 ms. At that lead the helper already detects the injection outside the pupil, which affects its estimate of the background inside the pupil. As the patches cross the boundary, their share of the scored area changes. At 500 ms the area fractions of the whole pupil are 16.279% for physical entry and 17.555% for the valid-sampling gap.

| Lead | Physical-entry area, % of pupil | Valid-sampling gap, % of pupil | Injected-only RMSE, blind → visible, physical entry (nm) | Injected-only MSE reduction [pointwise 95% CI], % |
| --- | --- | --- | --- | --- |
| 10 ms | 0.326 | 1.603 | 0.00 → 0.00 | Undefined (zero energy) |
| 50 ms | 1.632 | 2.908 | 4.21 → 1.82 | 81.27 [80.66, 81.85] |
| 100 ms | 3.264 | 4.540 | 6.33 → 2.87 | 79.39 [78.81, 79.96] |
| 250 ms | 8.156 | 9.432 | 4.20 → 1.90 | 79.61 [79.04, 80.16] |
| 500 ms | 16.279 | 17.555 | 2.98 → 1.34 | 79.61 [79.04, 80.16] |

Under the specified Gaussian prior we can also calculate expected risk directly from the posterior covariance. The Monte Carlo numbers above estimate this population. The rows below split its **500 ms** signed risk reduction into the injected field, background field and twice the residual cross-covariance. All entries are nm². Independent prior fields can have correlated posterior errors after their slopes are added in one sensor.

| Region | Injected field | Background field | Residual cross term | Total reduction |
| --- | --- | --- | --- | --- |
| Whole pupil | +1.14 | -34.75 | +0.15 | -33.45 |
| Physical entry | +6.99 | -197.31 | +0.95 | -189.37 |
| Valid-sampling gap | +6.48 | -183.13 | +0.88 | -175.78 |

On the full pupil the injected field has only 1.43 nm² of prior piston-removed variance at 500 ms, spread over eight small patches, yet it produces up to 100 nm/m per unit tilt amplitude in a fresh helper readout. Strong slope responses can obscure the smoother background that those same measurements predict over much more of the pupil. Under this prior, directly observing the injected component buys 1.14 nm² of full-pupil error reduction on that component; the background loses 34.75 nm². These quantities explain why the total changes sign relative to the injected-only score.

## Sensitivity and verification

Prespecified variants kept the same eight observing stations, photons, noise model and clock. The following 500 ms results are population MSE reductions in nm². The smaller patch uses 0.18/0.32 m core/support and unchanged tilt amplitude; single-patch variants move only the location of the injected signal among the existing stations.

| Injection population | Whole pupil | Physical entry | Valid-sampling gap |
| --- | --- | --- | --- |
| 50 nm/m | -21.02 | -119.50 | -110.92 |
| 200 nm/m | -35.77 | -200.26 | -185.91 |
| Smaller patch | -33.20 | -191.42 | -177.66 |
| Only station 3, near sector centre | -3.73 | -20.89 | -19.38 |
| Only station 0, at sector edge | -4.41 | -25.11 | -23.35 |

These variants cover 500 ms only. An independent population sweep at the same geometry, using four-node shutter integration, shows that the sign depends on amplitude. On the physical entry region at 100 ms, the difference is −40.9 nm² at 100 nm/m, +60.9 nm² at 200 nm/m and +533.8 nm² at 400 nm/m. At 500 ms it turns positive between 400 nm/m (−106.0 nm²) and 800 nm/m (+313.7 nm²). Under the registered two-node rule the physical-entry roots are about 153 nm/m at 100 ms and 532 nm/m at 500 ms. At 10 ms the difference is zero at zero amplitude, negative at every positive amplitude, and tends to −72.52 nm² at large amplitude. The negative sign at the registered amplitude therefore does not carry over to other injection populations. [Independent amplitude sweep](../reviews/evidence/v5/pop_amplitude.json) · [Large-amplitude limit check](../reviews/evidence/v5/limit_check_10ms.txt) · [Adjudication](../reviews/adjudication-v5.md)

At zero injection amplitude, both response operators and all paired predictions coincide, with exactly zero contrast for every region and lead. Under the primary setting the main injection response is exactly zero. The observed difference between the two helper streams equals the computed injected signal to within 5.7 × 10⁻¹⁴ nm/m. The risk calculation integrates both taper radii, the current and translated apertures, active lenslet boundaries and spline knots. Raising the spatial integration order from five to seven changed any expected net difference by at most 0.0026 nm²; a further check to order nine changed it by less than 0.0006 nm². The full-covariance blind-minus-visible risk difference agreed with a separate low-rank posterior update within 2 × 10⁻⁸ nm² in all 15 cells. [Quadrature](../experiments/p0_inflow_regions.py) · [Per-case convergence and provenance](../experiments/p0_inflow_results.json)

All five leads were fixed before the primary run. The episode is the resampling unit. We drew 6,000 common bootstrap samples, formed percentile intervals for each arm's RMSE and used the maximum absolute, studentized bootstrap contrast across the 15 cells for the simultaneous MSE bounds (critical value 2.5714). Gain-share intervals use paired Fieller inversion when the main-to-visible denominator is separated above zero. They are pointwise. The sample intervals condition on the fixed layout, atmosphere prior, known wind, noise law and injection ensemble. [Romano and Wolf, studentization and joint inference](https://doi.org/10.1111/j.1468-0262.2005.00615.x) · [Fieller, interval estimation](https://doi.org/10.1111/j.2517-6161.1954.tb00159.x) · [Inference code](../experiments/p0_inflow_inference.py)

An independent verification resampled the archived 1,024 episode vectors with a different random stream. At 500 ms it obtained a simultaneous physical-entry interval of −247.04 to −148.40 nm². A separate spatial integration with 131,072 points gave a population difference of −189.25 nm², compared with −189.37 nm² from the boundary-resolved integration. The data and donor geometry were shared across these checks.

## Reproduce the run

Use a clean copy of the pinned AO donor with its Python environment. Run from this project's root. The seed manifest and the episode/region-level paired risks are published with the report. Replaying only the statistical analysis requires the saved episode vectors. [Protocol and seeds](../experiments/p0_inflow_protocol.json) · [Runner](../experiments/p0_inflow.py) · [Episode data](../experiments/p0_inflow_episode_risks.npz) · [Pinned donor](https://github.com/xhvoid/Shack-Hartmann-AO-Simulation/tree/556c3273cc5206e9759ad4b43a2f068912163da2)

~~~sh
ao_donor=/path/to/Shack-Hartmann-AO-Simulation
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  PYTHONPATH="$ao_donor/src:src" "$ao_donor/.venv/bin/python" -B \
  experiments/p0_inflow.py --output /tmp/p0-inflow.json \
  --episode-output /tmp/p0-inflow-episodes.npz
~~~

This is an offline counterfactual on incoming patches deliberately centred on the helper footprints. The preserved main WFS and its calibrated DM remain the feedback path for a future control experiment. The next evidential step for natural turbulence is a conditional incoming-mode decomposition on a physical multilayer prior, with different patch populations, measured tilt uncertainties and on-sky-compatible geometry. A realizable, information-nested alternative to the blind/visible switch keeps the geometry fixed and removes complete released helper exposures, selected by a preregistered rule that uses the available wind and pointing estimates. That nested contrast measures the conditional value of those exposures. Deletion also removes their photons and any information they carry about correlated modes, so it should be paired with a matched deletion of non-entering exposures, and risk should be reported inside and outside the transported footprints. A selector that uses the true layer winds can serve as a labelled oracle sensitivity arm. [Simulation roadmap](simulation-roadmap.md)
