# Wording edits made after review v5: before and after

The project folder is not a git repository, so this file records every edit verbatim. Each entry gives the exact text that was replaced (**Before**) and its replacement (**After**). No numbers, code or result files were changed. Edits were made on 2026-11-13 at the user's request (recommendations A1–A6). A second round (R1–R14, at the end of this file) revised them after the first-round adjudication; where the two differ, the round-2 text is current.

## E1. README.md, "What the first comparison found" (A2, A3)

**Before**
> improved the **500 ms** forecast both over the whole pupil and over the newly entering region. The result depends on prediction time: at 10 ms the same change worsened the whole-pupil score relative to the in-pupil control. The near-edge stations

**After**
> improved the **500 ms** forecast both over the whole pupil and over the newly entering region. Here 500 ms is a forecast lead under frozen translation, not a demonstrated useful horizon or a control latency. Under the registered skill rule, both this arm and the main-only reference stay far above the threshold at every tested lead, so P0 cannot show a horizon extension. The result depends on prediction time: at 10 ms the same change worsened the whole-pupil score relative to the in-pupil control. That short-lead ordering reflects the coarse 8 × 8 main WFS (4.875 m lenslets). In an independent population calculation, the in-pupil gain nearly vanishes with 16 × 16 or 32 × 32 main sampling and the 10 ms ordering reverses. [Independent review v5](reviews/independent-v5-review.md) The near-edge stations

## E2. README.md, interval sentence in the same section (A3, A4)

**Before**
> The respective paired, pointwise 95% intervals were 7.29–10.06% and 15.22–19.99%, across 256 independent synthetic realizations.

**After**
> The respective paired, pointwise 95% intervals were 7.29–10.06% and 15.22–19.99%, across 256 independent synthetic realizations. Because the prior is known, the exact population values can be computed directly: 8.07% and 16.17%. The in-pupil sector is not a neutral control, since most of its own gain comes from the coarse main WFS.

## E3. README.md, "What the same-geometry signal switch found" (A1)

**Before**
> Their mixed slopes made the background harder to estimate. The signed contribution of sensing these patches was −197.72 nm² on the entry region (simultaneous 95% interval −246.54 to −148.90), or −19.42% of the main-to-visible array gain. All 15 lead–region combinations showed a net error penalty from the switch. The earlier geometry comparison concerns a different population. [Measurements, intervals and error decomposition](docs/p0-inflow-intervention.md) · [Printable experiment report](output/pdf/p0-inflow-intervention.pdf)

**After**
> Their mixed slopes made the background harder to estimate. The paired difference on the entry region was −197.72 nm² (simultaneous 95% interval −246.54 to −148.90).
>
> Read this as a property of the chosen injection, not as a measure of how much directly sensed incoming air contributes to a forecast. The blind arm is a counterfactual instrument: it receives the helper slopes with the injected part removed, which no real sensor can do. Blind and visible are therefore not information-nested, and the design fixes the sign of their difference. At 10 ms no patch has reached the pupil, so the penalty is certain at any amplitude. At 100 ms the population sign reverses between 100 and 200 nm/m. The penalty seen in all 15 lead–region cells is therefore not a robustness result. At 500 ms the injected field holds about 0.14% of the main-only entry-region error and accounts for 0.75% of the main-to-visible gain. The experiment cannot apportion the earlier geometry gain, which concerns a different population. [Measurements, intervals and error decomposition](docs/p0-inflow-intervention.md) · [Independent review v5, finding F3](reviews/independent-v5-review.md) · [Printable experiment report (predates this wording)](output/pdf/p0-inflow-intervention.pdf)

## E4. docs/p0-inflow-intervention.md, second opening paragraph (A1)

**Before**
> With the helper response enabled, the full array still improved on the main WFS alone: the corresponding physical-entry RMSE was **79.63 nm** with main telemetry only. The switch accounts for a **signed −19.42%** of this injected experiment's main-to-array MSE improvement at 500 ms (pointwise 95% CI −23.67% to −15.50%). The earlier layout comparison's 17.61% entrance-region improvement has a different truth population and comparator. Its share attributable to naturally occurring incoming turbulence remains undetermined.

**After**
> With the helper response enabled, the full array still improved on the main WFS alone: the corresponding physical-entry RMSE was **79.63 nm** with main telemetry only. Dividing the switch's paired difference (−197.72 nm²) by that main-to-visible improvement gives a signed ratio of −19.42% at 500 ms (pointwise 95% CI −23.67% to −15.50%).
>
> This ratio is not an attribution share. The blind arm is a counterfactual instrument: it receives the helper slopes with the injected part removed, which no real sensor can do. Blind and visible are not information-nested, so the sign of their difference follows from the design (injection amplitude and lead) and is not discovered by the experiment. The injected field holds about 0.14% of the main-only entry-region error at 500 ms. The earlier layout comparison's 17.61% entrance-region improvement has a different truth population and comparator. Its share attributable to naturally occurring incoming turbulence remains undetermined, and this experiment cannot determine it. [Independent review v5, finding F3](../reviews/independent-v5-review.md)

The trailing links on this paragraph ([Earlier comparison], [Second-round attribution rule], [Registered configuration]) were kept, after the new link.

## E5. docs/p0-inflow-intervention.md, third section heading, definition and table header (A1)

**Before**
> ## How much of the gain came from the injected signal?
>
> The signed reduction is the blind MSE minus the visible MSE, in nm². A negative value means that enabling the response raised total wavefront error. “Share of array gain” divides this contrast by main-only MSE minus visible MSE for the same injected truth. All 15 denominators were positive with pointwise 95% lower bounds above zero. The share describes this switch in this experiment and can be negative.
>
> | Lead | Region | MSE reduction [simultaneous 95% CI], nm² | Reduction vs blind, % | Share of array gain [pointwise 95% CI], % |

**After**
> ## Paired effect of sensing the injected signal
>
> The signed reduction is the blind MSE minus the visible MSE, in nm². A negative value means that enabling the response raised total wavefront error. The last column divides this contrast by main-only MSE minus visible MSE for the same injected truth. All 15 denominators were positive with pointwise 95% lower bounds above zero. Because the blind arm cannot be realized and is not nested with the visible arm, this ratio is a signed descriptive quantity for this switch in this experiment. It is not the share of the array gain attributable to the injected signal, and it can be negative.
>
> | Lead | Region | MSE reduction [simultaneous 95% CI], nm² | Reduction vs blind, % | Ratio to main-to-visible gain [pointwise 95% CI], % |

## E6. docs/p0-inflow-intervention.md, figure caption (A1)

**Before**
> Points show empirical MSE differences. Bars give simultaneous 95% intervals. The panels use the same vertical scale. Every interval lies below zero, including the prespecified 500 ms physical-entry endpoint.

**After**
> Points show empirical MSE differences. Bars give simultaneous 95% intervals. The panels use the same vertical scale. Every interval lies below zero, including the prespecified 500 ms physical-entry endpoint. The three 10 ms cells are negative by construction: no patch has reached the pupil, so sensing it can only cost background precision. At the other leads the sign depends on the injection amplitude (see Sensitivity and verification).

## E7. docs/p0-inflow-intervention.md, new paragraph after the sensitivity table (A1)

**Inserted** between the row "Only station 0, at sector edge" and the paragraph beginning "At zero injection amplitude":
> These variants cover 500 ms only. An independent population sweep at the same geometry shows that the sign depends on amplitude. On the physical entry region at 100 ms, the difference is −40.9 nm² at 100 nm/m, +60.9 nm² at 200 nm/m and +533.8 nm² at 400 nm/m. At 500 ms it turns positive between 400 nm/m (−106.0 nm²) and 800 nm/m (+313.7 nm²). At 10 ms it stays negative for every amplitude and saturates at −72.5 nm². The penalty at the registered amplitude is therefore not robust across injection populations. [Independent amplitude sweep](../reviews/evidence/v5/pop_amplitude.json) · [Large-amplitude limit check](../reviews/evidence/v5/limit_check_10ms.txt)

## E8. docs/p0-inflow-intervention.md, closing paragraph (A1)

**Inserted** before the closing "[Simulation roadmap](simulation-roadmap.md)" link:
> A realizable, information-nested alternative to the blind/visible switch keeps the geometry fixed and removes only the helper exposures whose transported footprints enter the crescent.

## E9. docs/simulation-roadmap.md, "P0 measured results" (A2, A3, A4)

**Before**
> At 10 ms it worsened whole-pupil MSE by 1.21% against that same control. This population Wiener estimator uses a known compact spline prior, prescribed Gaussian centroid noise and a coarse SH sampling. Its paired uncertainty bands are pointwise across 256 independent test draws, and the scored target is raw piston-removed OPD.

**After**
> At 10 ms it worsened whole-pupil MSE by 1.21% against that same control. That short-lead ordering reflects the coarse 8 × 8 main WFS. In an independent population calculation, the in-pupil gain nearly vanishes with 16 × 16 or 32 × 32 main sampling, and the 10 ms ordering reverses. This population Wiener estimator uses a known compact spline prior, prescribed Gaussian centroid noise and a coarse SH sampling. Its paired uncertainty bands are pointwise across 256 independent test draws, and the scored target is raw piston-removed OPD. Because the prior is known, the exact population values of the two 500 ms contrasts can be computed: 8.07% and 16.17%. Both the narrow arm and S2 pass the registered skill threshold at every tested lead, so h_use is right-censored at 500 ms for both and no horizon extension is shown. [Independent review v5](../reviews/independent-v5-review.md)

## E10. docs/distributed-predictive-ao-architecture.md, reference R06 (A5)

**Before**
> | R06 | Correia & Teixeira (2014), §2A, especially Eqs. 1–3, 7–8 and 14.

**After**
> | R06 | Correia & Teixeira (2014), §2A, Eqs. 1–3 and 7–8; §2B, Eq. 14.

## E11. research/array-site-literature-index.md, reference R05 (A5)

**Before**
> Section 3.3 proposed 40–50 telescopes of 0.2–1.0 m around an ELT for preview of a few milliseconds. Section 3.4 discusses

**After**
> Section 3.3 proposed, as a concept, 40–50 telescopes of 0.2–1.0 m at several tens of metres around an ELT dome. It presented them as an alternative route to predicting the next few milliseconds. The paper gives no simulation or measurement, so it supports the idea but not any performance figure. Section 3.4 discusses

## E12. research/array-site-literature-index.md, reference R46 (A5)

**Before**
> Validate optical correlation versus spatial band and full sample-to-target age; a single coherence time cannot be inferred for every layer. |

**After**
> Validate optical correlation versus spatial band and full sample-to-target age; a single coherence time cannot be inferred for every layer. These are all-layer statistics from 1.5 m and 3.5 m apertures. They do not give the layer-specific comoving coherence at 20–65 m baselines and 2–5 s transits that an exterior helper ring needs. |

## E13. configs/examples/multi-ring.yaml (A6)

**Inserted** immediately before the `atmosphere:` key (comments only; the parsed YAML is unchanged):
```yaml
# The atmosphere, dome_wake and study sections below are declarative only.
# src/dpao/layout.py reads auxiliary_array, site and sky; no current code reads these sections.
```

---

# Round 2: revisions after the first-round adjudication

These edits revise the round-1 wording (E1–E13) following [`adjudication-v5.md`](../../adjudication-v5.md), which upheld E5 and E10 and asked for changes to the other eleven. The suggested replacement clauses in its "Disposition of the document edits" table were the starting point. Edits were made on 2026-11-13 at the user's request. No numbers in results files, code or configuration values were changed; the YAML edit touches comments only. **E5 and E10 are upheld and unchanged (no R5 or R10).** Each **Before** below is the text as it stood after round 1.

## R1 (revises E1). README.md, "What the first comparison found", horizon and resolution sentences

*Why:* keeps right-censoring and adds the retrospective simultaneous bound; states the sensor law and pitches for the 10 ms reversal; drops "nearly vanishes", which held only on the whole pupil at long lead.

**Before**
> Under the registered skill rule, both this arm and the main-only reference stay far above the threshold at every tested lead, so P0 cannot show a horizon extension. The result depends on prediction time: at 10 ms the same change worsened the whole-pupil score relative to the in-pupil control. That short-lead ordering reflects the coarse 8 × 8 main WFS (4.875 m lenslets). In an independent population calculation, the in-pupil gain nearly vanishes with 16 × 16 or 32 × 32 main sampling and the 10 ms ordering reverses. [Independent review v5](reviews/independent-v5-review.md)

**After**
> At the five tested leads both this arm and the main-only reference stay above the registered 0.05 skill threshold; a retrospective paired analysis puts even the lowest simultaneous lower bound above 0.61. Both horizons are therefore right-censored at 500 ms, and P0 cannot show a horizon extension. The result depends on prediction time: at 10 ms the same change worsened the whole-pupil score relative to the in-pupil control. That short-lead ordering depends on the coarse 8 × 8 main WFS (4.875 m lenslets). When the main sampling is refined to 16 × 16 or 32 × 32 (2.44 m and 1.22 m lenslets) with the P0 flux and centroid-noise law, the 10 ms whole-pupil ordering reverses, and the in-pupil arm's 500 ms whole-pupil gain over main-only falls from 3.87% to 0.37% and 0.12%. [Independent review v5](reviews/independent-v5-review.md) · [Adjudication](reviews/adjudication-v5.md)

## R2 (revises E2). README.md, population values in the interval paragraph

*Why:* states both target quadratures and corrects the entry value to 16.18%; replaces "most of its own gain" with a claim the evidence supports.

**Before**
> Because the prior is known, the exact population values can be computed directly: 8.07% and 16.17%. The in-pupil sector is not a neutral control, since most of its own gain comes from the coarse main WFS.

**After**
> Because the prior is known, the population values can also be computed: 8.09% and 16.18% with the pilot's spatial scoring rule, and 8.07% and 16.18% with refined spatial integration. Both lie inside the pointwise intervals. The in-pupil sector is not a neutral control: its helpers also resolve structure that the coarse main WFS misses.

## R3 (revises E3). README.md, "What the same-geometry signal switch found"

*Why:* removes the claim that non-nesting fixes the sign; the 10 ms sign follows from theory only because the scored target is mark-free; "accounts for" becomes a component comparison; natural-turbulence attribution stated as open.

**Before**
> The paired difference on the entry region was −197.72 nm² (simultaneous 95% interval −246.54 to −148.90).
>
> Read this as a property of the chosen injection, not as a measure of how much directly sensed incoming air contributes to a forecast. The blind arm is a counterfactual instrument: it receives the helper slopes with the injected part removed, which no real sensor can do. Blind and visible are therefore not information-nested, and the design fixes the sign of their difference. At 10 ms no patch has reached the pupil, so the penalty is certain at any amplitude. At 100 ms the population sign reverses between 100 and 200 nm/m. The penalty seen in all 15 lead–region cells is therefore not a robustness result. At 500 ms the injected field holds about 0.14% of the main-only entry-region error and accounts for 0.75% of the main-to-visible gain. The experiment cannot apportion the earlier geometry gain, which concerns a different population. [Measurements, intervals and error decomposition](docs/p0-inflow-intervention.md) · [Independent review v5, finding F3](reviews/independent-v5-review.md) · [Printable experiment report (predates this wording)](output/pdf/p0-inflow-intervention.pdf)

**After**
> At 500 ms, enabling the helper response to the registered marks increased physical-entry error by 197.72 nm² (paired difference −197.72 nm², simultaneous 95% interval −246.54 to −148.90).
>
> Read this as a property of the chosen injection, not as a measure of how much directly sensed incoming air contributes to a forecast. The blind arm is an oracle instrument: it receives the helper slopes with the injected part removed, which no real sensor can do, so blind and visible are not information-nested. At 10 ms no patch has reached the scored pupil; the marks then act as independent measurement contamination, and theory says the population contrast cannot be positive. Once marks enter the target, the sign has to be computed and depends on the injection amplitude: on the physical entry region at 100 ms it turns positive between 100 and 200 nm/m. The negative intervals in all 15 cells hold for the registered 100 nm/m injection; they do not show robustness across injections. At 500 ms the injected field holds about 0.14% of the main-only entry-region error, and its recovery equals about 0.75% of the main-to-visible gain. Attribution to naturally occurring incoming turbulence remains open, and this experiment cannot apportion the earlier geometry gain, which concerns a different population. [Measurements, intervals and error decomposition](docs/p0-inflow-intervention.md) · [Independent review v5, finding F3](reviews/independent-v5-review.md) · [Adjudication](reviews/adjudication-v5.md) · [Printable experiment report (predates this wording)](output/pdf/p0-inflow-intervention.pdf)

## R4 (revises E4). docs/p0-inflow-intervention.md, second opening paragraph

*Why:* neither the ratio nor the 500 ms sign follows from non-nesting alone; "counterfactual" becomes "oracle" instrument.

**Before**
> This ratio is not an attribution share. The blind arm is a counterfactual instrument: it receives the helper slopes with the injected part removed, which no real sensor can do. Blind and visible are not information-nested, so the sign of their difference follows from the design (injection amplitude and lead) and is not discovered by the experiment.

**After**
> This ratio describes this synthetic switch and comparator; it is not an attribution share. The blind arm is an oracle instrument: it receives the helper slopes with the injected part removed, which no real sensor can do. Blind and visible are not information-nested. Neither the ratio nor the 500 ms sign follows from non-nesting alone: the sign is a computed outcome for this injection amplitude and lead.

## R6 (revises E6). docs/p0-inflow-intervention.md, figure caption

*Why:* the theorem concerns the population contrast, with equality possible; the measured intervals are a finite-sample result.

**Before**
> The three 10 ms cells are negative by construction: no patch has reached the pupil, so sensing it can only cost background precision. At the other leads the sign depends on the injection amplitude (see Sensitivity and verification).

**After**
> These intervals are a finite-sample result for the registered injection. At 10 ms no patch has reached the scored pupil, so theory gives a nonpositive population contrast, strictly negative for this geometry at positive amplitude. From 50 ms on, marks have entered the scored region, no sign theorem applies, and the sign depends on the injection amplitude (shown at 100 and 500 ms; see Sensitivity and verification).

## R7 (revises E7). docs/p0-inflow-intervention.md, paragraph after the sensitivity table

*Why:* names the shutter rule of the quoted sweep, adds the registered two-node roots and the zero-amplitude equality.

**Before**
> These variants cover 500 ms only. An independent population sweep at the same geometry shows that the sign depends on amplitude. On the physical entry region at 100 ms, the difference is −40.9 nm² at 100 nm/m, +60.9 nm² at 200 nm/m and +533.8 nm² at 400 nm/m. At 500 ms it turns positive between 400 nm/m (−106.0 nm²) and 800 nm/m (+313.7 nm²). At 10 ms it stays negative for every amplitude and saturates at −72.5 nm². The penalty at the registered amplitude is therefore not robust across injection populations. [Independent amplitude sweep](../reviews/evidence/v5/pop_amplitude.json) · [Large-amplitude limit check](../reviews/evidence/v5/limit_check_10ms.txt)

**After**
> These variants cover 500 ms only. An independent population sweep at the same geometry, using four-node shutter integration, shows that the sign depends on amplitude. On the physical entry region at 100 ms, the difference is −40.9 nm² at 100 nm/m, +60.9 nm² at 200 nm/m and +533.8 nm² at 400 nm/m. At 500 ms it turns positive between 400 nm/m (−106.0 nm²) and 800 nm/m (+313.7 nm²). Under the registered two-node rule the physical-entry roots are about 153 nm/m at 100 ms and 532 nm/m at 500 ms. At 10 ms the difference is zero at zero amplitude, negative at every positive amplitude, and tends to −72.52 nm² at large amplitude. The negative sign at the registered amplitude therefore does not carry over to other injection populations. [Independent amplitude sweep](../reviews/evidence/v5/pop_amplitude.json) · [Large-amplitude limit check](../reviews/evidence/v5/limit_check_10ms.txt) · [Adjudication](../reviews/adjudication-v5.md)

## R8 (revises E8). docs/p0-inflow-intervention.md, closing paragraph

*Why:* deletion needs a causal selector, matched controls and spatially split scores, and removes all information and photons in the deleted rows.

**Before**
> A realizable, information-nested alternative to the blind/visible switch keeps the geometry fixed and removes only the helper exposures whose transported footprints enter the crescent.

**After**
> A realizable, information-nested alternative to the blind/visible switch keeps the geometry fixed and removes complete released helper exposures, selected by a preregistered rule that uses the available wind and pointing estimates. That nested contrast measures the conditional value of those exposures. Deletion also removes their photons and any information they carry about correlated modes, so it should be paired with a matched deletion of non-entering exposures, and risk should be reported inside and outside the transported footprints. A selector that uses the true layer winds can serve as a labelled oracle sensitivity arm.

## R9 (revises E9). docs/simulation-roadmap.md, "P0 measured results"

*Why:* same corrections as R1 and R2; separates the original pointwise intervals from the retrospective simultaneous bands.

**Before**
> That short-lead ordering reflects the coarse 8 × 8 main WFS. In an independent population calculation, the in-pupil gain nearly vanishes with 16 × 16 or 32 × 32 main sampling, and the 10 ms ordering reverses. This population Wiener estimator uses a known compact spline prior, prescribed Gaussian centroid noise and a coarse SH sampling. Its paired uncertainty bands are pointwise across 256 independent test draws, and the scored target is raw piston-removed OPD. Because the prior is known, the exact population values of the two 500 ms contrasts can be computed: 8.07% and 16.17%. Both the narrow arm and S2 pass the registered skill threshold at every tested lead, so h_use is right-censored at 500 ms for both and no horizon extension is shown. [Independent review v5](../reviews/independent-v5-review.md)

**After**
> That short-lead ordering depends on the coarse 8 × 8 main WFS. When the main sampling is refined to 16 × 16 or 32 × 32 with the P0 flux and centroid-noise law, the 10 ms whole-pupil ordering reverses, and the in-pupil arm's 500 ms whole-pupil gain over S2 falls from 3.87% to 0.37% and 0.12%. This population Wiener estimator uses a known compact spline prior, prescribed Gaussian centroid noise and a coarse SH sampling. Its paired uncertainty bands are pointwise across 256 independent test draws, and the scored target is raw piston-removed OPD. Because the prior is known, the population values of the two 500 ms contrasts can also be computed: 8.09% and 16.18% with the pilot's spatial scoring rule, and 8.07% and 16.18% with refined integration; both lie inside the pointwise intervals. At the five tested leads both the narrow arm and S2 stay above the 0.05 skill threshold. A retrospective paired analysis, separate from the original pointwise intervals, gives simultaneous one-sided lower bounds of at least 0.617 across both arms, both regions and all five leads. h_use is therefore right-censored at 500 ms for both, and no horizon extension is shown. [Independent review v5](../reviews/independent-v5-review.md) · [Adjudication](../reviews/adjudication-v5.md)

## R11 (revises E11). research/array-site-literature-index.md, reference R05

*Why:* scopes the absence of performance evidence to the proposal in §3.3.

**Before**
> Section 3.3 proposed, as a concept, 40–50 telescopes of 0.2–1.0 m at several tens of metres around an ELT dome. It presented them as an alternative route to predicting the next few milliseconds. The paper gives no simulation or measurement, so it supports the idea but not any performance figure.

**After**
> Section 3.3 proposed, as a concept, 40–50 telescopes of 0.2–1.0 m at several tens of metres around an ELT dome, using bright nearby stars and windward telemetry to predict the next few milliseconds. It reports no performance simulation or measurement of that proposal, so it supports the idea but not any performance figure.

## R12 (revises E12). research/array-site-literature-index.md, reference R46

*Why:* the thresholds belong to a cumulative statistic; the transit a helper needs depends on layer, pointing, wind, target and footprint.

**Before**
> These are all-layer statistics from 1.5 m and 3.5 m apertures. They do not give the layer-specific comoving coherence at 20–65 m baselines and 2–5 s transits that an exterior helper ring needs.

**After**
> Table 1 reports cumulative autocorrelation in seven 1.5 m and 3.5 m telescope datasets, most with several layer velocities identified. It does not give layer- and band-specific comoving correlations at the separations and travel times selected by a particular helper, guide and science footprint.

## R13 (revises E13). configs/examples/multi-ring.yaml, comments above the atmosphere block

*Why:* scopes "unused" to the current executables and the three named blocks; the CLI also reads id and initial_environment_estimate.

**Before**
```yaml
# The atmosphere, dome_wake and study sections below are declarative only.
# src/dpao/layout.py reads auxiliary_array, site and sky; no current code reads these sections.
```

**After**
```yaml
# The atmosphere, dome_wake and study blocks below document proposed simulations; no current executable reads them.
# src/dpao/layout.py's generator reads auxiliary_array, site and sky; its command-line wrapper also reads id and,
# if present, initial_environment_estimate. The P0 drivers use their own JSON profiles.
```

## R14 (new). README.md, link label at the end of "What the same-geometry signal switch found"

*Why:* the five PDFs in `output/pdf/` were regenerated from the edited Markdown on 2026-11-13 (`render_pdfs.py`), so the printable report no longer predates this wording. The superseded PDFs are kept in `superseded-pdfs/` with a hash manifest.

**Before**
> [Printable experiment report (predates this wording)](output/pdf/p0-inflow-intervention.pdf)

**After**
> [Printable experiment report](output/pdf/p0-inflow-intervention.pdf)
