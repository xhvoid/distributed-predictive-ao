# Simulation roadmap

**Distributed Upwind Wavefront Sensing for Predictive Adaptive Optics**

Can auxiliary sensors observe incoming turbulence before it reaches a configured science pupil, and does that information extend the useful forecast horizon beyond what the main WFS can achieve alone? A second experiment measures how much of that forecast benefit survives real-time control. The multi-ring study asks which physical layout maximizes that incremental information under specified photon, hardware, site and atmospheric constraints. The L01 reference is one 39 m main telescope with one auxiliary ring. Version 4.0.2, 13 November 2026. The first bounded single-layer fixture is P0. Its fixed-sector forecast diagnostics and the v3 geometry checks have separate evidence records. L01 denotes the proposed multilayer confirmation study. P1–P4 denote research phases. The existing 2 m, 2 ms E01–E06 protocol serves as a commissioning suite for the shared atmosphere, WFS units and estimator. Its 128 ms episodes cannot support the long-horizon study. The development specification owns the configuration contract and donor checks. The site literature index distinguishes measured effects, external CFD results and proposed simulation assumptions. [Development specification](distributed-predictive-ao-architecture.md) · [Array and site literature index](../research/array-site-literature-index.md) · [Index PDF](../output/pdf/array-site-literature-index.pdf)

~~~json
{
  "protocol_id": "L01",
  "status": "proposed",
  "phase_ids": [
    "P1",
    "P2",
    "P3",
    "P4"
  ],
  "system_ids": [
    "S1",
    "S2",
    "S3",
    "S4"
  ],
  "baseline_label": "39 m main, one 65 m ring, eight 0.5 m auxiliaries",
  "layout_source": "auxiliary_array.rings",
  "multi_ring_studies": [
    "MR-A",
    "MR-B",
    "MR-C",
    "MR-D",
    "MR-E"
  ],
  "site_studies": [
    "SITE-A",
    "SITE-B",
    "SITE-C",
    "SITE-D",
    "SITE-E"
  ],
  "nominal_inward_guide_offset_rad": 0.004,
  "matched_pointing_control": "common_star",
  "zenith_layers": [
    {
      "height_m": 0,
      "fraction": 0.65,
      "wind_xy_m_s": [
        0,
        10
      ]
    },
    {
      "height_m": 10000,
      "fraction": 0.35,
      "wind_xy_m_s": [
        20,
        0
      ]
    }
  ],
  "tested_lookahead_ms": [
    10,
    50,
    100,
    250,
    500
  ],
  "proposed_episode_s": 8,
  "proposed_shared_prehistory_s": 3,
  "proposed_scored_issue_interval_s_inclusive": [
    3,
    7.5
  ],
  "target": "future_main_pupil_controllable_opd",
  "no_preview_reference": "training_mean_target",
  "proposed_minimum_skill": 0.05,
  "confidence": "paired_simultaneous_95_percent_lower_band",
  "independent_unit": "atmospheric_episode",
  "commissioning_cases": [
    "E01",
    "E02",
    "E03",
    "E04",
    "E05",
    "E06"
  ],
  "version": "4.0.0",
  "first_executable_fixture": "P0",
  "placement_modes": [
    "uniform_ring",
    "custom_ring",
    "upwind_sector"
  ],
  "mobility": "fixed_for_run",
  "primary_confirmation_lead_ms": 500,
  "initial_independent_episodes_per_fixed_scenario": {
    "training": 128,
    "validation": 64,
    "confirmation": 128
  },
  "confirmation_regions": [
    "whole_illuminated_pupil",
    "incoming_by_layer_defined_by_main_history"
  ],
  "mechanism_comparator": "geometry_matched_in_pupil_with_equal_auxiliary_photons"
}
~~~

## Telescope, site and atmosphere choices

Resolve the main telescope profile first. Presets at 8.2 m, 12 m and 39 m and a custom diameter each declare pupil obstruction/spiders, pixel sampling, WFS lenslet policy, DM actuators and influence functions, science wavelength, cadence and latency. Rebuild the main coordinates, phase-screen extent, optical scale, WFS response, DM–WFS calibration and covariances when their dependencies change. Compare S1–S4 with the same main calibration within each optical configuration. Auxiliary-only changes invalidate the affected station and predictor calibration. Retain the same main calibration when the main optical configuration is identical.

Resolve an independent site model and a list of circumferential rings with per-ring counts, radii, angular offsets, uniform/custom azimuths, mounting heights, apertures and enablement. Generate all station IDs from that list. Apply individual overrides for positions, diameters, WFS/detector, guide selection and availability. Apply placement checks to the final pad/telescope footprint. The ELT dome is an optional absolute-size site profile. Ground and free-atmosphere layers have their own heights, strengths, vector winds and decorrelation times. Adding a ring changes the observing geometry and leaves the layer profile intact.

## Fixed stations and causal inputs

Choose a ring inventory, a placement strategy and a mobility policy independently. Each run resolves station coordinates once from the installation-time EnvironmentEstimate. Uniform rings, custom rings, narrow or wide upwind sectors and staggered sectors feed the same collection of stations to downstream modules. An episode with changing wind keeps those pads fixed. Reselecting a guide can change a footprint while the pad remains fixed. Future ideal repositioning and move/settle/acquire/observe policies require their own elapsed-time simulation. The initial sector experiment uses fixed stations throughout.

Select a manual azimuth, one identified layer's estimated wind, or local ground wind for each ring. Record the choice, timestamp and provenance. The wind that generates the dome wake is an independent near-ground input. Wind speed near zero requires the specified fallback or an explicit failure. Test N=0, N=1, crossing 0°, meteorological wind-from signs, opposite winds in different layers, overrides and collisions across rings. Check allowed pads, spacing, terrain and building exclusions after overrides. Report conflicts with both IDs and the failed constraint. Physical spacing includes installation clearance.

The baseline geometry, guide identity/direction, cadence, WFS calibration, noise reference and valid rows belong to the exposure. Keep them in an immutable measurement snapshot or versioned immutable references. Preserve prior snapshots after a synthetic relocation or guide switch. Query predictors on true time lags or a physically identified lag lattice; an unavailable measurement is masked. Include scene, geometry, row, time, exposure and noise versions in the covariance cache key. Truth generates turbulence and diagnoses success. Layout, guide selection and fusion consume time-stamped estimates available before their decisions; permit perfect winds or wake knowledge only in labelled oracle arms.

## P1 — Ideal frozen-flow feasibility

Start with noiseless geometric WFS measurements, known layer heights and wind vectors, and zero boiling. Reuse the pinned donor's evolving phase screens. Generate one realization per layer shared by all sightlines, including the main telescope. Generate sensor telemetry from the sum along each line of sight. Only an explicitly labelled oracle may consume individual true layer fields. Preserve separate controls for screen spectrum and extent, pupil sampling, WFS lenslet pitch, exposure, cadence and retained history. Qualify each change against the small analytic fixtures and a matched-band refinement.

**Trace the parcels.** For L01, with pupils in one reference plane at zenith, a near-axis natural guide star at angle θ and a telescope at baseline b sample a layer at height h around b + hθ. For mounted stations use the actual ray origin z_i, positive path length and intersection with each layer at its physical altitude. Treat any integrated thin ground layer consistently with its declared reference plane or finite slab. Do not extrapolate a ray backward to sample a layer below its origin. For frozen translation by v, a patch observed a seconds before the issue time lands at b + h(θ_aux − θ_main) + v(a + τ) relative to the centre of the science footprint at forecast lead τ. Translate the full illuminated aperture, including the finite exposure and pupil mask. For off-zenith work, use an explicitly projected ray and aperture model. At 20 m/s, 500 ms corresponds to 10 m of travel at one layer. Wind orientation, sensor diameter, guide angle and the physical station location determine which pixels receive that preview. [Martin et al., Appendix A.1](https://arxiv.org/pdf/1610.04704#page=25) · [Kaiser et al., Eq. 35](https://arxiv.org/pdf/astro-ph/9912181#page=24) · [Correia & Teixeira, §2A](https://arxiv.org/pdf/1410.6055#page=5)

**Test an exterior layout.** Use a circle of secondary telescopes as a synthetic baseline study and an ideal, freely placeable upwind sensor as a positive control. ESO lists a 93 m dome and a 117 m auxiliary building. An illustrative 0.5 m station centred 65 m from the optical axis lies outside those nominal radii. Estimating installable positions would additionally require a site layout, clearance, elevation, obscuration and accessible stars. For a same-star, exactly upwind station, a 39 m circular pupil and 20 m/s wind, first edge contact from an instantaneous measurement occurs after (65 − 19.5 − 0.25)/20 = **2.2625 s**. The fresh sample misses the future pupil at 500 ms. Older telemetry or a different guide direction can intersect it. An angular shift moves different layers by different distances and leaves a ground-layer intersection unchanged. [ESO enclosure dimensions](https://elt.eso.org/telescope/dome/)

**Trace one L01 precursor.** The proposed anchor uses eight equally spaced 0.5 m stations on the 65 m ring, each with a synthetic 4 mrad radially inward guide offset, paired with a common-star control. The zenith layers have 65% of the integrated turbulence at ground level, moving north at 10 m/s, and 35% at 10 km, moving east at 20 m/s. The western station samples x = −65 m at ground level and x = −25 m at 10 km. Half a second later the upper patch is at x = −15 m, inside the main pupil. In contrast, the precursor of the pupil centre at that layer was x = −10 m, already visible to the main aperture. An instantaneous sample of eight helper pupils covers at most 8(0.5/39)² = 0.132% of the filled disk. A finite exposure sweeps a capsule of area at most πr² + 2r|v|T per helper and still provides only an integrated slope. In L01, ground-layer first contact needs 4.525 s. With 3 s of history and the 500 ms lead there remains a 10.25 m gap. Independent continuous-history quadrature gives direct newly seen upper-layer area of 1.046% of the total pupil for inward pointing and 0.419% for a common guide at 500 ms. These traced parcels motivate a test of full-pupil skill and a complementary incoming-edge diagnostic.

**Measure coverage before training.** Vary station azimuth, radius, count and pointing. The proposed one-factor sweeps in the technical architecture cover 60–80 m exterior radii, 4–16 stations, 0–4 mrad offsets, 5–15 km high-layer heights, 5–30 m/s wind speeds and rotations to 180° around the L01 anchor. Include same-star, single-layer-optimised pointing and crossed-wind multilayer cases. Save per-layer masks for the advected auxiliary union, both the transported physical main aperture and the actually valid main-lenslet support, and the incoming area covered by helpers. Report their area fractions on the whole illuminated pupil and the time between the first external observation and first main-pupil entry. Distinguish a bright patch at the incoming edge from a reduction in whole-pupil error. Overlap describes direct sampling; slope correlation and limited modal or layer observability still affect prediction.

**Size a continuous episode.** Proposed L01 timing is 8 s per independent atmosphere, a common 3 s history/warm-up and common issue times from 3 s through 7.5 s. The last 500 ms label falls at 8 s. Size spatial support from every layer's union of ray footprints over that full trajectory, plus interpolation support. Refine period and resolution separately. Where the array's transport delay calls for a longer history, extend history and episode together in both arms before evaluating on held-out seeds. Map which external samples remain accessible after history compression. A fresh sensor measurement and a stored measurement from seconds earlier admit different amounts of decorrelation in P3.

**Deliverable.** A geometry atlas keyed by station, layer, wind, guide direction and issue/target time, followed by representative continuous telemetry episodes. Require a translated analytic feature to enter the predicted region at the predicted time. A layer coincident with the entrance pupil must have no angular parallax at that pupil. Verify all used rays, exposures and truth times lie inside the qualified domain. Record viable and poorly covered layouts for P2.

## The first Wiener/LMMSE comparisons

**P0 tests the geometry and estimator under a known prior.** Use the same 39 m filled science pupil, one frozen ground layer moving north at 10 m/s, recorded main histories and five leads. The 65 m ring provides an analytical zero-direct-coverage arm. In an explicitly ideal site, an eight-helper sector close to the southern edge provides a positive transport witness. An in-pupil sector uses the same angles, count, helper apertures, sampling and expected source electrons. Compare the following on the same target realizations. Virtual controls inside the ELT exclusion envelope belong to the ideal geometry experiment. The planned site trial enforces its actual exclusions. [Executable fixture](../experiments/fixed_sector_pilot.py) · [Numerical results](../experiments/fixed_sector_results.json)

| Arm | Geometry and purpose |
| --- | --- |
| Main only | Main slope history. Reference for incremental information. |
| Exterior ground null | Eight 0.5 m helpers, uniform at 65 m. Zero direct future-pupil contact across all five leads. Statistical prediction effects can survive a geometric null. |
| Uniform positive-radius control | Eight helpers around a full circle at 20.2 m. Holds radius and installed inventory fixed for the single-ring placement comparison. |
| Narrow and wide upwind sectors | Eight helpers at 20.2 m, southern arcs of 36° or 110°, fixed in the initial wind frame. Compare the number of upstream patches with their redundancy. |
| Two staggered sectors | Four plus four at 20.2 and 23.6 m. The same total inventory tests whether additional radius is useful. |
| In-pupil control | Eight equivalent helpers at 18.5 m in the same narrow sector inside the main disk. Isolates additional independent measurements and spatial sampling inside the physical entrance aperture. |

**Two readouts.** For layer l define B_l as the union of the physical entrance pupils over the common main exposure history, transported to the target epoch, before removing rejected lenslets. Let P_l be the target footprint and C_l = P_l minus B_l. Make C_l once per target and wind, independently of auxiliary layout; report its area and the fraction hit by actual auxiliary samples separately. Score RMSE on the whole illuminated science pupil and on the common C_l mapped back to pupil coordinates. Apply a single global piston removal before restriction, with area weights renormalized on each region. Separately score V_l, the future pupil outside the transported valid main lenslet support, which also includes unsampled interior patches. P0’s published incoming RMSE uses the geometric crescent C_l. An empty region has null RMSE. In a multilayer run specify which C_l was used and whether the error is the summed science-path target or a separately labelled layer oracle. Declare raw OPD versus projected controllable OPD, the modal basis and exposure convention.

**Pairing and attribution.** Equalize the installed helper inventory, exposure/cadence, WFS resolutions and time-integrated source-electron budget of every nonempty placement. Include the in-pupil arm in that equality. Log the expected and realized or prescribed counts, effective nodes, noise law and differences caused by operational rejection. S2 and every augmentation reuse literally the same main stream offline. A positive S3–S2 gain establishes additional predictive information under those conditions. A positive layout result requires direct transported coverage, a signed localized tracer and a positive paired lower confidence bound for the prespecified upstream-minus-in-pupil benefit on the common crescent. Require whole-pupil benefit over both in-pupil and S2 to claim a whole-pupil upwind benefit. Report all five leads including losses. For causal attribution run the same-geometry paired incoming-component intervention in the specification, holding nuisance, other layers, detector noise and photons fixed. Require a positive simultaneous lower bound on its marginal risk reduction for the specified lead and region. Global piston removal and inter-layer correlations allow even an unobserved region to improve. [Executed signed tracer](../reviews/evidence/v4-tracer.json)

**P0 measured results.** At 500 ms, whole/incoming RMSE in nm was 44.26/78.07 for S2, 44.26/78.08 for the 65 m null, 43.38/76.96 inside the pupil, 42.82/73.75 on the virtual uniform ring, 41.45/69.85 for the narrow sector, 40.89/67.73 for the wide sector and 40.93/67.55 for the two-ring arm. Compared with the in-pupil arm, the narrow sector reduced MSE by 8.69% on the whole pupil and 17.61% on the incoming region. At 10 ms it worsened whole-pupil MSE by 1.21% against that same control. That short-lead ordering depends on the coarse 8 × 8 main WFS. When the main sampling is refined to 16 × 16 or 32 × 32 with the P0 flux and centroid-noise law, the 10 ms whole-pupil ordering reverses, and the in-pupil arm's 500 ms whole-pupil gain over S2 falls from 3.87% to 0.37% and 0.12%. This population Wiener estimator uses a known compact spline prior, prescribed Gaussian centroid noise and a coarse SH sampling. Its paired uncertainty bands are pointwise across 256 independent test draws, and the scored target is raw piston-removed OPD. Because the prior is known, the population values of the two 500 ms contrasts can also be computed: 8.09% and 16.18% with the pilot's spatial scoring rule, and 8.07% and 16.18% with refined integration; both lie inside the pointwise intervals. At the five tested leads both the narrow arm and S2 stay above the 0.05 skill threshold. A retrospective paired analysis, separate from the original pointwise intervals, gives simultaneous one-sided lower bounds of at least 0.617 across both arms, both regions and all five leads. h_use is therefore right-censored at 500 ms for both, and no horizon extension is shown. [Independent review v5](../reviews/independent-v5-review.md) · [Adjudication](../reviews/adjudication-v5.md) At the same radius of 20.2 m, narrow versus uniform reduced 500 ms whole and incoming MSE by 6.29% and 10.29%. Fixed spline-grid registration and a one-lenslet helper with ideal absolute pointing condition these numbers. A confirmed useful horizon and a DM-controllable prediction need the registered L01 study. [All per-lead results](../experiments/fixed_sector_results.json)

**P0 same-geometry intervention, executed.** The eight-station narrow sector was held fixed. A matched Wiener filter either received or suppressed the helper response to 16 independent compact tilt coefficients superposed on the same background. Across 1,024 paired test episodes, every one of the 15 signed total-MSE contrasts was negative, with the two-sided simultaneous upper bound below zero. At the primary 500 ms lead, the summed physical-entry error rose from 71.59 to 72.96 nm, even as the injected part alone fell from 2.98 to 1.34 nm. The same result remained negative in five prespecified population checks that varied amplitude, patch size or injection location. This completes the P0 test for this injected population. L01 still requires its own physical atmosphere, paired controls, same-geometry intervention and joint horizon inference. [Full run and evidence](p0-inflow-intervention.md)

**L01 confirmation.** Keep the reviewed 65 m ground null. Cross the internal 18.5 m and exterior 65 m layouts with common and radially steered guides. Preserve the same internal hardware and count budget. A 4 mrad shear at 10 km gives a 40 m footprint shift, exceeding the 38.5 m diameter of the allowed internal-centre disk. A fully internal 4 mrad control at both layers is impossible. Report the guide × placement interaction, then isolate the incoming component with the separate layer intervention. Vary radius, opening angle, initial wind-direction error and lead under fixed sites; then admit crossed layer winds and site losses. The preregistered primary lead is 500 ms, with simultaneous inference across the five tested leads for the horizon claim. Begin with 128 training, 64 validation and 128 held-out independent episodes per fixed scenario. Before test access calibrate false-extension frequency under a threshold null and power under a declared scientifically relevant alternative. Record the target power/effect, resampling unit, band algorithm and Monte Carlo uncertainty; if underpowered, revise sample size and freeze a new design before opening the test split. Repeat across independently sampled nights or fields to support population-level claims. The P0 oracle-prior pilot supplies a commissioning check for these decisions.

![Whole-pupil and incoming-region OPD forecast errors at each pilot lead](figures/fixed-sector-errors.png)

## P2 — Information gain and prediction

| System | Components | Comparison |
| --- | --- | --- |
| S1 | Main residual WFS, calibrated main DM and existing conventional feedback | Operational baseline in P4. Its command stream can be replayed or audited offline. It has no open-loop forecast head. |
| S2 | Main WFS history and Wiener/LMMSE forecast, alongside the existing loop in P4 | Main-only prediction at every L01 lead and a short servo-lag reference. |
| S3 | Main and external histories, layer reconstruction/transport and Wiener/LMMSE forecast | Compare to S2 with identical targets, valid issue times, main input history and test atmospheres. Include ablations for transport and the external channels. |
| S4 | Same available measurements and targets as S3, CNN or ConvLSTM forecast | Register the comparison now. Evaluate its added value after establishing the information, horizon and S3 closed-loop results. Report predictive skill alongside inference time. |

**Estimate the added information.** Record timestamped measurement frames and train separate causal predictors for each lead with shared split definitions. For the nested S2/S3 linear comparison, hold estimator class, available main features, wind priors and validation budget fixed. Separately quantify the effect of a physics-based representation. Reconstruct only observable combinations of layer phase, propagate them with the known velocities, and project onto the future main science pupil. Evaluate piston-removed, area-weighted OPD in the calibrated DM-controllable subspace in nm. Declare the selected main pupil, target modes and retained spatial bandwidth; report raw full-pupil fitting loss as well as upstream edge and mode-resolved errors. A learner uses measurements and causally available metadata. Truth-only layer maps and future OPD remain on the evaluation side. [Guyon & Males, §2](https://arxiv.org/pdf/1707.00570) · [Kaiser et al., §§4.1–4.3](https://arxiv.org/pdf/astro-ph/9912181)

Publish paired per-lead RMSE and the fractional MSE reduction 1 − MSE_S3/MSE_S2, with signed values. To measure conditional *linear* information, project the auxiliary history on the main history and estimate how much of the main-only forecast error the remaining auxiliary innovation explains. Include equal-channel internal-placement and independent-external-episode controls. Report geometric coverage alongside skill. A wider patch or richer feature vector by itself supplies no measured gain. [Linear projection and innovations](https://isl.stanford.edu/~abbas/ee278/lect04.pdf)

**Define “useful” before test.** At each lead score both predictors relative to the common, telemetry-free training-mean target using skill = 1 − MSE_system/MSE_reference. Average within an episode first, then weight test episodes equally. Form simultaneous one-sided 95% lower bands for the registered skill curves by resampling paired whole episodes across all leads and systems in the comparison. Freeze models, test population, band construction and the proposed minimum skill of 0.05 before test. Define h_use for each system as the last lead of the contiguous passing prefix starting at 10 ms, with the lower bound strictly above the threshold. Report no demonstrated lead when 10 ms fails, list isolated later passes, and mark a passing 500 ms endpoint as right-censored. Report Δh = h_use(S3) − h_use(S2) on the tested grid with the endpoint qualifications attached; a censored endpoint does not determine the extension beyond 500 ms. Treat the difference in demonstrated prefixes as descriptive. To resolve a statistical extension of forecast skill, form joint two-sided simultaneous bands for both skills and the paired gain. Require S3 to pass through the extending lead, a positive incremental lower bound there, and an S2 upper skill bound below threshold at an earlier or equal lead in that prefix. Attribution to the upwind mechanism additionally requires the preregistered spatial contrast, transported witness and positive simultaneous lower bound for the paired same-geometry intervention at the extending lead on the claimed region. Otherwise label the mechanism unresolved, even when the forecast skill extension is resolved. Publish every lead, including negative outcomes. Short-lag scores and paired S3–S2 gains remain separate quantities. [Field & Welsh, episode-level resampling principle](https://doi.org/10.1111/j.1467-9868.2007.00593.x)

**Deliverable.** Information gain versus geometry, RMSE versus look-ahead, performance versus layer height/wind, and the demonstrated horizon for each arm. Repeat by noise level and training-episode count. Give the neural comparison the same support, masks, input cutoff and tuning policy. Prespecify its trigger on validation data. If results from the linear test motivate selecting a geometry for S4, use fresh confirmation episodes. [Closed-loop predictive control with CNNs, §§2–3](https://arxiv.org/pdf/2103.06327)

## P3 — Realistic atmosphere and sensing

| Change | Paired test and readout |
| --- | --- |
| Boiling and layer evolution | Add controlled stochastic innovations per layer while preserving its spatial spectrum. Repeat for different decorrelation times, time-varying winds and strengths. Measure correlation after advection as a function of the whole observation-to-target age. |
| Estimated heights and winds | Withhold true layer heights and winds from deployed predictors. Flag ambiguous heights in common-star geometry. Estimate layer parameters from past slope telemetry, for example by tracking covariance peaks. Record angular, speed and height errors, update delay, missing layer detections and downstream horizon loss. Retain an oracle-profile comparison on exactly the same atmosphere. |
| Measurement quality and gaps | Add photon and read noise through a calibrated centroid model, asynchronous cadence, dropout, sky-limited pointings and incomplete azimuth coverage. Preserve individual flux, units, validity, timestamp and orientation. |
| Real-time delivery | Record exposure start/end, readout, arrival, estimator runtime and deadline. Evaluate nominal and degraded latency with identical physical input timelines. Compare a frozen nominal fit under changed conditions and a separately labelled retrained fit. |

Calibrate decorrelation scenarios against measured lagged covariance where data support them. Retain pure translation as an endpoint of the model. Test one change at a time and then a combined adverse case. Output signed skill loss, changes in h_use, direct-coverage and correlation-age maps, and effects on poorly observed modes. Report cases in which the main-only predictor is preferable. [Srinath et al., Eqs. 2–3](https://arxiv.org/pdf/1512.05424#page=5) · [Guesalaga et al., §§3–4](https://arxiv.org/pdf/1402.6934) · [Thomas et al., §§2.2–2.3](https://doi.org/10.1111/j.1365-2966.2006.10661.x)

**Site calibration and measurement validity.** Trace each candidate star from the mounted station through time-dependent 3D solids before selecting it. Sweep sky azimuth and elevation, including two stars at one azimuth with different clearance. Independently integrate each valid ray bundle through a wind-aligned wake volume with a temperature contrast, finite width/height, strength, outer scale and temporal decorrelation. Preserve independent main and helper optical paths, local seeing terms and detector noise. A shared wake volume may correlate errors between rays that cross it. A positive chord supplies a contamination risk estimate; a geometric blockage removes the star. The public literature supports testing these effects. Quantitative ELT wake strength and covariance remain inputs to sensitivity studies pending suitable measurements or site-calibrated CFD.

Use causally available quality estimates for rejecting, covariance weighting, retaining or reselecting a visible guide. A star switch updates pointing, response identity, measurement rows, release time and recent history. In S3, condition on the current valid subset and account for cross-station wake covariance where supported. In S4, expose geometry, age, masks and risk estimates. Reserve known contamination fields for labelled oracles and scoring. At each eligible offline issue with no usable external history, return the exact paired S2 forecast. If S2 itself is unavailable, use the registered causal numerical fallback (the frozen training mean by default in L01). Record missed deadlines and fallback counts across every issue. At physical actuation a missed usable forecast gives a zero predictive increment and ordinary main feedback. A missing new packet can leave eligible historical samples.

**Site acceptance before comparing layouts.** Specify vertical or slant-integrated layer strengths and slope coordinate bases. For a vertical plane-parallel profile, J(E)=Jz/sin E. Validate transverse auto- and two-direction cross-covariances. At 30° elevation, expect twice the zenith strength and r₀/r₀,z ≈ 0.660. For the shared synthetic wake multiply index amplitudes by the square root of the declared local Cn² fraction. Verify the local inertial-range index structure function, a known slab integral, two-ray covariance under refinement, and whether the science path actually intersects the plume. Report three denominators: geometric solid angle, candidate retention, and weighted target/time fields meeting guide, geometry, flux and science requirements. Retain zero-star fields. [Slant strength](https://arxiv.org/pdf/1906.03511#page=2) · [Two-beam covariance](https://doi.org/10.1364/JOSAA.431520) · [Sky coverage](https://doi.org/10.1364/AO.48.005076)

Before the site/control study, inject pointing jitter and the guide servo response separately from atmospheric tilt. Replay sensed and applied guide commands with their timestamps and compare recovered absolute tilt with common-tilt rejection. P0 loses both rows per helper when common tilt is removed. For finite slabs evaluate actual direct overlap by depth and integrate the vertical strength fraction only after convergence. [Martin, absolute and differential image motion](https://adsabs.harvard.edu/pdf/1987PASP...99.1360M) · [Plantet et al., multiple beams](https://arxiv.org/pdf/2209.00931)

## P4 — Closed-loop AO integration

The main residual WFS, main DM and their calibrated interaction matrix remain the feedback path in S1–S4. The auxiliary sensors have their own registration, slope response and timing. An auxiliary measurement contributes through the forecast of a future disturbance in the main-pupil coordinates. Main pseudo-open-loop reconstruction, when used, must combine main residual measurements with the signed response of the command actually applied during their exposure. Keep the main calibration identity fixed within each comparison. [Pseudo-open-loop predictor integration, §2.2](https://arxiv.org/pdf/2103.06327)

**Actuation-time qualification.** In the example an exposure ending at 1 ms is released at 1.3 ms and a representative command applies at 2 ms. Provide a per-target query or qualified fractional interpolation for the 0.7 ms lead from release, alongside the long forecast heads. Apply the same timing policy to S2 and S3. Construct incident-wave estimates in calibrated slope coordinates from the actual applied actuator shape, including clipping, subexposure timing and response gain. A modal poke matrix requires a map from the realized actuator shape. A helper-only layout change updates auxiliary operators and fusion caches; rebuild the main calibration only on a main-path dependency change. Score photons exposed under the applied DM trajectory and average science intensities over time. Disallow apparent corrections to light collected before actuation.

1. Replay S1 with feedforward disabled. Check baseline commands, residuals, stability and unit/sign conventions.
2. In shadow mode, repeatedly refresh forecasts tagged with an absolute target time. For each actuation select the freshest eligible value for that target time. A 500 ms preview can be refined repeatedly before application. Record both the observation-to-target age and the end-to-end RTC latency.
3. Introduce a bounded predictive contribution once in the calibrated command space. Define the innovation relative to the correction the main loop already schedules for that target time. Test a single signed disturbance and the zero-innovation case. Verify that a stale or missing forecast leaves a functioning feedback loop.
4. Compare S1, S2 and S3 on the same atmospheric trajectories, exogenous noise seeds, flux, control cadence, limits and calibration. Each controller produces its own commands and residual WFS stream. After the classical comparisons, run S4 on corresponding inputs and measure its actual inference latency, late frames and stability.

**Deliverable.** Paired closed-loop residual WFE in nm, modal temporal PSD, separate estimates of atmospheric delay error, noise transfer and total delay sensitivity, and fixed science-axis Strehl and optical-axis-centred PSF halo, together with separately reported peak Strehl, all on fixed coordinates against the same diffraction reference and normalized flux. Report the performance of the full pupil, residual fitting error, transient settling, stroke limits, command saturation and deadline misses. Compare gains and degradations against S1 and S2 and report S4's increment over S3. At each delay run turbulence-only/noiseless, flat-wavefront/noise-only and combined trials with fixed gains. Record nonlinear interactions and any separately refitted policy. Keep P2 forecasting, horizon inference and P4 science results as separate endpoints. [Delay and noise transfer](https://arxiv.org/pdf/1009.1581#page=21)


## Experiments A–E for multi-ring performance

Use circumferential candidate sites. The 80/110/140 m, 4/6/8-station geometry with apertures 0.5/0.8/1.0 m is a software fixture; its heterogeneous diameters must be declared whenever it is used. Use common atmospheric, guide-sky and exogenous noise realizations, optical targets, observation opportunities and controller timing within each paired comparison. Cache stable per-node random streams across subsets. Report per-ring installed, enabled, visible, acquired and actually used counts as a function of time. Retain runs with no external data.

| ID | Design | Readout |
| --- | --- | --- |
| MR-A | Nest the inner ring, inner + middle and all three. In the example the installed totals are 4, 10 and 18. Repeat with equal helper apertures and report availability. | Total gain as hardware and placement change together. Isolate placement and ring count using MR-D. |
| MR-B | Sweep ring radii individually and jointly under fixed node count, helper aperture, guide-selection rules and multiple wind speeds/directions. Separate geometric travel time from available sample age. | Conditional WFE-variance reduction and useful-horizon curves versus radius and layer wind. Score the strongest validation layouts on held-out episodes. |
| MR-C | Cross main diameters 8.2, 12 and 39 m with helper diameters 0.3, 0.5, 0.8 and 1.0 m and a mixed-aperture configuration. Hold lenslet count or physical lenslet pitch fixed in separately labelled runs. Recompute photon collection, illuminated lenslet fractions, slope response/noise, footprints and target calibration. | Compare S3 with S2 within each main aperture in nm and fractional MSE. Across apertures report retained physical and normalized spatial bands. Repeat with fixed source brightness/exposure and with matched detected photons to separate spatial support from flux. |
| MR-D | Match installed counts first, for example 12 on one ring, 6+6 on two and 4+4+4 on three, with the same inventory of optics/detectors. Separately match an explicit hardware budget. Under photon-constrained comparisons declare the exposure, allocation rule and the measured total. | Report gain per installed and used node, detected photons per exposure, cost range, gain per cost and the gain–cost frontier. Include a main-only baseline. |
| MR-E | Rotate the wind relative to the installed rings and combine irregular guide-star fields, 3D blockage, partial outages and wake crossing. Evaluate clear/blocked stars and contaminated yet valid sensor frames. | Per-ring availability, missed deadlines, outage duration, degradation in gain, and recovery under gating or guide reselection. |

For the cost experiment, sum a declared per-node optics/WFS/mount cost, pad and infrastructure costs, and any shared costs. Publish source and uncertainty for each coefficient or label it as a synthetic unit-cost assumption. Include guide and detector throughput, sky flux, exposure and valid photon counts. Equal installed count alone does not equalize photon budgets or infrastructure costs. Select layouts on training/validation only; test the frozen candidates against simpler layouts, including those with fewer rings. Report negative gains and cost ranges for which the ranking changes.

## Experiments A–E for site physics and closed-loop failures

| ID | Design and verification | Output |
| --- | --- | --- |
| SITE-A | Exercise 0, 2, 4, 6, 8 and 12 nodes, custom angles, mount heights, partial enablement, node overrides and a fourth ring. Check unique stable IDs, radius and azimuth, independent atmospheric layer count and placement rejection inside buildings. | Top-view layout with physical exclusions, rings, apertures, active subsets and registration identities. |
| SITE-B | On the same candidate sky, enable geometry in stages: clear sky, enclosure, enclosure plus buildings, then optional terrain and moving slit/shutter. Check tangencies and low/high elevations at the same azimuth; filter visibility before guide assignment. | Per-station sky masks, visible and blocked guide directions, solid-angle-weighted sky coverage of the array and usable guide-star fraction by target and time. |
| SITE-C | Share one atmosphere across wake off, wake present but ignored, wake present with known covariance (oracle), and causal gating/weighting. Sweep ground wind independently of layer winds. Trace an upwind-mounted station whose ray crosses the plume, and a downwind station whose ray clears it. | Path lengths, wake-induced WFS bias/variance, affected-node fraction, RMSE, incremental gain and recovery relative to ignored contamination. |
| SITE-D | Optimize allowed circumferential pads, radius/azimuth, guide choice, aperture and node count under terrain, building, photon and cost constraints. Score expected performance across wind and multilayer conditions. | Feasible layouts and validation-selected gain–cost frontiers with independent confirmation; budget and wind sensitivity. |
| SITE-E | Inject plausible but contaminated telemetry, detector faults and abrupt wind changes. Test missing, delayed and stale data, all-helper outage, return from fallback, clipped commands and constrained predictor weighting. | Paired residual WFE, excess DM stroke and saturation, noise amplification, stability, temporal PSD and PSF halo relative to S1/S2. Replay the signed zero-innovation and forecast-disabled calibration checks. |

Tag each measurement with its geometric visibility, star/flux status, detector validity, wake score and fault state. Report sky visibility with the sky region and sampling weights, eligible stars per catalog/time, and wake incidence among admitted rays. For sensor contributions, compare the full array with the same array minus one station or ring on common eligible issues, including the operational fallback. Correlated stations can have overlapping contributions. Retain total gain and per-node averages as separate outputs.
