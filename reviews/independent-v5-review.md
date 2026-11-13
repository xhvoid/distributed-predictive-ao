# Independent review v5: Distributed Upwind Wavefront Sensing for Predictive AO

**Date:** 13 November 2026 · **Reviewer:** independent; took no part in the design or implementation · **Disciplines:** adaptive optics, atmospheric turbulence, statistical estimation, scientific computing · **Evidence:** [`reviews/evidence/v5/`](evidence/v5/)

**Revised 13 November 2026.**
- §7 is redesigned: senders upwind only, the main WFS of an enclosed telescope as receiver, several stars per sender, and 1–2 m senders.
- The fixed 0.3 / 0.1 correlation gates are replaced by a registered minimum conditional skill. This follows the critique in [`adjudication-v5.md`](adjudication-v5.md), which assessed the earlier §7.
- The enclosure point is added to J1 and F2, and the helper-aperture point to F4.
- New evidence: `aperture_scales.py` and `star_counts.py` (Gaia DR3 star and star-pair counts).
- The SLODAR method (Wilson 2002), on which the §7 sender relies, was checked against the paper. Its altitude-range, photon and exposure limits now constrain the sender design.
- The earlier §7 used free-standing 0.5 m stations with a downwind receiver. It is replaced, not kept.
- **Second revision, same day.** All other verdicts of the first-round adjudication are now folded in. I accept every correction and dispute none. §9 lists each verdict, my response and where the text changed. The main corrections:
  - the signal-switch sign follows from theory only at 10 ms;
  - the gain sensitivities are not an additive partition;
  - my interpolated horizon crossings are replaced by the adjudication's root-solved values;
  - the band-lifetime result qualifies the exterior collapse;
  - several numbers are corrected (19.94%, 16.18%, the F9 signs, the reproduction tolerances).

**Material examined.**
- Top-level and design docs: README; `docs/distributed-predictive-ao-architecture.md`, `docs/simulation-roadmap.md`, `docs/p0-inflow-intervention.md`.
- Research notes: `research/array-site-literature-index.md`, `research/distributed-sensing-weather-ocean.md`.
- Code and configs: `src/dpao/`, `tests/`, `configs/examples/`.
- P0 artefacts: `experiments/fixed_sector_pilot.*` and `experiments/p0_inflow*`.
- Reviews v3 and v4.

I treated the documents and the earlier reviews as claims to test.

**Constraints observed.**
- No reviewed code, configuration or published result was modified.
- New files are this report, a one-page conclusion (`independent-v5-conclusion.md`), the scripts and outputs in `reviews/evidence/v5/`, and, added later, a summary for adjudication, a recommendations list and an adjudication prompt.
- The project folder is not a git repository, so provenance rests on the SHA-256 values recorded in `experiments/p0_inflow_results.json`. They match the current source files, protocol and NPZ.

---

## Three direct answers

**1. Which claim is most reliable?**

The P0 numbers are exactly what the stated model implies.
- **Independent reproduction.** I wrote a forward model, region integrator and scorer that import no project code, and regenerated the draws.
  - With the project's 2-node shutter rule, my rescore covers the 500 ms lead only. It reproduces every per-episode risk there to ≤ 1.2 × 10⁻⁵ relative error and the entry-region contrast to the printed digit (−197.72 nm²). The paired population difference agrees to 0.0003 nm² and the arm risks to 0.011 nm².
  - With 4 shutter nodes, my rescore covers all five leads, with per-episode differences ≤ 4 × 10⁻⁴ relative (F9).
  - The adjudication's independent replay covers all leads, regions and arms with the 2-node rule, to ≤ 3.1 × 10⁻⁷ relative per episode.
- **What holds in the toy model.** The model has one frozen ground layer and a known prior and wind. The narrow upwind sector lowers 500 ms forecast error relative to main-only: 11.6% whole pupil and 18.2% entry region (population values with refined area integration; 11.66% / 18.21% with the pilot's own 96 × 32 scoring rule).
- **The gain is directional.** Mirroring the same stations downwind removes it: 0.11% / 0.01%. The mirror is only approximately a wind reversal, because edge-lenslet ownership breaks the reflection symmetry for 383 of 3,209 pupil samples. A true wind reversal at the fixed pads gives 0.009% on the 500 ms entry region, against 0.008% for the mirror (adjudication).
- **The geometric null holds exactly.** A ground-layer helper on the 65 m ring with ≤ 3 s of history covers none of the future pupil at any lead ≤ 500 ms.
- **Grades:** A for the arithmetic and the geometry; B for the toy-model gain.

**2. Which claim is most easily misread?**

The same-geometry "signal switch" result: −19.42% share of array gain, and "all 15 lead–region combinations showed a net error penalty" (README L25; `docs/p0-inflow-intervention.md` L5–7, L43, L65).
- **The likely misreading.** It reads like a measurement of how much directly sensed upwind air contributes to prediction. It is not.
- **The arms are not information-nested.** The "blind" arm is an oracle instrument: it sees the helper data with the injected slopes removed. That is a legitimate numerical intervention, but no physical sensor can do it. Non-nesting alone fixes no sign.
- **At 10 ms the sign follows from theory.** No mark has reached the scored pupil, including its whole-pupil piston reference, so visible is a garbled version of blind. The population difference is therefore ≤ 0 for every amplitude, and strictly negative in this geometry at positive amplitude. The three measured 10 ms intervals agree with that, as a finite-sample result.
- **At 100 and 500 ms the sign is a computed outcome.** It depends on the amplitude. On the physical entry region at 100 ms it flips between 100 and 200 nm/m (root ≈ 153 nm/m under the registered 2-node rule); at 500 ms it flips between 400 and 800 nm/m (≈ 532 nm/m).
- **At 500 ms the injected component is tiny.** It holds 0.14% of the main-only entry-region error. Its recovery equals 0.75% of the main→visible gain. That is a component comparison inside the synthetic experiment, not a causal share.
- **It cannot decompose the earlier layout gain.** The project concedes this.

A close second: "500 ms" in P0 is a forecast lead in a frozen toy model. It is not a demonstrated useful horizon and not an RTC latency.

**3. Is the evidence sufficient for the next phase?**

*For the next simulation phase: yes.* That phase needs a physical multilayer prior, a realistic main WFS and decorrelation. The P0 code is reproducible, and the toy shows a real, transport-specific information channel.

*For claims of horizon extension, closed-loop science gain or an installable array: no.* Under the project's own decorrelation model M14 (`architecture` L430), my exact calculations give the following.
- **Horizon extension is small even with an oracle estimator.**
  - On the registered leads (10–500 ms), both arms stay above the skill threshold, so both horizons are right-censored at 500 ms.
  - On my exploratory lead grid the narrow sector extends the useful horizon by 0 ms.
  - The adjudication's root-solved population crossings give extensions of 1–140 ms for single coherence times of 0.25–4 s, and 111 ms (whole) / 185 ms (entry) under frozen flow.
  - These are population values with no sampling error.
- **The installable exterior sector loses its gain quickly, if all informative scales decorrelate together.** This is a 65 m sector outside the 117 m auxiliary building.
  - Its 500 ms entry-region gain falls from 20.5% (frozen flow) to 1.5% at a single comoving coherence time t_c = 4 s, and to 0.14% at t_c = 2 s.
  - With band-specific lifetimes it can survive. If the 2 m spline band decorrelates in 1 s while the 5 m band keeps 10 s, the gain is 4.95%; with the 5 m band frozen, 13.9% (adjudication).

The next phase should therefore depend on measured comoving coherence, not on more frozen-flow simulation (§7). The measurement should cover air between the enclosure top and a few kilometres, at installable baselines, with the main beam of an enclosed telescope as the receiver.

---

## 1. Evidence grades and the four judgments

| Grade | Meaning |
|---|---|
| **A** | Derived independently and reproduced numerically with code that does not import the project |
| **B** | Holds in the project's toy model (single frozen ground layer; known prior, wind, positions and pointing); verified independently; transfer to real conditions untested |
| **C** | Plausible from theory or literature; not tested in project data |
| **D** | Not supported by present evidence, or contradicted by the calculations here |

### J1. When can the auxiliary array directly sample air that will later enter the science path?

**Derivation.** The geometry follows roadmap L125. Define:
- h: the layer height;
- v: the frozen layer velocity;
- b: the station baseline;
- θ_aux: the station's guide direction;
- a: the age of the exposure end before issue;
- T_exp: the exposure length;
- θ_main and τ: the main guide direction and the forecast lead.

A parcel seen by the station then lands, relative to the centre of the future main footprint, at

  x = b + h(θ_aux − θ_main) + v(a + τ + s),  s ∈ [0, T_exp].

I checked the sign against the code. P0 samples the field at y + V(age + f·T) (`fixed_sector_pilot.py` L120–131) and scores the target at y − Vτ. The helper sees new air only if all four of these hold:

1. **x lies in the entry crescent.** That is, inside the future pupil (radius R) but outside the transported main-pupil history. For small Vτ the crescent's area fraction is ≈ 2Vτ/(πR). With V = 10 m/s and R = 19.5 m that is 0.33% at 10 ms and 16.3% at 500 ms; I reproduced the published areas to 10⁻⁴.
2. **The geometry lines up with the wind.** Along the wind, |b_∥| − R − r_h ≤ V(a + τ), where r_h is the helper radius. Across the wind, |b_⊥ + h Δθ_⊥| < R. The station must lie within about R/|b| radians of the upwind direction.
   - These are necessary one-dimensional bounds, not the exact test. The exact test is a vector one: intersect the transported helper footprint with the future pupil, then subtract the transported main history (adjudication). Off-axis and crosswind shifts must be handled jointly, and a tangent contact has zero area.
3. **The parcel stays correlated over a + τ.** This is the frozen-flow assumption; see J2 and F2.
4. **For h > 0, the guide-angle term moves the sample point.** h Δθ is tens to hundreds of metres; 4 mrad at 10 km is 40 m (README L29). Only a shared guide direction samples every layer at b, and then each layer has its own transit time |b|/V_l.

These are three different kinds of condition: footprint intersection (1–2), survival of the information over a + τ (3), and alignment of each layer (4). Meeting one says nothing about the others.

**Zero-coverage case (recomputed).** Take the exterior 65 m ring, a ground layer at V = 10 m/s, the oldest exposure ending 2.999 s before issue, and τ = 0.5 s.
- The aligned station's parcel lands at y = −65 + 10 × 3.5 = −30 m. Its top edge is at −29.75 m, 10.25 m short of the pupil edge at −19.5 m.
- First contact needs a + τ ≥ (65 − 19.5 − 0.25)/10 = 4.525 s.
- My 1 cm raster (`geometry_check.json`) gives zero coverage at all five leads, as published.
- These are geometric bounds, independent of how long turbulence stays coherent.
- Longer history does not help every station. The two end stations at ±18° sit 20.09 m off the wind axis, more than the 19.75 m sum of pupil and helper radii, so in this wind they can never overlap the pupil (adjudication).

**Positive-coverage case (recomputed).** Take the narrow 20.2 m sector at 500 ms.
- Helper footprints that land in the crescent, and were never in the main history, cover 0.262% of the pupil. That is 1.61% of the 16.28% crescent; published 0.2625%, agreement ≈ 0.001 pp.
- At 10 ms, 0.0255% of the pupil (7.8% of the crescent) is covered, by the 50 ms-old exposures. I had expected zero here and was wrong.
- The radially shifted 23.6 m arm has no new coverage from 10 to 250 ms, yet it improves the forecast. That improvement reaches the target through spatial covariance, without any direct footprint overlap.

**Physical area vs subaperture coverage vs recoverable phase.**
- Each helper is one 0.5 m lenslet giving two absolute average slopes per exposure.
- Over the ≈ 195 m² crescent at 500 ms, the whole sector supplies 16 numbers per exposure.
- Phase in the crescent can be recovered only through the prior covariance, and only up to piston.
- If common tilt is rejected, the helpers contribute nothing (architecture L439).
- Absolute tilt from a separately mounted telescope carries that mount's tracking and wind-shake error (Martin 1987, §I). P0 sets this error to zero.

**Dome, multilayer winds, guide stars and frozen-flow failure.**
- *Dome and building.* ESO lists a 93 m dome and a 117 m auxiliary building (roadmap L127). The P0 sector at 20.2 m is therefore virtual; README L7 says so. Any installable station sits beyond about 60 m, a transit of at least 4 s at 10 m/s and 2 s at 20 m/s.
- *Which near-ground air reaches the main beam.*
  - The main beam passes through the air inside the enclosure, then through free air above the enclosure top. The enclosure top is 80 m in the example config (`configs/examples/multi-ring.yaml` L19).
  - A ground-level helper outside the enclosure looks through the surface layer at its own pad. That air flows around the enclosure or into its wake, and it does not enter the main beam as such.
  - Conversely, in-dome and mirror seeing enter the main beam, and no helper can see them.
  - So for air below the enclosure top, the premise "upwind air arrives later" fails. P0's single h = 0 layer hides this, because in P0 the helper and the main beam look through the same field.
- *Multilayer winds.* With different wind directions per layer, a fixed sector is upwind for one layer at most. For the others the geometry is crosswind or downwind, where the toy gain is ≈ 0 (J2 table).
- *Guide stars.* Station guide stars are only validated as fields (`layout.py` `_guide_plan`, L244–264). Sky visibility and availability are design items (SITE-B).
- *Frozen-flow failure.* See J2 and F2.
- *Dome wake.* Designed (architecture L165, `configs/examples/multi-ring.yaml` `dome_wake`) but ignored by the code. `generate_layout` reads `auxiliary_array`, `site` and `sky` (`layout.py` L293, L306–311). No code reads `atmosphere`, `dome_wake` or `study`. The config's wake is 100 m long with `decorrelation_s: 0.15` (L93–104), so a station downwind of the enclosure would sit inside it.

**Tested in simulation data vs design only.**
- *Tested:*
  - one zenith guide;
  - one frozen ground layer;
  - a northbound 10 m/s wind;
  - perfect pointing;
  - virtual stations at 18.5–23.6 m;
  - the exterior 65 m null.
- *Design only:*
  - multilayer winds and slant geometry;
  - guide-star availability;
  - dome wake;
  - the split between the helpers' surface layer and the main beam's in-dome and above-enclosure air;
  - decorrelation;
  - an installable exterior layout with history long enough to reach the pupil.

**New check.** An exterior 65 m upwind sector, outside the building, reaches the 500 ms crescent if its history extends to ≈ 4.2 s. In frozen flow it then cuts entry-region MSE by 20.5% (`decorrelation_study.json`). That gain disappears under decorrelation (F2).

**New check: the height band in which helpers are not redundant.**
- *Lower edge.* Below the enclosure top, a ground helper's air does not reach the main beam (above).
- *Upper edge.* High layers can be previewed by the main telescope itself.
  - Suppose an off-axis WFS of the main telescope has a guide source at angle θ in the upwind direction. It samples layer h at a horizontal offset hθ from the on-axis footprint.
  - Once hθ ≥ Vτ, it already sees the air that will enter the pupil at lead τ, provided the layers are separated tomographically.
  - At τ = 0.5 s and θ = 5′, the ceiling Vτ/θ is 3.4 km at 10 m/s and 6.9 km at 20 m/s. At θ = 7.5′ it is 2.3 km and 4.6 km. At θ = 2′ it is 8.6 km at 10 m/s (`aperture_scales.json`).
  - θ is limited by the main telescope's field and by the off-axis guide sources available there. A smaller θ raises the ceiling.
- *The niche.* The helpers' own niche is therefore the band from the enclosure top up to roughly Vτ/θ, a few kilometres.
  - How much turbulence lies in that band depends on the site.
  - The config's own two-layer profile (L89–90) puts 65% of the turbulence at 100 m, inside the band, and 35% at 10 km, above it.
  - Helpers with inward-steered sightlines can also reach high layers sooner. The adjudication gives an example: 0.26 s to edge contact for a 10 km layer at 20 m/s (`adjudication-v5.md`). Above Vτ/θ, however, they compete with the main telescope's own off-axis WFS. Their unique value there depends on whether the main telescope lacks guide sources at that angle.

**Grades.**

| Statement | Grade |
|---|---|
| Geometric conditions and both recomputed cases | A |
| What an installable exterior array would see under frozen flow | B |
| Multilayer, guide-star and dome conditions | C (design only) |
| That a ground helper's surface-layer air reaches the main beam | D (the enclosure diverts it; physical argument, not computed) |
| Helpers are non-redundant only from the enclosure top to ≈ Vτ/θ | C (the geometry is exact; the turbulence share of the band is site-specific) |

### J2. How much future-wavefront information do the auxiliary data add, given the main WFS history?

Exact population MSE reduction relative to main-only, with the P0 prior and the 8×8 main WFS. Each cell gives whole pupil / entry region in % (`pop_layouts.json`).

| Arm (8 × 0.5 m) | 10 ms | 50 ms | 100 ms | 250 ms | 500 ms |
|---|---|---|---|---|---|
| Narrow 36° sector, 20.2 m, upwind (registered arm) | 3.96 / 17.39 | 4.33 / 19.58 | 5.05 / 22.34 | 8.67 / 25.55 | 11.63 / 18.21 |
| Same stations mirrored downwind (≈ wind reversed; see the transport bullet below) | 0.69 / 0.02 | 0.59 / 0.02 | 0.48 / 0.02 | 0.28 / 0.01 | 0.11 / 0.01 |
| Same sector, crosswind | 0.96 / 1.00 | 0.95 / 0.89 | 0.92 / 0.76 | 0.79 / 0.50 | 0.50 / 0.29 |
| In-pupil control, 18.5 m, upwind side | 4.86 / 13.64 | 5.07 / 12.92 | 5.31 / 11.56 | 5.38 / 6.35 | 3.87 / 2.43 |
| In-pupil control, downwind side | 1.50 / 0.03 | 1.36 / 0.03 | 1.14 / 0.02 | 0.47 / 0.01 | 0.14 / 0.00 |
| Uniform ring, 20.2 m | 1.86 / 6.52 | 1.95 / 7.34 | 2.17 / 8.46 | 3.72 / 11.03 | 5.86 / 9.63 |
| Wide 110° sector, 20.2 m | 3.39 / 19.53 | 3.79 / 21.83 | 4.58 / 24.69 | 8.84 / 29.22 | 13.76 / 23.17 |
| Narrow sector at 23.6 m | 2.97 / 11.56 | 3.20 / 12.53 | 3.62 / 13.82 | 6.21 / 17.76 | 14.70 / 25.47 |
| 65 m ring, 3 s history | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 |

**Sensitivities of the gain.** The items below are separate experiments, not an additive partition. The same helper datum can act through several of them at once, so their effects cannot be summed or turned into shares. Only adding or removing rows at fixed truth and design is information-nested (adjudication).
- **Where the improvement falls.** Only 1.61% of the 500 ms crescent lies inside the swept helper footprints. Integrating the pointwise MSE reduction shows that 1.46% of the entry-region improvement falls inside those footprints and 98.54% outside (adjudication, main-only → narrow, common whole-pupil piston). This is a partition by target location, not by mechanism.
- **Prior.** The size depends on the constructed spectrum. The narrow arm's 500 ms entry gain is 18.21% with the published two-scale prior, 14.27% with 2 m + 10 m pitches, and 10.98% with the 2 m component alone (`pop_prior.json`).
- **Direction.** The downwind and crosswind mirrors are ≈ 0 on the entry region at every lead. A true fixed-pad wind reversal confirms this: 0.009% on the 500 ms entry region, against 18.21% upwind (adjudication). This supports directionality in the toy. It does not assign every upwind improvement to direct observation of the arriving parcel.
- **Non-directional background correlation.** The downwind arm still gains 0.69% on the whole pupil at 10 ms. This is spatial correlation with air near the trailing edge, independent of transport.
- **In-pupil resolution.** The in-pupil control gains up to 4.9% (whole) because the main lenslet pitch is 4.875 m. With a finer main WFS its whole-pupil gain shrinks: 0.27% at 10 ms and 0.12% at 500 ms with 32×32 (F5). The shrinkage depends on lead and region: at 10 ms the 16×16 in-pupil arm still gains 2.98% on the entry region. The upwind arm's long-lead gain survives at 32×32 (12.4% / 13.8% at 500 ms), but its short-lead gain shrinks: 0.38% / 4.50% at 10 ms.
- **Tomographic separation.** With one layer this cannot be tested, and it is not assessed.
- **Decorrelation (new).** Under M14 with a single t_c = 1 s, the narrow arm's 500 ms entry-region gain falls from 18.3% to 3.1%; whole pupil falls from 13.9% to 0.7% (F2). If only the 2 m spline band decorrelates in 1 s and the 5 m band keeps 10 s, the entry gain stays at 10.3% (adjudication).

**Grades.**

| Statement | Grade |
|---|---|
| Transport-specific information exists under frozen flow | B |
| Its size (depends on prior, main WFS sampling and coherence time, none calibrated) | C |
| Where the improvement falls (inside vs outside the swept footprints) | B (location partition) |
| Attribution of the gain to mechanisms (direct sampling, covariance, resolution) | D (not identified by any P0 contrast) |
| Tomographic separation | D (untested) |

### J3. Do the experiments demonstrate an extension of the effective prediction horizon?

These are three different quantities.

- **(a) An error difference at 500 ms: shown in the toy.**
  - Grade A for the arithmetic, B for the model.
  - Narrow vs main-only, published 256-episode MC: 12.29% whole / 19.94% entry. Population value: 11.63 / 18.21 with refined area integration, 11.66 / 18.21 with the pilot's 96 × 32 scoring rule.
- **(b) A continuous useful prediction window: not shown.** Grade D.
  - *Under the project's own rule both arms pass at every registered lead.* The rule is h_use with skill > 0.05 relative to the telemetry-free reference (roadmap L175).
    - In the population limit the lowest entry-region skills occur at 500 ms: 0.639 for main-only and 0.705 for narrow (8×8 main WFS; `horizon_reference.json`).
    - The adjudication added the finite-sample check that I had not done. A retrospective one-sided joint bootstrap on the 256 paired episodes, over both arms, both regions and all five leads, gives a lowest simultaneous lower bound of 0.6174, far above 0.05.
    - Both horizons are therefore right-censored at 500 ms, so P0 cannot show an extension. The missing crossing is a property of the published window, not of the model.
  - *Without boiling, the horizon is long.* Under frozen flow the population crossings lie at 3,776 → 3,888 ms (whole) and 3,701 → 3,886 ms (entry), main-only → narrow (adjudication). The ≈ 3.9 s pupil-diameter transit is close to these values but is not a cutoff: the target covariance, history, threshold and geometry all set the crossing.
  - *With decorrelation, t_c sets the horizon.* I evaluated the rule in the population limit under M14 on an extended grid (`horizon_decorrelation.json`). The horizon scales as h ≈ 1.0–1.4 t_c for t_c ≤ 1 s.
  - *The narrow sector adds 0 ms on my exploratory grid {10, 100, 250, 500, 750, 1000, 1500, 2000, 3000} ms for every t_c.*
  - *Continuous crossings.* My earlier version gave crossings interpolated between grid points (log skill, linear in lead). The script neither implemented nor saved that interpolation. The table below replaces it with the adjudication's root-solved population crossings: the first bracketed root of skill = 0.05, with the registered four exposure ages and each region's own lead-dependent reference (`evidence/adjudication-v5/coherence_check.json`). Times are in milliseconds.

| Single t_c | Whole pupil: main-only → narrow | Δh | Entry region: main-only → narrow | Δh |
|---|---:|---:|---:|---:|
| 4 s | 2,897.8 → 2,955.3 | 57.5 | 2,245.4 → 2,385.1 | 139.7 |
| 2 s | 2,106.3 → 2,135.2 | 29.0 | 1,563.0 → 1,643.6 | 80.6 |
| 1 s | 1,279.9 → 1,292.4 | 12.5 | 1,006.4 → 1,051.8 | 45.4 |
| 0.5 s | 697.0 → 701.6 | 4.7 | 604.5 → 626.3 | 21.9 |
| 0.25 s | 358.7 → 359.8 | 1.1 | 336.3 → 344.6 | 8.3 |
| Frozen | 3,776.3 → 3,887.8 | 111.4 | 3,700.9 → 3,886.1 | 185.2 |

  - These are oracle population values with no sampling error and no confidence interval. They describe the toy model, not a measured crossing.
  - How many episodes a measured crossing shift would need is a power calculation. It needs paired curves, local slopes, temporal correlation and a registered minimum effect. I have not done one, and my earlier statement that far more than 1,024 episodes would be needed had no such basis.
- **(c) Real RTC/DM latency: not addressed.** Grade D.
  - P0 has no DM, RTC or servo.
  - The architecture keeps forecast lead, sample age and command latency apart (L29), which is correct.
  - At a 2 ms servo lag, the newly entering area is 2Vτ/(πR) ≈ 6.5 × 10⁻⁴ of the pupil. Outside that sliver, the main WFS history already holds the same air.
  - Area alone does not bound the WFE reduction (adjudication). A helper can add information about a controllable mode that main telemetry leaves poorly constrained, even where the observed areas overlap. Conversely, a directly observed patch can carry little controllable variance.

### J4. Closed-loop science performance and an installable array

There is no closed-loop, DM, RTC, science-image or site evidence. **Grade D.**

The building blocks exist in part. The pinned donor exposes native DM, interaction-matrix and feedback interfaces. The pilots implement their own SH forward model, population predictor, scoring and packet selection in `experiments/`. What is missing is a timed predictive increment fed into the calibrated main loop, and its verification: feedback-only parity, command sign and latency, no double correction, controllable-mode WFE, stability, and PSF or Strehl on each arm's own closed-loop residuals.

Every current conclusion rests on these unverified assumptions:
1. The exact prior covariance is known (oracle LMMSE: `fixed_sector_pilot.py` L280–281; `p0_inflow_model.py` L165–179).
2. Wind speed and direction are known and constant.
3. There is one frozen ground layer with no decorrelation.
4. Helper absolute pointing is perfect, with no mount jitter and no common-tilt rejection.
5. Noise is Gaussian centroid noise with 400 e⁻ guaranteed per exposure, on a common zenith guide.
6. The stations are virtual, inside the building envelope.
7. The target is raw piston-removed OPD, not the DM-controllable subspace that roadmap L171 requires.
8. There is no feedback loop, so there is no interaction with the main integrator, no latency and no fusion.

A co-pointed, installable ground-layer array needs comoving coherence of several seconds, at the informative spatial scales, for the air above the enclosure top (F2). No cited measurement supports or rules this out. Inward-steered sightlines to higher layers have shorter transits (J1) and remain untested.

---

## 2. Findings ranked by impact

Categories: **IE** implementation error · **MA** model assumption · **SI** statistical interpretation · **UE** unverified engineering.

### F1. The project's central question is not answered, and P0 cannot answer it. (SI + MA; high impact)

- **Claim.** Upwind sensing can "supply useful lead of tens to hundreds of milliseconds" (architecture L29). The research question lists "useful look-ahead" as a planned readout (architecture L4).
- **Location.** Roadmap L175 (h_use rule); README L5–19; `experiments/fixed_sector_pilot.py` L220–329.
- **Independent evidence.**
  - Under the registered rule, both P0 arms pass at every registered lead and are right-censored at 500 ms (`horizon_reference.json`; lowest simultaneous lower bound 0.617, adjudication).
  - The missing crossing is a property of the published 10–500 ms window. The same synthetic model can be evaluated beyond it: under frozen flow it crosses near 3.7–3.9 s, with an extension of 111 ms (whole) and 185 ms (entry).
  - Under M14 decorrelation with an oracle estimator, the extension is 0 on my exploratory grid and 1–140 ms in root-solved crossings, while h itself is 0.34–2.96 s and scales with t_c (J3 table).
  - The horizon depends mainly on t_c, much less on geometry.
- **Impact.** Frozen-flow P0 results cannot support a horizon-extension claim. Even in the favourable population limit, the extension is a small fraction of the horizon.
- **Fix.**
  - Keep the registered 10–500 ms prefix as reported.
  - For a new experiment, add decorrelation with registered t_c scenarios, by spatial band.
  - Extend leads past the crossing, with well-bracketed crossing intervals.
  - Report continuous crossings with simultaneous paired bands on fresh confirmation episodes, and size the experiment with a power calculation.

### F2. The gain depends critically on comoving coherence; installable exterior arrays need long coherence times at the informative scales. (MA; high impact)

- **Claim.** An exterior or installable ring could provide preview. The project treats this as open but plans P2 layouts on frozen flow first (roadmap L139–158, L188).
- **Location.** Architecture L430 (M14); roadmap L188.
- **What "coherence" means here.**
  - It is the *comoving coherence time* t_c. It is not the Fried parameter r₀, the spatial coherence length of the wavefront at one instant.
  - The idea: follow one parcel of air as the wind carries it, and ask how long its turbulent pattern stays recognizable. Under frozen flow (Taylor's hypothesis) the pattern is translated unchanged, which means t_c = ∞. Real turbulence also evolves as it travels ("boiling").
  - M14 writes the correlation of the same parcel after a time Δt as ρ(Δt) = exp(−Δt/t_c). The along-wind distance over which the pattern stays recognizable is then L_c ≈ V·t_c.
  - Upwind preview needs the transit time |b|/V from station to pupil to be not much longer than t_c; otherwise the air has changed beyond recognition by the time it arrives.
  - Worked example: a 65 m baseline at 10 m/s gives a 6.5 s transit. With t_c ≈ 0.75 s (my reading of Guesalaga et al. 2014, below), and if the exponential held at every scale, ρ = exp(−6.5/0.75) ≈ 2 × 10⁻⁴.
- **Independent evidence.** `decorrelation_study.json` uses exact LMMSE with matched t_c and AR(1) decorrelation applied to every spline coefficient, which is M14's ρ = exp(−Δt/t_c). History ages run to 4.2 s. Entry-region MSE gain at 500 ms:

| t_c | ∞ | 10 s | 4 s | 2 s | 1 s | 0.5 s | 0.25 s |
|---|---|---|---|---|---|---|---|
| Narrow 20.2 m (virtual) | 18.3% | 14.1% | 10.2% | 6.5% | 3.1% | 0.95% | 0.12% |
| Exterior 65 m sector, upwind | 20.5% | 6.9% | 1.5% | 0.14% | 0.00% | 0.00% | 0.00% |
| Exterior 65 m sector, downwind | 0.01% | 0 | 0 | 0 | 0 | 0 | 0 |

- **Band-specific lifetimes change the exterior result (adjudication, independent calculation).** Give the 2 m and 5 m spline bands separate coherence times. Entry-region gain at 500 ms, eight narrow-sector helpers, histories to 4.2 s:

| t_c, 2 m band / 5 m band | Narrow 20.2 m (virtual) | Exterior 65 m sector |
|---|---:|---:|
| frozen / frozen | 18.25% | 20.50% |
| 1 s / 1 s | 3.13% | 0.001% |
| 4 s / 1 s | 4.28% | 0.11% |
| 1 s / 4 s | 7.90% | 1.14% |
| 1 s / 10 s | 10.28% | 4.95% |
| 1 s / frozen | 12.60% | 13.87% |

  - So the exterior collapse holds when both informative bands lose coherence quickly. It does not hold as a general claim that a site needs one particular lifetime: long-lived large-scale structure can carry information even when finer structure evolves fast.
  - None of these lifetimes is calibrated at any site.
- **Model caveats (adjudication).**
  - The scripts shutter-average the spatial transport but evaluate the temporal factor at the exposure end. Across a 1 ms exposure the exponential factor changes by about 0.4% at t_c = 0.25 s and about 1% at 0.1 s. That bounds the factor, not the risk.
  - Fixed spline bands with independently evolving coefficients are only an analogue of the Fourier-domain M14 in architecture L430. They have no von Kármán PSD, no Fourier-mode evolution and no measured band lifetimes.
- **Literature on ground-layer coherence:**
  - *Guesalaga et al. (2014), §4.3, Fig. 13.* GeMS ground layer at 8.8 m/s: correlation-peak energy falls with slope −1.33 s⁻¹ on linear axes.
    - The paper did not fit an e-folding time. Matching the initial slope to an assumed unit exponential gives about 0.75 s. A straight line with that slope reaches 1/e at 0.475 s.
    - It was measured only within the 8 m pupil-crossing time.
    - Its data reduction removes each WFS's global tilt, whereas a one-lenslet helper records absolute tilt.
  - *Schöck & Spillar (2000), Table 1 and note a.* Thresholds of the cumulative autocorrelation in seven datasets from 1.5 m and 3.5 m telescopes: t₉₀ of 14–48 ms and t₅₀ of 60–261 ms. Most datasets show several layer velocities, so these thresholds cannot be assigned to one layer moving between helpers.
- **Caveat: scale.**
  - M14 applies one t_c to all spatial scales. Real decorrelation depends on scale, and large structures plausibly evolve more slowly. The single t_c may therefore be pessimistic for large scales; the band table above shows how much.
  - It is less pessimistic for what a 0.5 m helper actually measures. In a von Kármán field with L0 = 25 m (the config value, `multi-ring.yaml` L92), only 31% of a 0.5 m tilt's variance comes from periods above 5 m. Its median period is 2.9 m (`aperture_scales.json`; F4).
  - A scale-dependent t_c would therefore help larger senders more than 0.5 m ones.
  - The recommended experiment (§7) measures coherence at the relevant scale and height instead of assuming it.
- **Which air's coherence matters.**
  - Only air above the enclosure top reaches the main beam (J1).
  - The relevant t_c is therefore the comoving coherence of that air between an upwind station and the main beam, including its passage over or past the enclosure.
  - Free-field coherence between two ground stations measures something else. A station downwind of the enclosure would also sit in its wake. The config's wake is 100 m long with `decorrelation_s: 0.15` (L93–104), and no code reads it.
- **Impact.**
  - If all informative scales lose coherence in about 1 s, an installable co-pointed ring adds essentially nothing at 500 ms, and the 20.2 m virtual sector adds ≈ 3%.
  - If the large-scale band persists for 10 s or more, the 65 m sector keeps 5–14%.
  - The decision therefore turns on band-specific coherence, which no cited measurement provides.
- **Fix.**
  - Keep pure translation as a numerical endpoint.
  - Predeclare matched and mismatched lifetimes by spatial band and layer, and use observed short-lag slopes only as constraints on the observables they measured.
  - Gate P2 layout ranking on coherence that is measured for the air between the enclosure top and a few kilometres, at the relevant scales.
  - Give exterior arms histories of at least |b|/V.
  - Model the enclosure, both the dome wake and in-dome seeing, before ranking exterior layouts.

### F3. The inflow intervention's headline is a non-nested oracle contrast; only its 10 ms sign follows from theory. (SI; high impact; the most misreadable result)

- **Claim.** "The switch accounts for a signed −19.42% … All 15 lead–region combinations showed a net error penalty." Robustness is implied by "prespecified variants" (README L25; `docs/p0-inflow-intervention.md` L5–7, L43, L65, L91–99).
- **Location.** Operators: `experiments/p0_inflow_model.py` L150–154. Population factors: L165–179.
- **Independent evidence.**
  - *The arms are not information-nested.* "Blind" observes Hb + n. "Visible" observes Hb + Jm + n, which for the background b is a Blackwell garbling of blind.
    - The sign theorem needs the scored target to be mark-free *after* the scoring operator is applied, including the whole-pupil piston reference. Mark-free support on a smaller region is not enough.
    - Under that condition the Woodbury identity gives R_blind − R_visible = −g² tr[W U (I + g²K)⁻¹ Uᵀ] ≤ 0 for the population risk (adjudication). Equality holds at zero amplitude, or when the scored directions are orthogonal to the mark response.
    - Once marks enter the target, the target–measurement cross-covariance changes too, and no sign theorem applies.
  - *At 10 ms, no mark has reached the pupil.* First contact comes at 25.0–26.3 ms. So the three 10 ms population contrasts are nonpositive for any amplitude, and strictly negative in this geometry at positive amplitude. The theorem concerns population risk; individual episodes and finite-sample intervals can take either sign. The amplitude sweep (`pop_amplitude.json`) gives −11.7, −31.5, −54.6, −67.0 … −72.5 nm² from 25 to 6400 nm/m.
  - *Limit check.* Removing the 16-dimensional injected-response subspace from the helper data gives −72.52 nm², against −72.51 from the sweep (`limit_check_10ms.txt`). Each mark's two tilt parameters touch four helper rows (ages 0 and 0.05 s); simply deleting those rows would give −232.5 nm² instead.
  - *At 100 and 500 ms the sign is set by amplitude.* My sweep uses four shutter nodes. Entry-region blind − visible at 100 ms is −40.9 nm² at 100 nm/m but +60.9 at 200 nm/m and +533.8 at 400 nm/m. The whole pupil flips between 200 and 400 nm/m. At 500 ms the crossover lies between 400 nm/m (−106.0) and 800 nm/m (+313.7). Under the registered two-node rule the physical-entry roots are about 153 nm/m at 100 ms and 532 nm/m at 500 ms (adjudication). The project's sensitivity table checks only 500 ms, where 50 and 200 nm/m stay negative; that agrees with my −119.4 and −200.0.
  - *The decomposition is nested.* At 500 ms, entry region, g = 100, my calculation gives a main → visible population gain of 933.86 nm²: the injected field contributes 6.99 (0.75%), the background 925.93, and the cross term 0.94. The adjudication's value under the registered two-node rule is 933.69 nm², which leaves the 0.75% unchanged. The injected component's prior risk in the entry region is 8.81 nm², 0.14% of the main-only 6175 nm².
  - *Episode by episode the effect is mixed.* Only 59–69% of episodes have visible worse than blind in any cell (`npz_stats.json`); at the primary endpoint, 646 of 1,024.
  - *The primary-endpoint interval is robust to the inference method.* Simultaneous 95% intervals for the 500 ms entry contrast (−197.72 nm²): published [−246.54, −148.90]; adjudication bootstrap [−246.41, −149.03]; Bonferroni [−253.58, −141.86].
- **Impact.** The share is a ratio of a non-nested difference to a nested gain. It measures how strongly an unrealizable oracle beats the realizable arm for one chosen amplitude. It says nothing about the value of directly sensing natural incoming turbulence, which the project correctly declines to infer (L7). It should not be cited as mechanism evidence. "All 15 negative" holds for the registered 100 nm/m injection; it is not a robustness result across injections.
- **Fix.** Add a realizable, nested row-deletion contrast at fixed geometry under natural turbulence:
  - remove complete released helper exposures, selected by a preregistered causal rule that uses the available wind and pointing estimates;
  - add a matched deletion of non-entering exposures, equal in count, photons and history;
  - report risk inside and outside the transported footprints;
  - keep a true-wind oracle selector only as a labelled sensitivity arm.

  Deletion removes all the information and photons in those rows, including correlated-mode information and noise averaging, not only the entering air. Report injected-target recovery separately, and present the amplitude sweep with the population sign map.

### F4. The layout gain is directional, most of the improvement falls outside the swept footprints, and its size depends on the prior and on the helper aperture. (MA; medium–high)

- **Claim.** Moving detectors from just inside to just outside the pupil edge improved the 500 ms forecast over the whole pupil and the entering region (README L7).
- **Location.** `experiments/fixed_sector_pilot.py` L148–182 (direct area); roadmap L154.
- **Independent evidence.**
  - *Direction.* A true wind reversal at the fixed pads removes the entry gain: 0.009% at 500 ms, against 18.21% upwind (adjudication). The downwind mirror in the J2 table gives 0.008%. The two differ slightly because edge-lenslet ownership breaks the reflection symmetry (383 of 3,209 pupil samples change owner); symmetric midpoint sampling restores equality.
  - *Direct coverage is small.* Only 1.61% of the 500 ms crescent lies inside the swept footprints. Of the entry-region improvement, 1.46% falls inside them and 98.54% outside (adjudication). That is a partition by location: the same helper datum improves both, so it does not apportion mechanisms.
  - *Prior dependence.* The 500 ms entry gain is 10.98–18.21% across three priors.
  - *Coverage is not needed for a gain.* The 23.6 m arm has zero new coverage from 10 to 250 ms but gains 11.6–17.8% on the entry region.
  - *The prior is not a turbulence model.* The spline prior is not a von Kármán spectrum and has no outer-scale control.
  - *A 0.5 m helper probes large scales cleanly in P0, but not in von Kármán turbulence* (`aperture_scales.json`, one-axis G-tilt).
    - Under the P0 prior (2 m and 5 m spline pitches, `fixed_sector_pilot.json`), essentially all of a 0.5 m helper's tilt variance comes from periods above 2 m, and 81% from periods above 5 m.
    - Under von Kármán with L0 = 25 m, the shares are 63% and 31%, so 37% comes from structure below 2 m.
    - Most of the entry-region improvement falls outside the swept footprints, where it arrives through the prior's spatial covariance, which in P0 is dominated by large scales. P0 therefore overstates how informative each helper sample is about distant air.
  - *The helper's cross-wind tolerance is narrow.*
    - Take two 0.5 m apertures offset across the wind, under von Kármán with L0 = 25 m. Their mean two-axis tilt correlation is 0.28 at 1 m, 0.09 at 2.3 m and 0.03 at 3.4 m. Under the P0 prior it is 0.81, 0.33 and 0.12.
    - At 65 m, a wind-direction error of 2°, 3° or 5° moves the landing point by 2.3, 3.4 or 5.7 m.
    - P0 assumes the wind is known exactly, so it never pays this cost.
  - *Larger apertures help.*
    - A 2 m aperture draws 70% of its tilt variance from periods above 5 m, and keeps a correlation of 0.25 at a 2.3 m offset and 0.10 at 3.4 m.
    - All these numbers depend on the outer scale. With L0 = 50 m, a 0.5 m aperture keeps 0.10 at 3.4 m; with L0 → ∞, 0.36.
- **Impact.**
  - The size of the effect reflects the synthetic prior's correlation length.
  - P0's helpers also see a smoother field than real helpers would, and they never pay for wind-direction error.
  - Numbers should not carry over to Kolmogorov or von Kármán turbulence.
- **Fix.**
  - Repeat on a von Kármán prior with registered L0.
  - Use an estimated, not a known, wind direction.
  - Compare helper apertures from 0.5 m to 2 m, including a coarse Shack–Hartmann for the larger ones.
  - Report the improvement inside and outside the swept footprints as a location partition. Identify mechanisms only through nested row contrasts (F3 fix).

### F5. The in-pupil "mechanism control" and the 10 ms sign depend on the coarse 8×8 main WFS. (MA; medium)

- **Claim.** At 10 ms, moving the sector outside worsened the whole-pupil score relative to the in-pupil control (README L7; roadmap L154: −1.21%).
- **Location.** `fixed_sector_pilot.json` (8 lenslets across 39 m, 4.875 m pitch).
- **Independent evidence** (`pop_main_res.json`):
  - *In-pupil control fades with finer main sampling, at long lead.* Whole / entry gain at 500 ms: 3.87 / 2.43 (8×8), 0.37 / 0.17 (16×16), 0.12 / 0.09 (32×32). At 10 ms it fades less on the entry region: the 16×16 in-pupil arm still gains 2.98% there.
  - *At 10 ms the comparison reverses sign.* Narrow vs in-pupil on the whole pupil goes from −0.95% (8×8) to +0.30% (16×16) and +0.11% (32×32). The adjudication's native grids give −0.943 / +0.309 / +0.110%, and an independently symmetrized pupil gives −0.969 / +0.315 / +0.086%, so the reversal survives rediscretization.
  - *Main-only error falls sharply with finer sampling.* Main-only whole RMSE at 10 ms is 33.5 → 13.4 → 10.4 nm.
  - *The sensor law matters (adjudication).* The sweep keeps the total main flux fixed (2,433,600 e⁻ per exposure over the pupil) and a fixed 0.2″ RMS spot. Per-lenslet counts therefore fall (median 48,535 / 12,118 / 3,028 e⁻) and slope errors rise (median 4.40 / 8.81 / 17.62 nm/m). Retained lenslets are 52 / 208 / 814 at a 0.35 fill threshold, so partial and dropped lenslets change the accepted flux slightly. A fixed spot width at finer pitch is an assumption: spot formation, seeing, read noise, jitter and throughput need a physical model.
- **Impact.** The 10 ms result in the README depends on resolution. The in-pupil arm mostly measures how coarse the main WFS is. The tested pitches are 4.875, 2.44 and 1.22 m; none is sub-metre, whereas an ELT-class SCAO WFS samples at sub-metre pitch.
- **Fix.** Use two or more physically calibrated main samplings, including a sub-metre case. State the pitch, active flux, spot model and noise per lenslet next to each result.

### F6. Closed-loop relevance is untested and the predictive feedback path is unbuilt. (UE; medium–high)

- **Claim.** A fusion adapter "requests one bounded correction for the actual actuator time using both sources" (architecture L27). P4 will deliver residual WFE, PSD and Strehl (roadmap; architecture L398).
- **Location.** Architecture L443 (main calibration owner); L449 (illustrative fusion law); L398 (G11).
- **Independent evidence.**
  - *Short-lag fresh area.* At a 2 ms servo lag the newly entering area is 6.5 × 10⁻⁴ of the pupil. That bounds fresh area only, not the WFE reduction (J3c). At 32×32 main sampling, the narrow sector's whole-pupil gain at 10 ms is 0.38%.
  - *The local library has two modules.* `src/dpao/` contains only `layout.py` and `measurement.py`, and U02–U13 have no library implementation (§5). The pilots implement their own SH forward model, population predictor, scoring and packet selection in `experiments/`. The pinned donor exposes native DM, interaction-matrix and feedback interfaces. What does not exist is a timed predictive increment fed into the calibrated main loop.
  - *The fusion law is unproven in closed loop.* Its parity invariants are stated (β = 0 reproduces S1; ĉ = c_base gives a zero increment), but nothing implements or tests them.
  - *Double correction is possible.* c_base, the correction the feedback loop "would deliver", must be estimated. The main integrator also responds to the residual that a predictive increment creates. A wrong c_base or a lag mismatch can apply the same disturbance twice or make the two paths fight.
  - *Analogy from wind turbines.* Weakly correlated preview raised generator-speed variation by about 27% (project's weather/ocean note, Schlipf et al. 2014).
- **Impact.** No closed-loop claim can be made. Any offline gain must survive the gating and stability tests that G11 lists.
- **Fix.** Before P4, implement the fusion law on a scalar or modal toy loop with a known disturbance. Verify parity, zero increment at ĉ = c_base, and boundedness under stale or wrong forecasts.

### F7. Report the population limit as primary; the 256-episode MC estimates lie above the population values. (SI; low–medium)

- **Evidence.**
  - Narrow vs main at 500 ms: MC 12.29 / 19.94% against population 11.66 / 18.21% with the pilot's 96 × 32 scoring rule and 11.63 / 18.21% with refined area integration.
  - Narrow vs in-pupil: MC 8.69 / 17.61% (roadmap L154) against population 8.09 / 16.18% with the pilot's scoring rule and 8.07 / 16.18% with refined integration. My earlier text mixed the two quadratures and misrounded the entry value as 16.17%; the refined value is 16.177%. This agrees with the v4 reviewer's 8.07 / 16.18.
  - Both population contrasts against the in-pupil arm lie inside the original pointwise intervals.
  - These sample ratios exceed the population values on these draws. That is not evidence of a systematic upward bias.
- **Fix.** When the prior is known, as in P0, report the exact population risk as the estimand, state the target quadrature, and use MC only as a pipeline check.

### F8. The registered "narrow" layout is not optimal even in the toy. (MA; low–medium)

- **Evidence.**
  - The wide 110° sector beats narrow on the entry region at every lead, and on the whole pupil at 250 and 500 ms (500 ms: 13.76 / 23.17 vs 11.63 / 18.21).
  - It loses on the whole pupil at 10, 50 and 100 ms: 3.39 / 3.79 / 4.58% against narrow's 3.96 / 4.33 / 5.05%. My earlier "at every lead" was wrong.
  - The 23.6 m radius beats narrow at 500 ms on both regions (14.70 / 25.47) but loses at 10–250 ms.
- **Impact.** Layout rankings depend on lead and prior, so P0 rankings should not inform a site decision.
- **Fix.** Rank on held-out wind directions and leads (as SITE-D proposes), with population values.

### F9. The 2-node shutter rule is slightly unconverged. (IE; negligible)

- **Evidence.**
  - For a partially overlapping mark response at age 0.05 s (north-gradient row), the 1 ms shutter average is −45.7798 nm/m with 2 Gauss nodes and −45.8367 with 16. My earlier text printed magnitudes. Independent endpoint integration gives −45.83768 nm/m (adjudication).
  - With 4 nodes the 500 ms entry contrast is −197.53 vs −197.72, and the population value is −189.20 vs −189.37. The sign is unchanged.
- **Impact.** About 0.1%; immaterial.
- **Fix.** Use analytic exposure integration where possible (G04). Otherwise refine until a tolerance on the integrated response is met. Four nodes fix the checked row, but a universal node count does not cover other tapers or longer exposures.

### F10. Minor citation and labelling items. (SI; low)

- **Correia & Teixeira (2014).** Eq. 14 is in §2.B, not §2.A as cited ("§2A, especially Eqs. 1–3, 7–8 and 14", architecture L653).
- **Cunningham et al. (2012).** R05 (literature index L37) paraphrases them fairly. Their §3.3 proposes the helper array as a concept and reports no simulation or measurement of its performance; §3.4 discusses a separate tomographic use. It supports the idea, not any number.
- **Schöck & Spillar (2000).** Table 1 gives thresholds of the cumulative autocorrelation for seven datasets from 1.5 m and 3.5 m telescopes, most with several layer velocities. They do not give layer- and band-specific comoving coherence at the separations and transits a particular helper, guide and science footprint would need.
- **Config.** `configs/examples/multi-ring.yaml` (schema 3.0) has `atmosphere`, `dome_wake` and `study` sections that no current executable reads. `layout.py`'s generator reads `auxiliary_array`, `site` and `sky` (L293, L306–311); its command-line wrapper also reads `id` and `initial_environment_estimate` (L373–386). A reader could assume the three sections are modelled. The same file specifies a 60-lenslet main WFS, while P0 uses 8 (F5).
- **Stale PDFs (since regenerated).** `output/pdf/` held five PDFs that predated the wording edits: project overview, architecture, simulation roadmap, inflow intervention and the array/site literature index. My recommendations flagged only the inflow-intervention PDF. All five were later regenerated on 2026-11-13 from the edited Markdown with `evidence/v5/render_pdfs.py` (mistune → headless Chrome → pypdf link rewrite), in the original layout. The superseded files are kept in `evidence/v5/superseded-pdfs/` with a manifest of old and new SHA-256 values.

---

## 3. The two P0 experiments, reviewed separately

### 3.1 Fixed-sector layout comparison (`experiments/fixed_sector_pilot.py`)

- **Estimand.** Population MSE of the Bayes-optimal (LMMSE) forecast of piston-removed OPD, for a known synthetic prior. It is evaluated over the whole pupil and the entry crescent at five leads, for each layout. Reported by MC over 256 test draws (L185–198).
- **Comparators.** Main-only (S2); the 65 m null; the in-pupil sector; the uniform ring; the wide and two-ring arms.
- **Allowed causal interpretation.** Each arm adds helper rows to the same main history, so arm vs main-only is information-nested and the population gain is ≥ 0. The comparison identifies the information the helper rows carry about the target under this prior. The intended mechanism is upwind preview; the remaining checks below test it.
- **Checks.**
  - The estimator matches the generating model: same prior, same noise variance, L280–281.
  - Piston is removed over the whole pupil before restricting to a region (L291–294).
  - Regions are area-weighted.
  - The in-pupil control is not a neutral comparator: it gains through main-WFS resolution (F5).
  - Arm-vs-arm contrasts (narrow vs in-pupil) are not nested and can take either sign.
  - The same-radius uniform comparison and the downwind/crosswind mirrors I added give the cleanest view of mechanism.

### 3.2 Same-geometry inflow intervention (`experiments/p0_inflow*.py`)

- **Estimand.** For truth = background + eight compact injected tilts (100 nm/m RMS per axis, core/support 0.27/0.45 m), the paired MSE difference between a helper stream blind to the injected slopes and one that sees them. It is evaluated at five leads × three regions over 1,024 episodes, with population risk computed alongside.
- **Comparators.** Main-only, blind and visible, all LMMSE matched to their own measurement models (`p0_inflow_model.py` L150–154): blind uses C = HHᵀ + Σ, visible uses HHᵀ + JJᵀ + Σ. Each arm's predictor matches its data, so there is no misspecification.
- **What the blind sensor still sees.** Every helper and main row of the background field, with the same noise draws. It lacks only the injected slopes, while being scored against a target that contains them. No real instrument can do this, so blind is an oracle instrument: a legitimate numerical intervention for the injected population, not a realizable arm.
- **Information nesting.**
  - Main ⊂ visible: nested.
  - Main ⊂ blind for the background: nested.
  - Blind vs visible: not nested. Visible = blind + Jm, which garbles background information.
  - Only nested contrasts have a guaranteed sign in general. Blind − visible has a theorem-fixed population sign only when the scored target is mark-free, which here means 10 ms. At later leads its sign is a computed outcome that depends on the amplitude (F3).
- **Why injected-component recovery and total error move in opposite directions.**
  - Fresh helper rows carry injected slopes of about 100 nm/m RMS per axis, against background slope RMS of 37.5–48.4 nm/m and noise of 48.5 nm/m (`pop_amplitude.json`).
  - With two slopes per exposure, the estimator must split each fresh reading between mark and background, so the background information in those rows drops.
  - The injected field carries 0.14% of the entry-region risk. Turning on its response recovers 6.99 nm² of mark error in the population, which cannot offset the background loss (−197.31 nm²). The project's 79.6% recovery is a finite-sample, mark-only figure with its own denominator.
  - The project's own decomposition (`p0-inflow-intervention.md` L79–87) agrees with mine to 0.01 nm².
- **Can it decompose the earlier layout gain?** No, for three reasons:
  - it uses a different truth population (the project concedes this, L7);
  - the contrast is not nested;
  - the injected component is too small a share of the error.

  The questions the project needs answered (how much comes from directly sampled air, from spatial covariance, from main-WFS resolution) need other experiments. Only row deletion at fixed truth and design is information-nested. Wind reversal, the main-resolution sweep and the prior sweep are sensitivity experiments: they show what the gain depends on, but none of them apportions it (J2).

---

## 4. Numerical recheck

### 4.1 Recomputation from the saved 1,024 paired errors

Source: `experiments/p0_inflow_episode_risks.npz`; script `recompute_npz_stats.py` → `npz_stats.json`.

**Definitions checked.**
- RMSE = √(mean over episodes of the per-episode area-weighted MSE).
- d = MSE_blind − MSE_visible, so negative means visible is worse.
- "Relative to blind" = d / MSE_blind.
- "Share" = d / (MSE_main − MSE_visible) (L43).
- Piston is removed over the whole pupil, then the region is restricted (`p0_inflow_regions.py` L204–205).

**Inference recomputed.**
- Studentized max-|t| bootstrap: 20,000 draws, seed 20261113. Critical value 2.5748 against the published 2.5714 from 6,000 draws.
- Bonferroni t intervals: critical value 2.9421.
- Share intervals by the delta method and by bootstrap.

**Agreement.** Arm RMSE agrees to ≤ 5 × 10⁻¹⁴ nm, d to ≤ 3 × 10⁻¹³ nm², and share exactly.

Columns: RMSE in nm (main / blind / visible); d and its intervals in nm²; share in %; "Visible worse" is the fraction of episodes in which visible was worse than blind.

| Lead | Region | Main / blind / visible | d | Max-t 95% (mine) | Max-t (published) | Bonferroni 95% | Share (delta 95%) | Share Fieller (published) | Visible worse |
|---|---|---|---|---|---|---|---|---|---|
| 10 | Whole | 33.42 / 32.75 / 32.78 | −2.00 | [−2.65, −1.35] | [−2.65, −1.35] | [−2.74, −1.26] | −4.77 [−5.98, −3.55] | [−6.00, −3.57] | 0.599 |
| 10 | Physical | 39.05 / 35.63 / 36.35 | −52.37 | [−61.14, −43.59] | [−61.12, −43.61] | [−62.39, −42.34] | −25.77 [−29.74, −21.80] | [−29.93, −21.95] | 0.686 |
| 10 | Valid gap | 36.87 / 35.87 / 36.05 | −12.62 | [−15.52, −9.71] | [−15.52, −9.71] | [−15.94, −9.29] | −21.01 [−25.55, −16.48] | [−25.91, −16.75] | 0.624 |
| 50 | Whole | 33.59 / 32.86 / 32.90 | −2.61 | [−3.34, −1.88] | [−3.34, −1.88] | [−3.44, −1.78] | −5.70 [−6.95, −4.44] | [−6.98, −4.45] | 0.625 |
| 50 | Physical | 41.80 / 37.63 / 38.26 | −47.81 | [−57.90, −37.72] | [−57.89, −37.73] | [−59.34, −36.28] | −16.90 [−19.94, −13.86] | [−20.05, −13.94] | 0.638 |
| 50 | Valid gap | 39.46 / 36.88 / 37.26 | −27.91 | [−33.86, −21.96] | [−33.85, −21.97] | [−34.70, −21.11] | −16.50 [−19.50, −13.51] | [−19.60, −13.59] | 0.631 |
| 100 | Whole | 33.95 / 33.09 / 33.13 | −3.17 | [−4.03, −2.30] | [−4.03, −2.30] | [−4.16, −2.17] | −5.80 [−7.06, −4.54] | [−7.08, −4.55] | 0.617 |
| 100 | Physical | 45.77 / 40.50 / 41.00 | −41.00 | [−52.60, −29.39] | [−52.59, −29.41] | [−54.26, −27.73] | −9.90 [−12.17, −7.64] | [−12.22, −7.68] | 0.592 |
| 100 | Valid gap | 43.30 / 39.25 / 39.63 | −30.16 | [−38.63, −21.69] | [−38.62, −21.70] | [−39.84, −20.48] | −9.91 [−12.16, −7.67] | [−12.21, −7.71] | 0.599 |
| 250 | Whole | 36.26 / 34.62 / 34.79 | −11.78 | [−13.71, −9.84] | [−13.71, −9.84] | [−13.99, −9.56] | −11.23 [−12.78, −9.67] | [−12.82, −9.70] | 0.687 |
| 250 | Physical | 58.81 / 50.56 / 51.74 | −121.45 | [−142.07, −100.83] | [−142.04, −100.85] | [−145.01, −97.88] | −15.54 [−17.86, −13.22] | [−17.94, −13.29] | 0.687 |
| 250 | Valid gap | 56.28 / 48.82 / 49.88 | −105.34 | [−123.19, −87.48] | [−123.17, −87.50] | [−125.74, −84.93] | −15.51 [−17.82, −13.20] | [−17.90, −13.27] | 0.686 |
| 500 | Whole | 44.65 / 41.83 / 42.24 | −34.64 | [−42.90, −26.38] | [−42.89, −26.39] | [−44.08, −25.21] | −16.54 [−19.81, −13.28] | [−19.92, −13.36] | 0.634 |
| **500** | **Physical** | **79.63 / 71.59 / 72.96** | **−197.72** | **[−246.61, −148.84]** | **[−246.54, −148.90]** | **[−253.58, −141.86]** | **−19.42 [−23.48, −15.36]** | **[−23.67, −15.50]** | **0.631** |
| 500 | Valid gap | 77.30 / 69.61 / 70.92 | −183.53 | [−228.88, −138.17] | [−228.82, −138.23] | [−235.35, −131.70] | −19.39 [−23.44, −15.35] | [−23.63, −15.49] | 0.631 |

- **Tolerances.** Interval endpoints differ by ≤ 0.07 nm². That is bootstrap Monte Carlo error from different draw counts, not a formula difference.
- **Bonferroni check.** All 15 intervals stay below zero under the more conservative Bonferroni adjustment.
- **Shares.** Delta-method and bootstrap shares match the published Fieller intervals to ≈ 0.2 pp at the primary endpoint and to ≤ 0.37 pp across all 15 cells (adjudication). The published share intervals are pointwise, not simultaneous.
- **Independent check.** The adjudication's own max-statistic bootstrap (12,000 draws) gives [−246.41, −149.03] nm² at the primary endpoint. Draw count and quantile convention both move simultaneous endpoints slightly.

### 4.2 The 500 ms endpoint, independent of the original scoring function

`independent_p0.py` and `rescore_p0_inflow.py` use their own:
- spline evaluation (SciPy B-spline basis elements);
- marks with analytic gradient;
- Shack–Hartmann averaging;
- Gauss–Legendre shutter average;
- region construction by interval subtraction;
- 5 mm / 2 mm area quadrature;
- piston handling;
- eigendecomposition solver.

Only the donor lenslet masks and the registered seeds are shared, and the draws are regenerated.

| Quantity, 500 ms physical entry | Published | Independent, 2-node shutter | Independent, 4-node |
|---|---|---|---|
| MC d (nm²) | −197.720 | −197.720 | −197.530 |
| Population d (nm²) | −189.375 | −189.374 | −189.198 |
| Main-only population MSE (nm²) | 6175.47 | 6175.46 | 6175.46 |
| Max per-episode relative difference, main / blind / visible | — | 1.2e−5 / 1.1e−5 / 1.0e−5 | 1.2e−5 / 1.1e−5 / 3.7e−4 |
| Entry-region area fraction | 16.279% | 16.2788% | 16.2788% |

The 4-node residual comes entirely from the visible arm. F9 traces it to shutter-quadrature convergence of the partial-overlap mark response. Across all 15 cells the 4-node per-episode differences are ≤ 4 × 10⁻⁴ relative, and every population value agrees to ≤ 0.18 nm².

**Scope of the 2-node check.** My 2-node rescore (`rescore_p0_inflow_nodes2.json`) covers only the 500 ms lead. There the population arm risks differ from the project's by up to 0.011 nm², and the paired difference by 0.0003 nm². My earlier claim of 0.001 nm² for all arm risks, and of a 2-node bound at every lead, went beyond that file. The adjudication's independent replay supplies the all-lead check: all 1,024 episodes, five leads, three regions and three arms at two nodes, with per-episode relative discrepancy ≤ 3.1 × 10⁻⁷.

### 4.3 Short-lead counterexample and limit check at 10 ms

- **The target is mark-free.** At 10 ms no injected mark has reached the future pupil; first contact is at 25.03–26.30 ms.
- **So the population sign is predicted by theory, not tested.** Blindness to an independent contaminant cannot hurt in the population. The prediction is blind − visible ≤ 0 for every g, strictly negative here for g > 0, and the sweep agrees: negative from g = 25 to 6400 nm/m, saturating at −72.51 nm².
- **The saturation value is explained.** As g → ∞ the visible arm loses exactly the 16-dimensional range of the injected response in the helper data (two tilt parameters × eight marks). Projecting it out of the blind arm gives −72.52 nm² (`limit_check_10ms.py`).
- **Consequence.** For the three 10 ms cells of the published "all 15 negative", the population contrast is nonpositive by theorem; the published intervals confirm it in the finite sample. The 100 and 500 ms signs are computed outcomes that change with amplitude (F3). The adjudication gives the limits as −72.5191 and −72.5185 nm² for two and four shutter nodes.

---

## 5. Architecture trace

Data flow as designed (architecture L363): station → exposure and timestamp → WFS measurement → predictor → main AO control.

Status labels:
- **Implemented**: code exists and passes unit tests.
- **Run-verified**: exercised in the P0 runs that I reproduced.
- **Interface-only**: specified in docs, with no code.

| Stage | Module and location | Status | Notes |
|---|---|---|---|
| Layout and installation | `src/dpao/layout.py` `generate_layout` L287–358 | Implemented; run-verified (P0 calls it, `fixed_sector_pilot.py` L54) | Supports multiple circumferential rings, sector or uniform placement, wind-referenced azimuth, building and terrain exclusion. `fixed_for_run` only (L296–297). The docstring says it never reads atmospheric truth (L289–291). 17/17 unit tests pass; 2 need PyYAML, absent from the donor venv (§8). |
| Guide-star assignment | `layout.py` `_guide_plan` L244–264 | Implemented as field validation only | No visibility, magnitude-limited availability or sky-coverage computation (SITE-B is design). P0 uses a common zenith guide. |
| Exposure, timestamp, causal release | `src/dpao/measurement.py` `SlopeFrame` L10–88: `available_rows` L67–73, `operator_key` L75–88 | Implemented; run-verified with all rows valid and synchronous (`fixed_sector_pilot.py` L200–216) | `operator_key` captures geometry, guide, calibration, noise, validity and timing relative to issue. In P0 the keys are only hashed (L302); no covariance is built from them. |
| WFS measurement | `fixed_sector_pilot.py` L120–131 (geometric SH on a spline field, 2-node shutter); donor SH geometry for masks (L24) | Run-verified (P0 geometric model) | U04, the donor physical SH, is not used. No detector, pixel or pointing model. |
| Atmosphere | U02 (architecture L368) | Interface-only | P0 uses a synthetic two-scale cubic B-spline prior, not the donor layered atmosphere. |
| Predictor | U07 (L373); P0 population LMMSE (`fixed_sector_pilot.py` L280–281) | Run-verified (oracle) | Exact prior, wind and noise covariance. No learning, validation or regularization fitting. |
| Layer and wind estimation; advection | U10–U11 (L387–388) | Interface-only | Every P0 result assumes known wind. |
| Control fusion | U12 (L389); law at L449 | Interface-only (design) | Double-correction risk (F6). |
| Science readout | U13 (L390) | Interface-only | — |
| Evaluation and inference | `experiments/p0_inflow_inference.py` L30–89 | Run-verified; independently reproduced (§4) | — |
| Provenance | `experiments/p0_inflow.py` L84–140 | Run-verified | Hashes match. The donor commit is checked. The project tree has no VCS. |

**Specific checks.**
- *Multi-ring vs fixed sector.* Both are resolved by the same `generate_layout` and tested. P0 compared sectors, a uniform ring and a two-ring arm. Rings are fixed per run (no mobility).
- *Independent apertures.* Each helper has its own serial and noise stream (seeds `[helper_noise, serial]`). There is no mount, pointing or jitter model, although architecture L439 acknowledges the need.
- *Failed nodes.* Disabled nodes are represented at install time, and invalid rows are dropped by `available_rows`. No P0 run had an outage, and no covariance is recomputed for the available subset.
- *Historical geometry.* `operator_key` stores timing relative to issue. P0 uses fixed ages, with no re-pointing, pupil rotation or guide change.
- *Covariance updates.* There are none. One fixed covariance per arm comes from the known prior.
- *Aux vs main calibration boundary.* The design is clear: auxiliary stations own their calibrations, and the main interaction matrix belongs to the main WFS and DM (architecture L27, L443). P0 uses no DM or interaction matrix (the pinned donor exposes both, but the pilots do not call them), so the boundary is never exercised.
- *Use of simulation truth.* The P0 estimators use the true prior, wind and noise law (oracle), but no truth realizations; truth enters only in scoring. That is legitimate for an information study and makes every gain an upper bound.
- *Double correction once feedback is connected.* The fusion law requests u_base + β J(ĉ − c_base). Its parity invariants are the right ones. However:
  - c_base must be computed from the feedback state and the calibrated mapping.
  - The integrator also reacts to the residual that a predictive increment leaves.
  - Wrong c_base, a lag mismatch or clipping mis-acknowledgement could apply a disturbance twice or set up a tug-of-war.

  None of this is implemented or tested (G11 lists the right tests).

---

## 6. Primary literature

I verified the quoted passages in the PDFs for Cunningham (§3.3), Guesalaga (§4.3, Fig. 13), Kaiser (§4.3) and Wilson (§§2–3). The remaining entries come from a literature pass run for this review. The DOI lookup service was unavailable (TLS errors), so the links below were not re-resolved, except Wilson (2002), whose metadata were checked against Crossref.

| Topic | Source and location | What the authors did | What transfers / what does not |
|---|---|---|---|
| Frozen-flow coherence | Schöck & Spillar (2000), JOSA A 17, 1650, [doi:10.1364/JOSAA.17.001650](https://doi.org/10.1364/JOSAA.17.001650). Table 1 and footnote a | Starfire Optical Range WFS data from 1.5 m and 3.5 m apertures, all layers. Cumulative autocorrelation > 0.9 for 14–48 ms and > 0.5 for 60–261 ms | Transfers: the cumulative autocorrelation of the whole path falls to 0.5 within 60–261 ms (half correlation is not complete loss). Does not transfer: layer- and band-specific comoving coherence at 20–65 m baselines and 2–5 s transits |
| Frozen-flow decay on sky | Guesalaga et al. (2014), MNRAS 440, 1925, [arXiv:1402.6934](https://arxiv.org/pdf/1402.6934). §4.3, Fig. 13 (ground layer 8.8 m/s, −1.33 s⁻¹); §4.4 (faster high layer, −3.26 s⁻¹); abstract: decay rate grows linearly with layer speed | GeMS on-sky slope cross-correlations on an 8 m telescope; correlation-peak energy tracked versus time | Transfers: a ground-layer comoving decay of order 1 s. The ≈ 0.75 s figure is my construction: the initial slope matched to an assumed exponential; the paper fits no e-folding time, and a straight line with that slope reaches 1/e at 0.475 s. Does not transfer: data stop at the ~1 s pupil-crossing time, so extrapolation to 4–6 s transits is unsupported; global tilt is removed per WFS, unlike a one-lenslet helper's absolute tilt |
| Direct pre-observation by auxiliary telescopes | Cunningham et al. (2012), Proc. SPIE 8450, 845031, [arXiv:1207.4892](https://arxiv.org/abs/1207.4892). §3.3, p. 4 | A concept paragraph: a ring of 40–50 telescopes of 0.2–1.0 m at several tens of metres around the ELT dome, with windward telemetry fed to the AO reconstructor. Motivated by predicting "the next few milliseconds" | Transfers: the concept (R05 paraphrases it fairly). Does not transfer: any performance figure; §3.3 gives no simulation or measurement of the proposed array, and §3.4 is a separate tomography concept |
| Peripheral auxiliary telescopes for tilt | Kaiser, Tonry & Luppino (2000), PASP 112, 768, [arXiv:astro-ph/9912181](https://arxiv.org/pdf/astro-ph/9912181). Eq. 35 (p. 24); Figs. 15–16; §4.3 (p. 27) | Theory of thin-layer deflection covariance with separation, guide angle and wind. Proposes about 6 peripheral telescopes averaging a few tens of guide stars to remove low-level (dome/boundary-layer) tilt in current time | Transfers: the covariance structure for tilt, as a benchmark for single-lenslet helpers. Does not transfer: no preview or horizon result; tilt only |
| Historical-telemetry tomography | Ono et al. (2016), JOSA A 33, 726, [arXiv:1604.02849](https://arxiv.org/pdf/1604.02849). Table 4 (p. 14) | RAVEN laboratory test with perfectly frozen rotating screens and 100 ms history separation. Multi-time-step tomography improved current-time reconstruction (EE ratio ≈ 1.16–1.18 with 3 NGS) | Transfers: history adds information under frozen flow. Does not transfer: a future-target result, or any gain once the screens evolve |
| Cross-aperture spatio-temporal covariance | Plantet et al. (2022), JOSA A, [doi:10.1364/JOSAA.431520](https://doi.org/10.1364/JOSAA.431520), [arXiv:2209.00931](https://arxiv.org/pdf/2209.00931). Eq. 24 (spatial); Eqs. 27–38 (temporal cross-correlation, CPSD); §5 (Zernike) | Analytic von Kármán statistics for two apertures and two sources under frozen flow | Transfers: a benchmark for G03/G10 covariance checks. Does not transfer: no SH sampling and no decorrelation |
| Single-subaperture absolute tilt | Martin (1987), PASP 99, 1360, [ADS](https://adsabs.harvard.edu/pdf/1987PASP...99.1360M). §I | Differential image motion on a common mount cancels drive and tracking errors; absolute motion does not | Transfers: separately mounted helpers measure absolute tilt contaminated by their own mount, so P0's perfect pointing is optimistic |
| Turbulence profiling with a SH and star pairs (SLODAR) | Wilson (2002), MNRAS 337, 103, [doi:10.1046/j.1365-8711.2002.05847.x](https://doi.org/10.1046/j.1365-8711.2002.05847.x). §2 Eqs. 1–5 and steps (i)–(v); §3 (about 200 photons per subaperture per exposure; exposure at most half the subaperture crossing time) | Binary-star SH slope cross-correlation, deconvolved by the single-star autocorrelation to give normalized Cn²(h). Monte Carlo with four-layer profiles; comparison with simultaneous SCIDAR at the 4.2 m WHT | Transfers: δH = d_sub/θ, H_max = D/θ, and the photon and exposure rules for the §7 sender. Does not transfer: per-layer wind, which the paper treats only in principle; any coherence across an external transit |
| SH temporal and spatial averaging | Correia & Teixeira (2014), [arXiv:1410.6055](https://arxiv.org/pdf/1410.6055). §2.A Eqs. 1–8; Eq. 14 is in §2.B | Frozen-transport SH filtering and noise | Transfers: the exposure-averaging model (G04) |

**Prior quantitative work.** I found no published simulation or on-sky study that quantifies the forecast gain from upwind helper telescopes around an ELT. The search was not exhaustive.

**Weather and ocean analogies** (`research/distributed-sensing-weather-ocean.md`). I judged transferability only; I did not re-verify these sources.
- *Transfers:*
  - Local history is the right comparator and can win. At Pico, the local model won at every lead in one deployment.
  - Gains depend on direction (De Bilt upwind stations). This matches the wind-reversal result here.
  - Weakly correlated preview can harm a feedback loop (CART2, +27%). This bears directly on β gating.
  - Spatial averaging and persistence can match explicit advection at longer leads (Tucson). This fits the finding that most of P0's entry-region improvement falls outside the swept footprints.
- *Does not transfer:* any magnitude, such as 22% at 2 h, 18.6% skill at 10 min or 31% fewer rpm fluctuations. These depend on the ratio of preview time to decorrelation time and on target scale, which differ by orders of magnitude.
  - AO error is dominated by small spatial scales, which decorrelate fastest.
  - The closest analogue, rotor-effective wind, is an area average, comparable only to tip/tilt or low-order modes.
- The project's note says that these sources give no AO estimate; I agree.

---

## 7. The single most discriminating next experiment

**An upwind, multi-star coherence test whose receiver is the main WFS of an existing enclosed telescope.**

**The question.** An upwind station sees structure in the air between the enclosure top and a few kilometres. Does that structure stay recognisable until the same air crosses the main beam of an enclosed telescope? If so, at which heights and scales?

**Why this question decides the concept.**
- Below the enclosure top, a ground helper's air never reaches the main beam (J1).
- Above roughly Vτ/θ, the main telescope can preview a layer with its own off-axis WFS (J1). For θ = 5′, V = 10 m/s and τ = 0.5 s, that ceiling is about 3.4 km.
- The helpers' niche is the band in between. Suppose structure in that band does not survive the transit and the enclosure. Then the helpers can do nothing that the main telescope cannot do itself.

**Why not free-standing stations with a downwind receiver.** An earlier version of this section proposed three 0.5 m stations in an L, with a receiver downwind of a sender. That design measures the wrong thing:
- if the wind crosses the enclosure first, the downwind station sits in the enclosure wake;
- away from the enclosure, it measures free-field coherence near the ground, which is not the air the main beam sees.

**Set-up.**
- *Receiver.* The main WFS of an existing enclosed telescope (4–10 m class), using pseudo-open-loop slopes: closed-loop residuals plus the slopes reconstructed from the DM commands.
  - It sees exactly the air path the concept must predict, enclosure included.
  - It is spatially resolved, so the landing point of a transported parcel can be found by searching across subapertures.
- *Senders, upwind only.*
  - One station on the wind line at distance d, outside the enclosure and its buildings; for example 65 m.
  - One control station at the same distance d, crosswind, 90° from the wind line.
  - No station downwind.
  - Fixed stations are upwind only on some nights. Place the wind-line station along the site's prevailing wind. Analyse only windows in which the measured wind direction lies within a registered tolerance of the station azimuth.
- *Sender hardware.* A 1–2 m aperture with a coarse Shack–Hartmann sensor with 50 cm subapertures: 2×2 on 1 m, 4×4 on 2 m. Smaller subapertures run out of stars (photon budget below). The reasons below come from `aperture_scales.json`, for von Kármán turbulence with L0 = 25 m (F4).
  - A 2 m aperture draws 70% of its tilt variance from periods above 5 m. A 0.5 m aperture draws 31%.
  - Its cross-wind tolerance is wider. At a 2.3 m offset, its tilt correlation is 0.25, against 0.09 for 0.5 m.
  - Subapertures restore layer separation by star angle. For a star pair separated by Δθ, the height resolution is δH = d_sub/Δθ and the highest separable height is H_max = D/Δθ (Wilson 2002, Eqs. 1–2).
    - A 2 m sender with 50 cm subapertures gives δH ≈ 115 m up to H_max ≈ 460 m with a 15′ pair, and δH ≈ 860 m up to 3.4 km with a 2′ pair.
    - A single 2 m lenslet has no such resolution: everything below about D/Δθ, 460 m at 15′, is common to both stars.
    - Covering the band from the enclosure top to a few kilometres therefore needs pairs with a range of separations. Wilson (2002, §2) suggests combining binaries of different separations or observing an asterism of three or more stars.
  - A cheaper alternative is a crosswind line of 3–5 single-lenslet 0.5 m units, 1–2 m apart. One unit is then always near the transported line, and the mean tilt of the line weights larger scales.
- *Stars.* Each sender observes several bright stars within about 15′ of the receiver's guide star, including that star itself.
  - The shared star samples every layer at the sender's position. Layers then separate by arrival lag d/V_l.
  - The other stars sample layer h at an offset hΔθ.
    - Cross-correlating subaperture slopes between star pairs inside one sender gives the sender's own normalized Cn²(h). This is the SLODAR method (Wilson 2002, MNRAS 337, 103–108, [doi:10.1046/j.1365-8711.2002.05847.x](https://doi.org/10.1046/j.1365-8711.2002.05847.x), §2, Eqs. 1–5; checked against the paper).
    - Per-layer wind follows only in principle, from cross-correlations with a time delay. Wilson (2002, §2) describes this but does not pursue it. In this design the transport vector comes from the sender–receiver correlation instead.
  - Star-differential slopes within one sender cancel its own surface layer and its mount jitter. Here that is an advantage: the surface layer at the sender's pad never reaches the main beam (J1).
    - The catch is that differencing largely cancels everything below about d_sub/Δθ: 115 m for 50 cm subapertures at 15′, and 57 m at 30′. With the enclosure top at 80 m, it can remove the bottom of the niche band as well.
    - Use differencing for the higher bands. For the lowest band, use the shared star and measure mount jitter with accelerometers.
  - Layers near the enclosure top cannot be separated by star angle. At h = 100 m, a 5′ separation moves the sample point by only 0.15 m, so these layers must be separated by arrival lag.
  - The photon budget is adequate (rough figures, `aperture_scales.json`):
    - A V = 13 star gives about 110 photoelectrons per 10 ms frame in a 0.5 m aperture with throughput 0.3.
    - Its photon-limited centroid noise is about 0.03″. The one-axis tilt signal is about 0.20″ (r0 = 0.13 m, L0 = 25 m).
    - A 25 cm subaperture needs a star about 1.5 mag brighter for the same photon count.
    - Wilson (2002, §3) is stricter, and his criteria fix the subaperture choice.
      - He needed about 200 detected photons per subaperture per exposure, with an 8 e⁻ read-noise CCD.
      - He kept the exposure to at most half the time the fastest layer takes to cross a subaperture.
      - Take the same photon assumptions as above and 20 m/s as the fastest wind in the niche band. A 50 cm subaperture (12.5 ms exposure) then needs V ≈ 12.6, and a 25 cm subaperture (6.25 ms) needs V ≈ 10.4 (`aperture_scales.json`).
      - A modern low-noise detector relaxes this; by how much was not computed.
  - Star availability was counted in Gaia DR3 for 42 random field centres at |b| = 10°–90° (`star_counts.json`). Source: Gaia Collaboration, Vallenari et al. 2023, A&A 674, A1, [doi:10.1051/0004-6361/202243940](https://doi.org/10.1051/0004-6361/202243940), queried through the ESA Gaia archive.
    - *Within 15′, G < 13:* median 13–14 stars at |b| ≥ 45° (range 7–25 across fields), 24 at |b| = 30°, 41 at 20° and 69 at 10°.
    - *Within 15′, G < 12:* median 6–8 at |b| ≥ 45° (range 2–12).
    - *Within 5′, G < 13:* median 0–2 at |b| ≥ 45°. Only 38% of the fields at |b| = 45°–60° have three or more such stars, and neither pole field has any.
    - *Star pairs inside a 15′ field,* at |b| ≥ 45°:
      - Wide pairs (8′–30′) are plentiful: a median of 14–22 pairs at G < 12.
      - Close pairs (1′–3′), needed to reach a few kilometres, are scarce: a median of 2–5 at G < 13 (0–9 across fields), and 0–1 at G < 12.
      - At |b| = 20° there are about 25 close pairs at G < 13.
    - So a 15′ field supplies the wide pairs for the lowest few hundred metres at any latitude.
    - The close pairs for the upper part of the band are the bottleneck at high latitude. With 50 cm subapertures and Wilson's criterion (V ≈ 12.6), some fields will have none.
    - A 5′ field at high latitude often has no usable star at all.
    - G is Gaia's broad band. For typical field stars V − G is about 0 to +0.5 mag (photometric relations in Riello et al. 2021, A&A 649, A3, [doi:10.1051/0004-6361/202039587](https://doi.org/10.1051/0004-6361/202039587)), so counts at the same V limit are somewhat lower.
    - Covering a 15′ radius needs a wide-field sender design, for example several pick-off arms. This is an engineering item.

**Measurement.**
- Before correlating, average the receiver slopes over an area matching the sender's aperture or subaperture.
- Identify each layer l by the sender's own profile and by its lag.
- Cross-correlate the sender's slopes with the receiver's at the transit lag d/V_l, within ±30%. Search over receiver positions for the landing point.
- Estimate the transport vector in short windows (10–30 s) from the position of the peak; do not impose the anemometer direction. A 3° direction error at 65 m is a 3.4 m miss, and two 0.5 m tilts that far apart correlate at only 0.03.
- A search over lags and positions picks the largest of many noisy correlations, so it is biased upward. Calibrate the identical search on time-shuffled data and at opposite (negative) lags.
- Use separate nights for tuning (lag windows, predictor settings) and for confirmation.
- Wilson (2002, §2) needed about 1,000 frames over 30 s for a stable correlation. Windows of 10–30 s are at the short end, so check their noise before using them.

**Primary endpoint: conditional skill, not marginal correlation.**
- Use three height bands: enclosure top to 1 km, 1–3 km, and above 3 km.
- In each band, compute the conditional skill:
  - forecast the receiver's future slopes in the landing region at the transit lag;
  - the skill is the fractional reduction in forecast error when the sender's data are added to the receiver's own history;
  - use a registered predictor class, fitted on tuning nights and scored on confirmation nights.
- Subtract the crosswind sender's conditional skill from the wind-line sender's, at the same time. Call the result the aligned excess.
- Report the mean, stratified by wind speed, with a simultaneous 95% interval from resampling over independent nights.
- As diagnostics, also report the peak normalized cross-correlation and the raw cross-covariance per axis and band.
- Why conditional: the concept needs information beyond the main WFS history. A marginal correlation does not measure that, as the adjudication showed with a scalar-regression counterexample (`adjudication-v5.md`, "What the three-station campaign could decide"). With the main WFS as receiver, the conditional quantity can be measured directly.

**Known biases, and how to handle them.**
- *Receiver-only terms.*
  - In-dome air, mirror seeing and pseudo-open-loop reconstruction error enter the receiver's slopes but never the sender's.
  - Like mount jitter, they leave the cross-covariance unchanged. They shrink the normalized peak by about 1/(1 + f), where f is their share of the receiver's variance.
  - Estimate f separately. In-dome turbulence shows a near-stationary covariance peak (project reference R33, Osborn & Alaluf 2023). Alternatively, report the unnormalized cross-covariance per layer alongside the normalized peak.
  - The 1/(1 + f) factor assumes these terms are independent of the signal. In-dome seeing driven by the same external wind, or common drive disturbances, can bias the covariance either way. Report raw and corrected values, and propagate the calibration uncertainty.
- *Sender mount jitter.*
  - Star differencing removes it. The cost is that it also removes tilt from layers low enough for both stars to share the path, below about D/Δθ.
  - Alternatively, measure mount motion with accelerometers or encoders.
  - SLODAR removes tracking error by subtracting each star's mean slope over the aperture (Wilson 2002, §2, step ii). For this sender, that would also remove the aperture-scale tilt the test needs. Do not apply it to the shared-star channel.
- *Wind-direction meander during the transit.* It smears the peak. Short windows reduce it. Report the peak width with the endpoint.

**The two explanations it separates.**
- (i) Structure in the band from the enclosure top to a few kilometres stays recognisable over the transit and past the enclosure. The aligned excess is then clearly positive in that band, and the helpers have a niche that the main telescope cannot fill.
- (ii) Only layers above ≈ Vτ/θ correlate, or none does. The main telescope's own off-axis WFS can then preview whatever is previewable, and the helpers add nothing.

**Held fixed.**
- The receiver and its loop.
- The stars.
- The sender hardware, cadence and clocks.
- The analysis pipeline and the time windows.
- Both senders are recorded simultaneously, through the same atmosphere.

**The single variable changed.** Whether the sender lies on the wind line or crosswind, at the same distance from the receiver. The crosswind sender captures correlation that has nothing to do with transport: site-wide common components, slow seeing changes and background correlation. Subtracting it leaves the part carried by the wind.

**What would change my view.**
- Before the campaign, register Δ_min, the smallest conditional skill worth acting on. Plan enough nights to establish or exclude it.
- The decision applies in the band from the enclosure top to ≈ Vτ/θ, at the sender's aperture scale.
- The earlier fixed gates (0.3 and 0.1 on a normalized correlation) are withdrawn. A marginal correlation does not give conditional skill, and the adjudication rejected them.
- *If the interval for the aligned excess lies above Δ_min:*
  - upwind preview over installable distances works for the air that only the helpers can see;
  - J1 (installable) moves from D to C, and J2 and J3 move up;
  - once the enclosure is modelled, the frozen-flow P0/P2 gains become a meaningful upper bound worth refining.
- *If the interval lies below Δ_min, and skill appears only above Vτ/θ or nowhere:*
  - the concept has no niche at installable distances, because the main telescope's own off-axis WFS covers whatever is previewable;
  - the null covers only the scales the sender measures. A 2 m sender draws about 70% of its tilt variance from periods above 5 m, but only 33% from periods above 10 m, so the largest structures are only partly tested.
- *If the interval spans Δ_min:* the result is inconclusive. Report what the geometry, noise floor and number of nights could have detected.

**Before the campaign.** Run the same analysis on synthetic data with:
- a von Kármán multilayer profile;
- M14 decorrelation;
- the config's dome-wake block;
- receiver-only noise.

That registers the height bands, lag windows, predictor class and Δ_min, and sets the number of nights from a power calculation.

---

## 8. Reproduction

**Environments.**
- Donor virtual environment `/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv`: Python 3.14.3, NumPy 2.5.4, SciPy 1.18.1. The P0 donor commit recorded in the results is `556c3273…`.
- The layout unit tests need PyYAML. They pass 17/17 with system Python 3.14.3 and PyYAML 6.0.3. In the donor venv, 15 pass and 2 error with `ModuleNotFoundError: yaml`.

**Commands**, from the project root, with `PY=/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python`. Each script writes the output named after its arguments.

```bash
PY=/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python
$PY -B reviews/evidence/v5/recompute_npz_stats.py . reviews/evidence/v5/npz_stats.json
$PY -B reviews/evidence/v5/rescore_p0_inflow.py . reviews/evidence/v5/rescore_p0_inflow.json
$PY -B reviews/evidence/v5/rescore_p0_inflow.py . reviews/evidence/v5/rescore_p0_inflow_nodes2.json --leads 500 --nodes 2
$PY -B reviews/evidence/v5/population_study.py . layouts   reviews/evidence/v5/pop_layouts.json
$PY -B reviews/evidence/v5/population_study.py . main_res  reviews/evidence/v5/pop_main_res.json
$PY -B reviews/evidence/v5/population_study.py . prior     reviews/evidence/v5/pop_prior.json
$PY -B reviews/evidence/v5/population_study.py . amplitude reviews/evidence/v5/pop_amplitude.json
(cd reviews/evidence/v5 && $PY -B geometry_check.py ../../..)
(cd reviews/evidence/v5 && $PY -B horizon_reference.py ../../..)
$PY -B reviews/evidence/v5/decorrelation_study.py . reviews/evidence/v5/decorrelation_study.json
$PY -B reviews/evidence/v5/horizon_decorrelation.py . reviews/evidence/v5/horizon_decorrelation.json
$PY -B reviews/evidence/v5/limit_check_10ms.py . > reviews/evidence/v5/limit_check_10ms.txt
$PY -B reviews/evidence/v5/aperture_scales.py . reviews/evidence/v5/aperture_scales.json
$PY -B reviews/evidence/v5/star_counts.py reviews/evidence/v5/star_counts.json   # needs network access to the Gaia archive
python3 -B reviews/evidence/v5/render_pdfs.py . <out_dir> --pypdf-python <python with pypdf>   # needs mistune and Google Chrome; writes only to <out_dir>
PYTHONPATH=src python3 -B -m unittest tests.test_fixed_layout
```

`geometry_check.py` and `horizon_reference.py` write their JSON to the current directory, so they are run from the evidence folder.

**Evidence files.**

| File | What it contains |
|---|---|
| `independent_p0.py` | Independent forward model: spline prior, marks, SH rows, regions, moments, risks, population risk |
| `recompute_npz_stats.py` → `npz_stats.json` | 15-cell statistics from the saved NPZ |
| `rescore_p0_inflow.py` → `rescore_p0_inflow.json/.npz`, `rescore_p0_inflow_nodes2.json/.npz` | Independent per-episode rescoring and population check (4-node default; 2-node project rule at 500 ms) |
| `population_study.py` → `pop_layouts.json`, `pop_main_res.json`, `pop_prior.json`, `pop_amplitude.json` | Exact layout, resolution, prior and amplitude studies |
| `geometry_check.py` → `geometry_check.json` | Independent coverage raster |
| `horizon_reference.py` → `horizon_reference.json` | h_use rule under frozen flow |
| `decorrelation_study.py` → `decorrelation_study.json` | M14 decorrelation; exterior 65 m sector |
| `horizon_decorrelation.py` → `horizon_decorrelation.json` | h_use under decorrelation, on the exploratory grid only. The interpolated crossings quoted in the first version were not implemented or saved; J3 now uses the adjudication's root-solved crossings |
| `limit_check_10ms.py` → `limit_check_10ms.txt` | Large-amplitude limit at 10 ms |
| `aperture_scales.py` → `aperture_scales.json` | Helper tilt by spatial scale and cross-wind offset (von Kármán vs P0 prior); lateral miss; h_min; main off-axis preview ceiling; rough photon budget; SLODAR photon criterion (Wilson 2002, §3). Kolmogorov G-tilt coefficient check: 0.167 (literature ≈ 0.17) |
| `render_pdfs.py`; `superseded-pdfs/` | Renderer used to regenerate the five project PDFs (A4, original layout, relative `file:` links); copies of the five superseded PDFs with old and new SHA-256 values in `manifest.json` |
| `star_counts.py` → `star_counts.json` | Gaia DR3 counts of stars brighter than G = 11–14 within 5′, 10′ and 15′ of 42 field centres at \|b\| = 10°–90°, and of star pairs inside the 15′ field by separation; ADQL query and query time recorded |

**What could not be reproduced, and what that affects.**
- *Inputs not checked.* I did not rerun the fixed-sector pilot's original MC script; its 256-episode draws were not saved. I compared its published contrasts with my exact population values instead (F7). The adjudication later reconstructed those draws with the released pilot's generator and computed simultaneous skill bands from them (J3).
- *Inputs that do not exist.* No real or site telemetry, no multilayer atmosphere, no DM or RTC, and no closed loop exist in the project. Judgments J3(c) and J4 therefore rest on derivation and on the absence of evidence.

**Adjudication evidence used in this revision.** Numbers credited to the adjudication come from [`evidence/adjudication-v5/`](evidence/adjudication-v5/): `layout_check.json` (geometry, true wind reversal, location partition, main-sampling sweep, quadrature, shutter endpoint), `coherence_check.json` (band lifetimes, root-solved crossings), `skill_bands.json` (simultaneous skill bounds), `switch_check.json` (switch intervals, roots, archive tolerances) and `editorial_check.json`. I checked the quoted numbers against these JSON outputs; I did not rerun the adjudication scripts. Commands are in [`adjudication-v5.md`](adjudication-v5.md), "Reproduction and scope".

---

## 9. Response to the first-round adjudication

The first-round adjudication ([`adjudication-v5.md`](adjudication-v5.md)) judged the version of this report written before the enclosure and aperture revisions. It upheld J4, F9, E5 and E10 and modified everything else. I accept every correction and dispute none of its verdicts. The table records where each one changed this report. The project-document edits are logged verbatim as round 2 (R1–R14) in [`evidence/v5/wording-edits-before-after.md`](evidence/v5/wording-edits-before-after.md). Recommendation verdicts are folded into [`independent-v5-recommendations.md`](independent-v5-recommendations.md).

| Item | Adjudication | My response | Where it changed |
|---|---|---|---|
| J1 | Modify: footprint intersection, information survival and layer alignment are different conditions | Accepted. The 1-D bounds are necessary only; the exact test is a vector footprint intersection. Added the ±18° end-station null (20.09 m > 19.75 m) | J1 conditions and zero-coverage case |
| J2 | Modify: the additive mechanism partition is unidentified | Accepted. "Five parts" became sensitivities, not shares. Added the 1.46% / 98.54% location partition and the true wind reversal. "Collapses" now qualified by lead and region | J2 list and grade table |
| J3 | Modify: prefixes, intervals, grid and roots answer different questions | Accepted. Added the 0.6174 simultaneous lower bound, the frozen crossings and the root table; withdrew the unsaved interpolation, the "far more than 1,024 episodes" claim and "3.9 s" as a cutoff. Area no longer bounds WFE | J3 (b), (c) |
| J4 | Uphold, with qualifications | Added the donor's feedback interfaces and the pilots' own operators; what is missing is a timed predictive increment into the main loop | J4 |
| F1 | Modify: the missing crossing belongs to the published window | Accepted. Keep the registered prefix; the model can be evaluated beyond it | F1 |
| F2 | Modify: band-specific lifetimes give materially different exterior gains | Accepted. Added the band-lifetime table (65 m: 4.95% at 1 s / 10 s, 13.9% at 1 s / frozen), the exposure-end temporal factor and the spline-band analogue caveat. Title and impact changed | F2, Three direct answers |
| F3 | Modify: only the mark-free target has a sign theorem | Accepted. The 10 ms sign is nonpositive by theorem (piston reference included); the 100 and 500 ms signs are computed outcomes. Added 646/1,024, three interval families, two-node roots, and the realizable deletion design | F3, §3.2, §4.3, Three direct answers |
| F4 | Modify: integration locates improvement; it does not attribute it | Accepted. "Mostly extrapolation" became a location partition. Mirror vs true reversal distinguished | F4, J2, §6 |
| F5 | Modify: reversal survives; photon law and spot width are assumptions | Accepted. Added per-lenslet counts and errors, the symmetrized check, the 16×16 entry exception, and "none of the pitches is sub-metre" | F5 |
| F6 | Modify: area bounds fresh area only; donor and pilot operators exist | Accepted | F6, J3 (c) |
| F7 | Modify: quadratures mixed; entry value misrounded | Accepted. 19.94%, 16.18%, both quadratures stated; "overstated" softened to "lie above on these draws" | F7, J3 (a) |
| F8 | Modify: wide loses whole-pupil at 10–100 ms | Accepted; "every lead" withdrawn | F8 |
| F9 | Uphold | Signs corrected (values are negative); endpoint value added; fix recast as a tolerance on integrated response | F9 |
| F10 | Modify: scope literature and config language; five stale PDFs | Accepted; the five PDFs were regenerated and the old ones archived | F10, §6, §8 |
| §7 | Modify: aligned excess cannot give conditional gain; reject 0.3 / 0.1 gates | Accepted in the earlier same-day revision: conditional skill against a registered Δ_min, with an inconclusive outcome allowed | §7 |
| E1–E13 | E5 and E10 upheld; others modify | Applied as round-2 edits R1–R13 (R5 and R10 unchanged), plus R14 for the PDF link label after the PDFs were regenerated | Project documents; edit log |

**Items the adjudication says I missed.**
1. *The registered horizon question can be partly answered now.* Accepted: both arms are right-censored on the registered leads (J3).
2. *Main sampling and target numerics matter even with exact covariance.* Accepted (F5, F7).
3. *A spatial partition exists, but no natural causal share.* Accepted (J2, F4).
4. *The physical measurement matters as much as station radius.* Accepted. Steered high-layer sightlines and long-lived bands now appear in J1, J4 and F2. Per-WFS global-tilt removal is noted under Guesalaga (F2, §6).
5. *Published and editable artefacts differ.* Accepted. The five PDFs were regenerated from the edited Markdown; the superseded files are archived (F10).
6. *Evidence quality depends on the version.* Accepted. The adjudication read an intermediate version of F2 and §7.

**What goes beyond the adjudication.** The enclosure argument (J1, F2), the helper-aperture scales (F4), the SLODAR limits and the Gaia DR3 star counts (§7) were added after the adjudication's reading. The adjudication has not judged them. [`adjudication-prompt-v5.md`](adjudication-prompt-v5.md) asks a second round to do so.
