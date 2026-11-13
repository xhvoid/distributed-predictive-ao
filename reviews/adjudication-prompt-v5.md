# Prompt: adjudicate independent review v5

You are an independent adjudicator. You took no part in designing or implementing this project, and you did not write review v5. Your job is to decide, item by item, whether the conclusions and recommendations of review v5 should be upheld, modified or rejected. You also review the wording edits that were applied to the project documents after that review.

## Project and context

- **Project root:** `/Users/xuhan/Documents/distributed-predictive-ao`. It is not a git repository.
- **Subject:** "Distributed Upwind Wavefront Sensing for Predictive AO". Auxiliary 0.5 m telescopes around a 39 m main pupil try to sense turbulence before it enters the main pupil, to improve wavefront forecasts beyond what the main WFS history provides.
- **Evidence so far:** a P0 simulation stage with two experiments:
  - a fixed-sector layout comparison (`experiments/fixed_sector_pilot.*`);
  - a same-geometry "signal switch" intervention (`experiments/p0_inflow*`).
- **Review v5** reproduced the P0 numbers and ran extra population calculations. Its bottom line:
  - proceed to the next *simulation* phase;
  - the evidence does not support horizon extension, closed-loop science gain or an installable array;
  - before any site or hardware decision, measure comoving coherence of the air between the enclosure top and a few kilometres, at an installable baseline, with the main WFS of an enclosed telescope as the receiver.
- **Revision.** Review v5 was revised on 13 November 2026, after discussion with the user:
  - §7 was redesigned. It now uses upwind senders only, an enclosed telescope's main WFS as receiver, several stars per sender, and 1–2 m senders.
  - The enclosure point was added to J1 and F2, and the helper-aperture point to F4.
  - New evidence: `aperture_scales.py`.
  - A first-round adjudication, `reviews/adjudication-v5.md`, assessed the earlier version. Treat it as claims as well. Judge the revised version, and say where you agree or disagree with the first round.
  - A second revision folded in every first-round verdict. The report's §9 lists each verdict, the response and where the text changed. Several v5 numbers now come from the first-round evidence (`reviews/evidence/adjudication-v5/`): root-solved horizon crossings, band-specific lifetimes, the location partition of the gain, the true wind reversal and simultaneous skill bands.
  - The project-document wording was revised again (round 2, R1–R14). The log is at the end of `wording-edits-before-after.md`.

## What to read, in this order

1. `reviews/independent-v5-summary.md`: overview, key numbers and the reviewer's own list of weak points (§7).
2. `reviews/independent-v5-review.md`: the full report, with judgments J1–J4, findings F1–F10, the numerical recheck (§4), the architecture trace (§5), the literature (§6), the recommended experiment (§7) and reproduction (§8).
3. `reviews/independent-v5-recommendations.md`: recommendations A1–A6 (already applied), B1–B8, C1–C5 and D1.
4. `reviews/evidence/v5/wording-edits-before-after.md`: the verbatim before/after text of both rounds of wording edits: E1–E13, then R1–R13, which revised them after the first-round adjudication, and R14, a link label changed after the PDFs were regenerated.
5. The evidence scripts and outputs in `reviews/evidence/v5/`.
6. The project itself: `README.md`, `docs/`, `research/`, `src/dpao/`, `experiments/`, `configs/examples/`, `tests/`. Earlier reviews `reviews/independent-v3-review.md` and `reviews/independent-v4-review.md` give context; treat them as claims as well.

## Ground rules

- **Claims, not conclusions.** Treat review v5 as a set of claims to test. Where you can, derive the key result yourself before reading v5's argument for it.
- **Reproduction is not verification.** Rerunning a v5 script shows only that it reproduces. For every verdict that rests on numbers, add at least one check that does not reuse v5 code: an analytic derivation, a small independent script, or a different discretisation.
- **Do not modify anything existing.** That covers project code, configs, results and documents, and every v5 file. Write your report to `reviews/adjudication-v5-r2.md` and any scripts or outputs to `reviews/evidence/adjudication-v5-r2/`. Do not overwrite the first-round files.
- **State your confidence.** If you cannot check something, say what is missing and which verdict it affects.
- **Language.** Write all files in English. Give the user a short summary in Chinese in your final chat reply.

## Environment

- **Python for the P0 and evidence scripts:** `/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python` (Python 3.14.3, NumPy 2.5.4, SciPy 1.18.1; pinned donor commit `556c3273…`). Use `-B` so no `__pycache__` is written.
- **Unit tests** need PyYAML, which the system Python has: `PYTHONPATH=src python3 -B -m unittest tests.test_fixed_layout`. 17 tests should pass.
- **Recomputation commands** for every v5 result are in §8 of the v5 report.

## Priority checks, most decision-relevant first

1. **Decorrelation and horizon (F1, F2).**
   - Check that `decorrelation_study.py` and `horizon_decorrelation.py` implement the project's M14 model correctly (architecture doc, L430):
     - measurement–measurement covariance G_ij · exp(−|a_i − a_j|/t_c);
     - target–measurement factor exp(−(τ + a_i)/t_c);
     - the skill reference;
     - the h_use crossings. v5 now quotes the first round's root-solved crossings in place of its own unsaved interpolation; check them independently.
   - The first round found that band-specific lifetimes change the 65 m result (4.95% at 1 s / 10 s; 13.9% at 1 s / frozen). Check this with your own calculation, and judge whether v5's revised F2 and conclusion state it fairly.
2. **Signal switch (F3).**
   - Verify the garbling argument: the population blind − visible ≤ 0 whenever the scored target, including its whole-pupil piston reference, holds no injected energy.
   - Verify the amplitude sweep's sign changes, the two-node roots (about 153 and 532 nm/m) and the 10 ms limit check (`limit_check_10ms.py`).
   - v5 withdrew "the design fixes the sign" after the first round. Judge whether the revised wording, a theorem at 10 ms and a computed outcome at 100 and 500 ms, is correct and complete.
3. **Main WFS resolution (F5).**
   - Check that the 16×16 and 32×32 main WFS runs in `population_study.py` are physically consistent: lenslet fill, photons and noise per lenslet.
   - Does the reversal of the 10 ms ordering hold up?
4. **Transport specificity (F4).**
   - v5 now says the downwind mirror only approximates a true wind reversal (edge-lenslet ownership breaks the symmetry for 383 of 3,209 samples; 0.008% vs 0.009% on the 500 ms entry region). Check this.
   - v5 replaced "mostly prior extrapolation" with a location partition: 1.46% of the entry-region improvement inside the swept footprints, 98.54% outside. Check that it no longer claims a mechanism share anywhere.
   - Check the helper-aperture claims in `aperture_scales.py` and `aperture_scales.json`:
     - the von Kármán spectrum, G-tilt filter and P0 spline spectrum;
     - the shares of tilt variance by spatial period (0.5 m: 31% above 5 m at L0 = 25 m, against 81% under the P0 prior);
     - the cross-wind correlations (0.03 at 3.4 m for 0.5 m).
   - Does F4's conclusion, that P0's helpers see a smoother field than real ones, follow from these numbers? How sensitive is it to L0?
5. **Geometry (J1).** Independently recompute one zero-coverage case (65 m ring, 3 s history, 500 ms) and one positive-coverage case (20.2 m narrow sector, 500 ms).
6. **Numerical recheck (§4).** From `experiments/p0_inflow_episode_risks.npz`, recompute at least the 500 ms physical-entry cell: the paired difference, a simultaneous interval and the ratio.
7. **Literature (§6).**
   - Is reading Guesalaga et al. (2014)'s −1.33 s⁻¹ as an e-folding time of about 0.75 s defensible?
   - Are the characterisations of Cunningham et al. (2012) and Schöck & Spillar (2000) accurate?
8. **Enclosure and recommended experiment (J1, F2, §7).**
   - Is the enclosure argument sound?
     - A ground helper's surface layer does not reach the main beam.
     - The main telescope's own off-axis WFS can preview layers above ≈ Vτ/θ.
     - The helpers' niche is therefore the band from the enclosure top to ≈ Vτ/θ.
   - Is the upwind, multi-star test with an enclosed telescope's main WFS as receiver really the most discriminating next step?
   - Is a 1–2 m coarse-SH sender justified over a 0.5 m single lenslet?
   - Does the sender respect the limits of the SLODAR method (Wilson 2002)? These are δH = d_sub/Δθ, H_max = D/Δθ, about 200 photons per subaperture per exposure, and an exposure of at most half the subaperture crossing time.
   - Do the Gaia DR3 counts (`star_counts.py`, `star_counts.json`) support enough stars, and enough close (1′–3′) star pairs, within 15′ of a typical field? Is the G-to-V caveat adequate?
   - Are the receiver-only bias (1/(1 + f)) and wind-direction meander handled adequately?
   - Is the conditional-skill endpoint with a registered Δ_min, which replaced the 0.3 and 0.1 gates, well defined and measurable with the main WFS as receiver?
   - Would a different single experiment discriminate better? For example, a simulated wind reversal under a von Kármán multilayer prior with realistic main WFS sampling and a modelled enclosure.
9. **Wording edits (round 2, R1–R14; E5 and E10 retained from round 1).** For each edit, decide whether to accept, revise or revert it. Flag any sentence that claims more than the evidence supports, or that misstates what the project documents previously said. Check that the YAML still parses identically. The five project PDFs were regenerated from the edited Markdown (`reviews/evidence/v5/render_pdfs.py`; superseded copies and hashes in `reviews/evidence/v5/superseded-pdfs/`). Spot-check that they match their sources.
10. **Fold-in fidelity.** Does §9 of the report represent each first-round verdict accurately? Flag any verdict that was misapplied, applied beyond its scope, or left out, in the report, summary, conclusion, recommendations or project documents.
11. **Omissions.** List anything review v5 missed that would change a judgment.

## Deliverable: `reviews/adjudication-v5-r2.md` (English)

1. **Overall verdict.** Does v5's bottom line stand, change or fall? State this in a few sentences at the top.
2. **Verdict table.** One row for each of J1–J4, F1–F10, the §7 experiment, R1–R14 (with E5 and E10) and recommendations A1–D1, with these columns:
   - verdict (uphold / modify / reject);
   - a one-sentence reason;
   - evidence (file:line, derivation, or your script's output);
   - confidence.
3. **Detail for every "modify" or "reject",** including the corrected statement or number.
4. **Items v5 missed.**
5. **Reproduction.** Your scripts, the commands to run them, and the versions used.

End with a short summary for the user in Chinese, in your chat reply, not in a file.
