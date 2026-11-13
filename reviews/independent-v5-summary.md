# Independent review v5: summary for adjudication

**Related files:**
- [Full review report](independent-v5-review.md)
- [One-page conclusion for the project lead](independent-v5-conclusion.md)
- [Recommendations](independent-v5-recommendations.md)
- [First-round adjudication](adjudication-v5.md)
- [Evidence scripts and outputs](evidence/v5/)

**Subject:** "Distributed Upwind Wavefront Sensing for Predictive AO". The review concentrates on the two P0 experiments: the fixed-sector layout comparison and the same-geometry signal switch.

**Revised 13 November 2026, twice.**
- *First revision.* The recommended experiment (§5) is redesigned. The enclosure point is added to J1 and F2, and the helper-aperture point to F4.
- *Second revision.* All verdicts of the first-round adjudication are folded in. I accepted every correction. The report's §9 lists each verdict, my response and where the text changed. The project-document wording was revised again (round 2, R1–R14).

## 1. Three direct answers

1. **Most reliable claim: the P0 numbers reproduce independently.**
   - **Reproduction.** I wrote a model that imports no project code and re-scored all 1,024 paired episodes.
     - Under the registered 2-node shutter rule my rescore covers 500 ms only: per-episode relative error ≤ 1.2 × 10⁻⁵, entry-region contrast exactly −197.72 nm², paired population difference within 0.0003 nm², arm risks within 0.011 nm².
     - With 4 nodes it covers all leads, to ≤ 4 × 10⁻⁴ relative.
     - The adjudication's independent 2-node replay covers all leads, to ≤ 3.1 × 10⁻⁷.
   - **Toy-model gain.** The model has one frozen layer, with the prior and wind known. The narrow upwind sector improves on main-only at 500 ms: 11.6% over the whole pupil and 18.2% in the entry region (population values).
   - **The gain is directional.** Mirroring the stations downwind, or truly reversing the wind at fixed pads, leaves almost no entry gain (0.008% and 0.009%).
   - **The geometric null holds.** The 65 m exterior ring has zero coverage with ≤ 3 s of history, exactly.
2. **Most easily misread: the signal switch's "−19.42% share" and "all 15 cells negative".**
   - **The blind arm is an oracle instrument.** It cannot be built and is not information-nested with the visible arm. Non-nesting alone fixes no sign.
   - **At 10 ms the sign follows from theory.** The scored target, including its piston reference, holds no injected energy, so the population contrast is ≤ 0 at any amplitude.
   - **At 100 and 500 ms the sign is computed.** It depends on amplitude. On physical entry it turns positive between 100 and 200 nm/m at 100 ms (root ≈ 153 nm/m) and between 400 and 800 nm/m at 500 ms (≈ 532 nm/m).
   - **The injected component is tiny.** It holds 0.14% of the entry-region error, and its recovery equals 0.75% of the main → visible gain.
   - **A second misreading:** "500 ms" is a forecast lead under frozen flow. It is not a useful horizon and not an RTC latency.
3. **Ready for the next phase?**
   - **Yes,** for the next simulation phase.
   - **No,** for claims of horizon extension, closed-loop science gain or an installable array.

## 2. The four judgments and their grades

**Grades:**
- **A**: derived and reproduced with independent code.
- **B**: holds in the toy model; untested in real conditions.
- **C**: plausible from theory or literature; untested in project data.
- **D**: not supported by current evidence.

| Judgment | Conclusion | Grade |
|---|---|---|
| J1 When can the array directly sample air that will enter the main path? | The zero- and positive-coverage cases recompute exactly. The exact coverage test is a vector footprint intersection; footprint intersection, survival of information and layer alignment are separate conditions. 1.61% of the 500 ms entry crescent lies inside the swept footprints. Multilayer, guide-star and dome questions exist only in the design. A ground helper's surface-layer air does not reach the main beam, which sees in-dome air and air above the enclosure top. High layers (above ≈ Vτ/θ, about 3.4 km for θ = 5′, 10 m/s, 0.5 s) can be previewed by the main telescope's own off-axis WFS. The helpers' niche is the band in between | Geometry A; exterior ring under frozen flow B; multilayer/guide/dome C; surface layer reaching the main beam D; niche band C |
| J2 How much do auxiliary data add beyond main WFS history? | Directional information exists in the toy. 98.5% of the entry-region improvement falls outside the swept footprints, a location partition, not a mechanism share. Its size depends on the prior (11–18%), main sampling and coherence. The sensitivities are not an additive partition. Tomographic separation untested | Existence B; size C; mechanism attribution D; tomography D |
| J3 Is horizon extension demonstrated? | The 500 ms error difference holds in the toy. A continuous useful window is not shown: both arms are right-censored at 500 ms (lowest simultaneous lower bound 0.617). Root-solved population crossings give extensions of 1–140 ms for single lifetimes 0.25–4 s, 111 / 185 ms frozen. Real RTC latency is not addressed, and area alone does not bound WFE | (a) A/B; (b) D; (c) D |
| J4 Closed-loop science and an installable array | No closed-loop, science-image or site evidence. The donor has feedback interfaces; the timed predictive increment into the main loop is missing. A co-pointed exterior ring needs long coherence at the informative scales | D |

## 3. Key numbers (evidence in `evidence/v5/`, or the adjudication's `evidence/adjudication-v5/` where marked)

- **Horizon (oracle estimator, population limit):**
  - Registered leads: both arms right-censored at 500 ms (adjudication `skill_bands.json`: lowest simultaneous lower bound 0.6174).
  - Single-lifetime M14: extension 0 on my exploratory grid. Root-solved crossings give 1.1–57.5 ms (whole) and 8.3–139.7 ms (entry) for t_c = 0.25–4 s (adjudication `coherence_check.json`; my earlier interpolated 1–141 ms is withdrawn).
  - Frozen flow: 3,776 → 3,888 ms (whole), 3,701 → 3,886 ms (entry).
  - The horizon itself is about 1.0–1.4 × t_c (`horizon_decorrelation.json`).
- **Decorrelation (500 ms entry-region gain):**
  - Narrow sector: 18.3% → 3.1% at a single t_c = 1 s.
  - 65 m exterior sector: 20.5% → 1.5% at t_c = 4 s → 0.14% at t_c = 2 s (`decorrelation_study.json`).
  - Band-specific lifetimes (2 m / 5 m spline bands), 65 m sector: 1.14% at 1 s / 4 s, 4.95% at 1 s / 10 s, 13.9% at 1 s / frozen (adjudication).
- **Main WFS resolution** (fixed total flux, fixed 0.2″ spot):
  - In-pupil control, whole-pupil gain at 500 ms: 3.87% with 8×8, 0.37% with 16×16, 0.12% with 32×32. At 10 ms the 16×16 in-pupil arm still gains 2.98% on entry.
  - Narrow vs in-pupil at 10 ms: −0.95% with 8×8, +0.30% with 16×16, +0.11% with 32×32; the sign reverses (`pop_main_res.json`). A symmetrized pupil gives −0.969 / +0.315 / +0.086% (adjudication).
  - Median per-lenslet slope error rises 4.40 → 8.81 → 17.62 nm/m. No tested pitch is sub-metre.
- **Prior dependence:** 500 ms entry-region gain 10.98% / 14.27% / 18.21% (`pop_prior.json`).
- **Helper aperture** (one-axis tilt; von Kármán L0 = 25 m vs P0 prior; `aperture_scales.json`):
  - Share of a 0.5 m tilt's variance from periods above 5 m: 31% (von Kármán) vs 81% (P0 prior). For a 2 m aperture: 70%.
  - Mean tilt correlation of two 0.5 m apertures offset across the wind: 0.28 at 1 m, 0.09 at 2.3 m, 0.03 at 3.4 m (P0 prior: 0.81, 0.33, 0.12).
  - At 65 m, a 3° wind-direction error is a 3.4 m miss.
- **Star availability for multi-star senders** (Gaia DR3, 42 fields; `star_counts.json`):
  - Within 15′ there are typically 13–14 stars with G < 13 at |b| ≥ 45° (range 7–25), and more at lower latitude.
  - Within 5′ there are typically only 0–2 at high latitude.
  - Close star pairs (1′–3′), needed to profile up to a few kilometres, are scarce at |b| ≥ 45°: a median of 2–5 pairs at G < 13, and 0–1 at G < 12. Wide pairs (8′–30′) are plentiful.
  - Wilson's (2002) SLODAR criterion, about 200 photons per subaperture per exposure, needs V ≈ 12.6 for 50 cm subapertures and V ≈ 10.4 for 25 cm ones (`aperture_scales.json`).
- **Signal-switch amplitude sweep** (four shutter nodes; two-node roots from the adjudication):
  - 10 ms: zero at zero amplitude, negative at every positive amplitude, tending to −72.52 nm² (`limit_check_10ms.txt`).
  - 100 ms: −40.9 at 100 nm/m, +60.9 at 200 nm/m; root ≈ 153 nm/m.
  - 500 ms: −106.0 at 400 nm/m, +313.7 at 800 nm/m; root ≈ 532 nm/m (`pop_amplitude.json`).
  - Primary endpoint: −197.72 nm²; simultaneous intervals [−246.54, −148.90] (published), [−246.41, −149.03] (adjudication bootstrap), [−253.58, −141.86] (Bonferroni); 646 of 1,024 episodes favour blind.
- **Servo lag:** the area that enters during a 2 ms lag is 6.5 × 10⁻⁴ of the pupil. This bounds fresh area only, not WFE.
- **Monte Carlo vs population:**
  - Narrow vs main at 500 ms: MC 12.29% / 19.94%; population 11.66% / 18.21% (pilot scoring rule) or 11.63% / 18.21% (refined).
  - Narrow vs in-pupil: MC 8.69% / 17.61%; population 8.09% / 16.18% (pilot scoring rule) or 8.07% / 16.18% (refined). Both lie inside the pointwise intervals.

## 4. Findings, ranked by impact

| ID | Category | One line |
|---|---|---|
| F1 | Statistical interpretation + model assumption | The project's central question (horizon extension) is not answered; P0's registered window cannot answer it, though the model can be evaluated beyond it |
| F2 | Model assumption | The gain depends critically on comoving coherence; an installable exterior ring needs long coherence at the informative scales, for the air above the enclosure top, measured at the main beam. Band-specific lifetimes can preserve part of the exterior gain |
| F3 | Statistical interpretation | The signal switch is a non-nested oracle contrast; only its 10 ms sign follows from theory, and the later signs depend on amplitude |
| F4 | Model assumption | The layout gain is directional; most of the improvement falls outside the swept footprints (location, not mechanism); its size depends on the prior and on the helper aperture. P0's 0.5 m helpers see a smoother field than real ones and never pay for wind-direction error |
| F5 | Model assumption | The in-pupil control's gain and the 10 ms sign depend on the coarse 8×8 main WFS; the sweep's photon and spot law is an assumption |
| F6 | Unverified engineering | Closed-loop relevance is untested; the predictive increment into the main loop is unbuilt and risks double correction |
| F7 | Statistical interpretation | Report the population limit as primary, with its quadrature; the MC estimates lie 0.6–1.7 pp above the population values on these draws |
| F8 | Model assumption | The registered narrow sector is not optimal even in the toy; rankings change with lead and region |
| F9 | Implementation error | The 2-node shutter rule is off by about 0.1%; negligible; use a tolerance on integrated response |
| F10 | Statistical interpretation | Minor citation and config labelling items; five stale PDFs, since regenerated |

## 5. The single recommended next experiment

**An upwind, multi-star coherence test whose receiver is the main WFS of an existing enclosed telescope.** This replaces an earlier design with free-standing 0.5 m stations and a downwind receiver. That design would have measured free-field or dome-wake coherence, not the air the main beam sees.
- **Receiver:** the main WFS of an enclosed 4–10 m telescope, using pseudo-open-loop slopes.
- **Senders, upwind only:** one on the wind line at about 65 m, and one crosswind control at the same distance. No station downwind.
- **Sender hardware:** 1–2 m aperture with a coarse Shack–Hartmann with 50 cm subapertures; smaller subapertures run out of stars. A cheaper alternative is a crosswind line of 3–5 single-lenslet 0.5 m units.
- **Stars:** several bright stars per sender, including the receiver's guide star.
  - Star pairs separate layers (SLODAR, Wilson 2002). A pair separated by Δθ resolves d_sub/Δθ up to D/Δθ, so pairs of several separations are needed.
  - Star differencing cancels the sender's own surface layer and mount jitter.
- **The one variable changed:** sender on the wind line vs crosswind, at the same distance, recorded simultaneously.
- **Primary endpoint:**
  - Per height band (enclosure top to 1 km, 1–3 km, above 3 km), the conditional skill: the fractional reduction in the error of forecasting the receiver's future slopes when the sender's data are added to the receiver's own history.
  - Search the landing point and transport vector in 10–30 s windows. Calibrate the search on time-shuffled data and opposite lags, and tune and confirm on separate nights.
  - Take the wind-line minus crosswind difference, with a simultaneous 95% interval.
- **Decision rule,** in the band from the enclosure top to ≈ Vτ/θ, against a minimum worthwhile conditional skill Δ_min registered in advance:
  - Interval above Δ_min: the helpers have a niche the main telescope cannot fill; continue to P2.
  - Interval below Δ_min, with skill only above Vτ/θ or nowhere: the concept has no niche at installable distances, for the scales the sender measures.
  - Interval spanning Δ_min: inconclusive.
  - The earlier fixed 0.3 / 0.1 correlation gates are withdrawn, following the adjudication.
- **Before it:** the adjudication's proposed simulation, a fixed-pad true wind reversal on multilayer von Kármán screens with common-star and inward-steered sightlines (recommendation B6), registers the bands, lags and Δ_min.

## 6. Edits made (wording only, at the user's request)

- **Files changed, in two rounds:**
  - `README.md`
  - `docs/p0-inflow-intervention.md`
  - `docs/simulation-roadmap.md`
  - `docs/distributed-predictive-ao-architecture.md` (R06 citation; round 1 only, upheld)
  - `research/array-site-literature-index.md` (R05, R46)
  - `configs/examples/multi-ring.yaml` (comments only)
- **Round 2** (R1–R13) applies the adjudication's dispositions: E5 and E10 unchanged, the other eleven revised. R14 then removed the README's "predates this wording" label once the PDFs were regenerated. Both rounds are logged verbatim in `evidence/v5/wording-edits-before-after.md`.
- **Unchanged:** numbers, code and experiment results. All 17 unit tests pass. The YAML parses identically before and after.
- **PDFs:** the five PDFs in `output/pdf/` (overview, architecture, roadmap, inflow intervention, literature index) were regenerated on 2026-11-13 from the edited Markdown with `evidence/v5/render_pdfs.py` (mistune → headless Chrome → pypdf link rewrite), in the original layout. The superseded files are kept in `evidence/v5/superseded-pdfs/` with a manifest of old and new SHA-256 values. R14 removed the README's "predates this wording" label.
- **Not synchronized:**
  - The `multi-ring.yaml` hash in the v3 and v4 review records no longer matches the current file. This is expected.

## 7. Where this review is most open to challenge

1. **M14 is a coarse decorrelation model.** It uses one t_c for every spatial scale. The adjudication showed what this costs: with the 5 m band lasting 10 s while the 2 m band decorrelates in 1 s, the 65 m sector keeps 4.95% instead of ≈ 0. F2 now states this, but the band lifetimes themselves are uncalibrated. For 0.5 m helpers the effect is smaller: under von Kármán with L0 = 25 m, only 31% of a 0.5 m tilt's variance comes from periods above 5 m.
2. **t_c ≈ 0.75 s is my own construction.** Guesalaga et al. (2014) report a linear decay slope of −1.33 s⁻¹ in correlation-peak energy, with data only up to the 8 m pupil-crossing time (about 1 s). Matching that slope to an assumed exponential gives 0.75 s; a straight line reaches 1/e at 0.475 s. Their reduction also removes each WFS's global tilt.
3. **Every number comes from the project's spline-prior toy model.** It has one layer and known wind. A von Kármán or multilayer prior will change the values; I claim direction and order of magnitude, not exact figures.
4. **The horizon numbers are the adjudication's, not mine.** My first version used a log-linear interpolation that my script did not implement or save. J3 now quotes the adjudication's root-solved crossings, which I checked against its JSON but did not recompute. They cover only the narrow sector with an 8×8 main WFS.
5. **The 65 m exterior ring with 4.2 s of history is a scenario I constructed.** The project never claimed it.
6. **The recommended experiment's decision rule is not yet calibrated.** The earlier 0.3 and 0.1 gates did not come from a power calculation, and the adjudication rejected them. They are replaced by a registered Δ_min on conditional skill, whose value is still to be set. Wind direction is observed, not controlled, so fixed upwind stations work only on some nights, and results need stratifying by wind speed. Receiver-only terms (in-dome air, mirror seeing, reconstruction error) bias the normalized correlation low by about 1/(1 + f), if they are independent of the signal; coherent wind shake can bias it either way.
7. **The enclosure argument is physical, not computed.** The claim that a ground helper's surface layer does not reach the main beam, and the niche band from the enclosure top to ≈ Vτ/θ, rest on geometry and flow reasoning. Neither the project nor this review simulates the enclosure. The aperture numbers depend on L0: with L0 → ∞, two 0.5 m tilts 3.4 m apart still correlate at 0.36, against 0.03 at L0 = 25 m. The first-round adjudication did not see these additions.
8. **The literature check is incomplete.** The DOI lookup service failed with TLS errors, so most links were not re-resolved. Later, Crossref answered direct queries, and the metadata for Wilson (2002, SLODAR), Gaia DR3 and Riello et al. (2021) were checked there. Wilson (2002) was also checked against the paper itself. Key passages in Cunningham, Guesalaga and Kaiser were checked against the PDFs; for the weather and ocean sources I judged transferability only and did not re-verify their numbers.
9. **F3 criticises framing, not concealment.** The project's documents already admit several limits: virtual stations, a different population, pointwise intervals, and attribution that "remains undetermined". My criticism targets the headline framing and the robustness implied by "all 15 cells negative". The adjudication also corrected my own overstatement, that the design fixes every sign.
10. **The round-2 wording edits also need adjudication.** They follow the adjudication's suggested clauses closely but not verbatim; check whether they are accurate and whether they go too far.

## 8. Propositions that can be checked directly

- **The garbling argument:** blind − visible ≤ 0 for the population risk whenever the scored target, after the scoring operator and its whole-pupil piston reference, carries no injected energy. Woodbury form: −g² tr[W U (I + g²K)⁻¹ Uᵀ]. Check with `limit_check_10ms.py`: projecting out the injected-response subspace gives −72.52, against −72.51 from the sweep.
- **Downwind mirror vs wind reversal:** they are only approximately equal in P0. Edge-lenslet ownership breaks the reflection symmetry for 383 of 3,209 pupil samples; symmetric midpoint sampling restores equality (adjudication `layout_check.json`).
- **Helper aperture:** `aperture_scales.py` reproduces the Kolmogorov one-axis G-tilt coefficient (0.167 against ≈ 0.17 in the literature) before computing the scale shares and cross-wind correlations.
- **Recomputation commands:** see §8 of the full report. Environment: Python 3.14.3, NumPy 2.5.4, SciPy 1.18.1.
