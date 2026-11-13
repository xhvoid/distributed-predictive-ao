# Independent review v5: recommendations

**Date:** 2026-11-13. Revised the same day after the first-round adjudication.
**Basis:** the [review report](independent-v5-review.md); F1–F10 refer to its findings
**Adjudication:** [adjudication-v5.md](adjudication-v5.md), "Recommendation decisions". Each item below gives its verdict. I accept every verdict.
**Evidence:** [evidence/v5/](evidence/v5/) and [evidence/adjudication-v5/](evidence/adjudication-v5/)

**Status labels:**
- **Done**: the wording change has been applied.
- **Open**: not yet implemented.

The recommendations fall into four groups, in priority order within each group. Group A changes wording only: no numbers, code or published result files. Group A was applied in two rounds. Round 1 (E1–E13) followed this review. Round 2 (R1–R14) revised that wording after the adjudication. Both rounds are logged verbatim in [wording-edits-before-after.md](evidence/v5/wording-edits-before-after.md).

These recommendations do not authorize implementation. They do not narrow the project's configurable ring, aperture, guide-star, dome, wake, calibration or feedback requirements.

---

## A. Document wording (done)

### A1 Stop presenting the signal switch as attribution evidence (F3)

*Adjudication: Modify. Retain the signed ratio and its paired interpretation; replace the universal sign claim.*

- **Where:**
  - [README.md](../README.md), section "What the same-geometry signal switch found".
  - [docs/p0-inflow-intervention.md](../docs/p0-inflow-intervention.md): the two opening paragraphs, the third section (formerly "How much of the gain came from the injected signal?"), the figure caption, the sensitivity section and the closing paragraph.
- **Change (current wording, after round 2):**
  - The README no longer quotes the "−19.42% share". It reports the observed paired difference (−197.72 nm²) and calls the blind arm an oracle instrument that cannot be realized and is not nested with the visible arm.
  - Only the 10 ms sign follows from theory, because the scored target is then mark-free. Once marks enter the target, the sign is computed and depends on the amplitude. The 15 negative intervals hold for the registered injection only.
  - The P0 document keeps −19.42% as a "ratio to the main-to-visible gain". It states that neither the ratio nor the 500 ms sign follows from non-nesting alone.
  - The third section is renamed "Paired effect of sensing the injected signal". The column "Share of array gain" becomes "Ratio to main-to-visible gain" (E5, upheld).
  - The figure caption says the intervals are a finite-sample result. At 10 ms theory gives a nonpositive population contrast.
  - The sensitivity section names the shutter rule of the sweep and adds the two-node roots (about 153 nm/m at 100 ms, 532 nm/m at 500 ms). At 10 ms the difference is zero at zero amplitude.
  - The closing paragraph describes nested deletion with a causal selector, matched controls and spatially split scores.
- **Evidence:** `pop_amplitude.json`, `limit_check_10ms.txt`; adjudication `switch_check.json`.
- **Status:** Done (E3–E8, revised by R3, R4, R6–R8).

### A2 State what "500 ms" means and that the horizon is censored (F1)

*Adjudication: Modify. State censoring with the newly computed bands.*

- **Where:** README, section "What the first comparison found"; [simulation-roadmap.md](../docs/simulation-roadmap.md), paragraph "P0 measured results".
- **Change:**
  - 500 ms is a forecast lead under frozen flow. It is not a useful horizon and not a control latency.
  - Both arms stay above the 0.05 skill threshold at the five tested leads.
  - A retrospective paired analysis (adjudication) gives simultaneous lower bounds of at least 0.617. This is kept separate from the original pointwise intervals.
  - h_use is therefore right-censored at 500 ms for both arms, and P0 cannot show a horizon extension.
- **Evidence:** `horizon_reference.json`; adjudication `skill_bands.json`.
- **Status:** Done (E1, E9, revised by R1, R9).

### A3 The 10 ms result and the in-pupil control depend on resolution (F5)

*Adjudication: Modify. Report the reversal with its pitch, flux law and effect sizes.*

- **Where:** README, section "What the first comparison found"; roadmap, paragraph "P0 measured results".
- **Change:**
  - The 10 ms ordering depends on the 8×8 main WFS (4.875 m subapertures).
  - With 16×16 or 32×32 main sampling (2.44 m and 1.22 m), using the P0 flux and centroid-noise law, the 10 ms whole-pupil ordering reverses.
  - The in-pupil arm's 500 ms whole-pupil gain falls from 3.87% to 0.37% and 0.12%.
  - "Nearly vanishes" is withdrawn. It held only on the whole pupil at long lead; at 10 ms the 16×16 in-pupil arm still gains 2.98% on entry.
- **Evidence:** `pop_main_res.json`; adjudication `layout_check.json`.
- **Status:** Done (E1, E9, revised by R1, R9).

### A4 Give the population values alongside the Monte Carlo ones (F7)

*Adjudication: Modify. Report both scoring rules; the entry value is 16.18%.*

- **Where:** wherever 8.69% / 17.61% appears in the README and the roadmap.
- **Change:** add the population values: 8.09% / 16.18% with the pilot's 96 × 32 scoring rule and 8.07% / 16.18% with refined integration. Both lie inside the pointwise intervals.
- **Evidence:** `pop_layouts.json`; adjudication `layout_check.json`.
- **Status:** Done (E2, E9, revised by R2, R9).

### A5 Citation fixes (F10)

*Adjudication: Modify. Retain Eq. 14's locator; narrow the two empirical claims; separate Guesalaga's fitted slope from an assumed lifetime.*

- **Change:**
  - [Architecture](../docs/distributed-predictive-ao-architecture.md) R06: Eq. 14 is attributed to §2B (E10, upheld).
  - [Literature index](../research/array-site-literature-index.md) R05 (Cunningham et al. 2012): §3.3 is a concept and reports no performance simulation or measurement of the proposed array; §3.4 is a separate tomography concept.
  - Literature index R46 (Schöck & Spillar 2000): Table 1 reports cumulative autocorrelation in seven 1.5 m and 3.5 m datasets. It does not give layer- and band-specific comoving correlation at the separations and travel times a given helper, guide and science footprint select.
  - Guesalaga et al. (2014): the project documents cite only the observed decay (architecture R21, roadmap L188), so no project edit was needed. The v5 report now separates the paper's fitted slope (−1.33 s⁻¹) from the assumed exponential lifetime (≈ 0.75 s) that I derived from it.
- **Status:** Done (E10–E12, revised by R11, R12).

### A6 Mark the config sections that no code reads (F10)

*Adjudication: Modify. Scope "unused" to the current runtime and the three named blocks.*

- **Where:** [configs/examples/multi-ring.yaml](../configs/examples/multi-ring.yaml).
- **Change:** comment lines before the `atmosphere` block.
  - They state that the `atmosphere`, `dome_wake` and `study` blocks document proposed simulations and that no current executable reads them.
  - `layout.py`'s generator reads `auxiliary_array`, `site` and `sky`. Its command-line wrapper also reads `id` and, if present, `initial_environment_estimate`.
  - The P0 drivers use their own JSON profiles.
- **Status:** Done (E13, revised by R13). Comments only; the parsed YAML is identical before and after.

### Artefacts and synchronization

- *Resolved:* five PDFs in `output/pdf/` predated the wording edits: project overview, architecture, simulation roadmap, inflow intervention and the array/site literature index. The earlier version of this list named only the inflow-intervention PDF. All five were regenerated on 2026-11-13 from the edited Markdown with `evidence/v5/render_pdfs.py` (mistune → headless Chrome → pypdf link rewrite), in the original layout. The superseded files are kept in `evidence/v5/superseded-pdfs/` with a manifest of old and new SHA-256 values. The README label "predates this wording" was removed accordingly (R14).
- The `multi-ring.yaml` hash recorded in `reviews/evidence/reviewed-inputs-v3.json` and `reviewed-inputs-v4.json` no longer matches the current file. This is expected: those records describe the version reviewed then. Keep the earlier dated hashes as they are.

---

## B. Next-phase simulation design (open)

### B1 Turn on temporal decorrelation, by spatial band and layer (F1, F2)

*Adjudication: Modify.*

- **What:**
  - Retain pure translation as a numerical endpoint.
  - Predeclare matched and mismatched comoving lifetimes by spatial band and by layer, not one t_c for all scales.
  - Use observed short-lag slopes (for example Guesalaga et al. 2014) only as constraints on the observables they measured.
- **Why:** frozen-flow gains and horizons are upper bounds, and band lifetimes matter.
  - With one lifetime of 1 s, the narrow sector's 500 ms entry gain falls from 18.3% to 3.1%, and the 65 m exterior sector's to 0.001%.
  - With the 2 m band at 1 s and the 5 m band at 10 s, the 65 m sector keeps 4.95%. With the 5 m band frozen it keeps 13.9% (adjudication).
- **Done when:** every results table is stratified by the registered lifetime scenarios, with frozen flow reported only as an endpoint.

### B2 Extend leads in the horizon study and report crossings properly (F1)

*Adjudication: Modify.*

- **What:**
  - Preserve the registered 10–500 ms prefix.
  - Supplement it with well-bracketed crossings past the threshold, explicit censoring, and simultaneous paired uncertainty on a fresh confirmation set.
  - Size the experiment with a power calculation that uses paired curves, local slopes, temporal correlation and a registered minimum effect.
- **Why:** with an oracle estimator the root-solved extension is 1–140 ms for single lifetimes of 0.25–4 s, and 111 / 185 ms (whole / entry) under frozen flow. The registered grid cannot resolve that.
- **Done when:** Δh has a point estimate and a simultaneous interval, with right-censoring handled explicitly.

### B3 Use physically calibrated main WFS sampling (F5)

*Adjudication: Modify.*

- **What:**
  - Use two or more physically calibrated main samplings, including a representative sub-metre case for the 39 m study. The project's own `multi-ring.yaml` specifies 60 subapertures across.
  - Report the pitch, active flux, spot model and noise per lenslet next to every comparison.
- **Why:** the 8×8 main WFS inflates the in-pupil control's gain and sets the sign of the 10 ms ordering. The resolution sweep held total flux and spot width fixed, which is itself an assumption.
- **Done when:** the main conclusions are reported at two or more calibrated main samplings.

### B4 Use a physical turbulence prior (F4)

*Adjudication: Uphold.*

- **What:**
  - Replace the two-scale spline prior with multilayer von Kármán spectra and an outer-scale sweep, with L0 registered in advance.
  - Keep the analytic spline case for regression tests.
- **Why:** the 500 ms entry gain varies between 11% and 18% across three constructed priors. Under the registered prior, 98.5% of the entry-region improvement falls outside the swept footprints, where it depends on the prior's spatial covariance.
- **Done when:** results include an L0 sensitivity analysis and like-for-like filtered statistics are validated against the two-aperture covariance of Plantet et al. 2022 (G03/G10).

### B5 Add a realizable nested deletion contrast (F3)

*Adjudication: Modify.*

- **What:**
  - At fixed geometry and natural turbulence, remove complete released helper exposures selected by a preregistered causal rule that uses the available wind and pointing estimates.
  - Pair it with a matched deletion of non-entering exposures, equal in count, photons and history.
  - Report risk inside and outside the transported footprints.
  - Keep a true-wind oracle selector only as a labelled sensitivity arm.
- **Why:** for optimal nested prediction the improvement from retained rows is positive semidefinite (a Schur complement). Deletion, however, also removes the rows' photons, noise averaging and information about correlated modes, so the contrast measures the conditional value of those exposures, not of the entering air alone.
- **Done when:** it has a registered endpoint and a simultaneous interval.

### B6 Make a true wind reversal the standard directional control (F4, F5)

*Adjudication: Modify.*

- **What:**
  - Reverse the signed wind at fixed hardware and sightlines, with a separate paired main-only reference for each wind, a fixed physical scoring convention and joint uncertainty.
  - A downwind station mirror is equivalent only when every prior, mask, noise operator and target reflects. In P0, edge-lenslet ownership breaks the reflection for 383 of 3,209 pupil samples.
  - The adjudication proposes one next simulation built on this control:
    - a preregistered fixed-pad true wind reversal on multilayer von Kármán screens, reversing one named layer at a time;
    - common-star and inward-steered sightlines crossed with that reversal;
    - realistic main pitch, calibrated absolute tilt, and oracle- and estimated-wind analyses in parallel;
    - a uniform ring kept as a symmetry control.

    I agree that this is the right next simulation (see also D1, "First").
- **Why:** reversal separates directional information from resolution, denoising and background correlation. In the toy model the reversed arm's entry gain is about 0 (0.009% at 500 ms).
- **Done when:** the change in nested auxiliary gain after reversal is reported on physical entry, valid gap and the whole controllable pupil, with paired bands on fresh confirmation episodes.

### B7 Derive history from geometry, hold it equal, and rank on independent data (F2, F8)

*Adjudication: Modify.*

- **What:**
  - Derive each arm's history from the layer-specific effective footprint and the finite shutter. Include enough sample times to cover the selected target.
    - Example: at 65 m and 10 m/s, edge contact needs a total transit of 4.525 s. At a 500 ms lead the limiting end-age is 4.024 s, including the shutter.
  - Hold histories equal across arms.
  - Rank layouts on independent winds and episodes. Label each chosen lead as design or confirmation.
- **Why:** with 3 s of history a 65 m exterior ring has zero coverage by construction. Rankings already change with lead and region in the toy model:
  - the wide sector wins on entry at every lead but loses on the whole pupil at 10–100 ms;
  - the 23.6 m radius wins at 500 ms only.
- **Done when:** the ranking is confirmed on an independent confirmation set.

### B8 Model the enclosure, the helper aperture and wind-direction error (J1, F2, F4)

*Not yet adjudicated: added after the first-round adjudication's reading.*

- **What:**
  - In the main path, separate in-dome air from air above the enclosure top. Give each helper its own surface layer, which never enters the main beam. Read the existing `dome_wake` block.
  - Compare helper apertures from 0.5 m to 2 m at matched total photons, including a coarse Shack–Hartmann for the larger ones. State which modes remain observable.
  - Estimate the wind direction from data instead of supplying it exactly.
- **Why:**
  - A ground helper's surface layer does not reach the main beam, and in-dome seeing reaches only the main beam. P0's single h = 0 layer hides both.
  - Under von Kármán with L0 = 25 m, only 31% of a 0.5 m tilt's variance comes from periods above 5 m, against 81% under the P0 prior.
  - Two 0.5 m tilts offset 3.4 m across the wind correlate at 0.03. That offset is what a 3° direction error produces at 65 m (`aperture_scales.json`).
- **Done when:** layout gains are reported per height band and per helper aperture, with the wind direction estimated from data.

---

## C. Engineering (open)

### C1 Integrate the shutter to a tolerance (F9)

*Adjudication: Modify.*

- **What:** use an analytic exposure result where possible (G04). Otherwise refine the quadrature until an observable-specific tolerance on the integrated response is met.
- **Why:** the 2-node rule is off by about 0.1% for the checked partial-overlap response. Four nodes fix that row, but a fixed node count does not cover other tapers or longer exposures.
- **Done when:** the G04 analytic attenuation test passes and each response meets its registered tolerance.

### C2 Model helper absolute pointing and jitter (J1, J4)

*Adjudication: Uphold. Architecture L439 already calls for this test.*

- **What:**
  - Add mount tracking error, wind shake and the guide loop.
  - Test common-tilt rejection: once common tilt is removed, the P0 helper signal disappears entirely.
- **Done when:** at equal photon counts, three approaches are compared, including measured jitter and photon noise: absolute tilt, restoration from synchronized guide commands, and per-telescope common-tilt rejection.

### C3 Key covariances fully and test station outages

*Adjudication: Modify.*

- **What:**
  - Key the available-row covariance by sensor state *and* target, relative times, weights and noise, atmospheric prior and estimator version. `measurement.py` L75–88 already specifies a partial key.
  - Recondition for the available rows.
  - Test outages, stale data, re-pointing and fallback.
- **Why:** today the keys are only hashed (`fixed_sector_pilot.py` L302), and every P0 row is always valid.

### C4 Qualify the fusion law in a toy closed loop first (F6)

*Adjudication: Uphold.*

- **What:** implement the fusion law of architecture L449 in a scalar or modal delayed loop, keeping the main calibration owner.
- **Done when** all of these pass:
  - β = 0 reproduces native feedback bit for bit;
  - ĉ = c_base gives a zero increment;
  - commands stay bounded when the forecast is stale or wrong;
  - no double correction through the integrator;
  - stability under clipping and delay jitter.
- **Then:** validate the full donor adapter and connect to the RTC (G11).

### C5 Environment and version control

*Adjudication: Modify.*

- **What:**
  - PyYAML is already declared, in the optional `examples` extra (`pyproject.toml` L11–12). My earlier "declare PyYAML" was wrong. What is missing is a documented test dependency: install the `examples` extra for tests, or add a `test` extra. The donor venv lacks PyYAML, so 2 unit tests error there.
  - Put the project under version control. It is not a repository today, so provenance relies on SHA-256 alone. Preserve the earlier dated hash records.
- **Done when:** all 17 tests pass in a clean environment built from the declared extras.

---

## D. Decision gate (open)

### D1 Gather real-air evidence before any site or hardware decision (F2; report §7)

*Adjudication: Modify. Gather mode- and geometry-matched real-air evidence before hardware commitment; reject the 0.1 / 0.3 rule; calibrate a conditional endpoint; keep "inconclusive" as a possible result. The redesign below was made after the adjudication's reading and has not been adjudicated.*

This replaces an earlier version with free-standing 0.5 m stations and a downwind receiver. A downwind station sits in the enclosure wake, and free-field coherence near the ground is not the coherence of the air the main beam sees.

- **Experiment:**
  - *Receiver:* the main WFS of an existing enclosed 4–10 m telescope, using pseudo-open-loop slopes.
  - *Senders, upwind only:* one on the wind line at about 65 m, and one crosswind control at the same distance.
  - *Sender hardware:* 1–2 m aperture with a coarse Shack–Hartmann with 50 cm subapertures. Star pairs of several separations are needed, because a pair separated by Δθ profiles only up to D/Δθ (SLODAR, Wilson 2002). A cheaper alternative is a crosswind line of 3–5 single-lenslet 0.5 m units.
  - *Stars:* each sender observes several bright stars, including the receiver's guide star.
- **The one variable changed:** sender on the wind line vs crosswind, at the same distance, recorded simultaneously.
- **Primary endpoint:**
  - Per height band, the conditional skill at the transit lag d/V_l. This is the fractional reduction in the error of forecasting the receiver's future slopes when the sender's data are added to the receiver's own history.
  - Take wind-line minus crosswind.
  - Use signed lags and directions predicted independently. A local anemometer alone does not identify the optical ground-layer wind.
  - Search the landing point and transport vector in 10–30 s windows. Calibrate the search on time-shuffled episodes and opposite lags.
  - Tune and confirm on separate nights.
- **Nuisances:**
  - Measure mount and guide commands independently.
  - Report raw and noise-corrected cross-covariance per axis and band, and propagate the calibration uncertainty. The 1/(1 + f) correction assumes independent noise; coherent wind shake can bias either way.
- **First:** run the same analysis on synthetic data, with a von Kármán multilayer profile, band-specific decorrelation, the config's dome wake and receiver-only noise (see B6). This registers the height bands, lag windows, predictor class and Δ_min, the smallest conditional skill worth acting on. It also sets the number of nights from a power calculation.
- **Decision rule,** in the band from the enclosure top to ≈ Vτ/θ:
  - Interval above Δ_min: continue to P2. Once the enclosure is modelled, the frozen-flow results become a meaningful upper bound.
  - Interval below Δ_min, with skill only above Vτ/θ or nowhere: the main telescope's own off-axis WFS covers whatever is previewable. Stop the exterior-ring approach for the scales and geometry the sender measures.
  - Interval spanning Δ_min: inconclusive. Report what could have been detected.
  - The earlier fixed 0.3 / 0.1 correlation gates are withdrawn, following the adjudication.
