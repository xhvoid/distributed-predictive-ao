# Independent review v5: one-page conclusion for the project lead

**Date:** 2026-11-13, revised twice the same day: first for the new experiment design and the enclosure and helper-aperture points, then to fold in every correction from the first-round [adjudication](adjudication-v5.md) · **Full report:** [independent-v5-review.md](independent-v5-review.md) · **Evidence:** [evidence/v5/](evidence/v5/)

## Three direct answers

1. **Most reliable claim: the P0 numbers are reliable and correctly computed.**
   - I re-scored all 1,024 paired episodes with an independent forward model that imports no project code. The 500 ms entry-region contrast matches exactly at −197.72 nm². The adjudication's own replay matches every lead to ≤ 3.1 × 10⁻⁷ relative per episode.
   - In the toy model (one frozen layer, prior and wind known), the narrow upwind sector does improve on main-only: 11.6% over the whole pupil and 18.2% in the entry region at 500 ms.
   - The gain is directional: a true wind reversal at the same pads, or mirroring the stations downwind, leaves almost nothing on the entry region (0.009% / 0.008%).
   - The 65 m exterior ring has zero direct coverage with ≤ 3 s of history; this geometric result holds exactly.

2. **Most easily misread claim: the same-geometry signal switch ("−19.42% share", "all 15 cells negative").**
   - It reads like a measure of how much directly observed upwind air contributes. It cannot answer that question.
   - The blind arm is an oracle instrument that cannot be built: it sees the data with the injected slopes removed. It is not information-nested with the visible arm.
   - At 10 ms no injected energy has reached the scored pupil, so theory makes the population contrast nonpositive at any amplitude.
   - At 100 and 500 ms the sign is a computed outcome that depends on amplitude. At 100 ms it turns positive between 100 and 200 nm/m.
   - At 500 ms the injected component holds 0.14% of the entry-region error. Its recovery equals 0.75% of the main → visible gain.
   - Separately, "500 ms" is a forecast lead in a frozen-flow toy. It is not a demonstrated useful horizon and not an RTC latency.

3. **Ready for the next phase?**
   - **Yes, for the next simulation phase.** That phase should use a physical multilayer prior, a main WFS at realistic resolution, and temporal decorrelation by spatial band.
   - **No, for any claim of** horizon extension, closed-loop science gain or an installable array.

## The new results that matter most for decisions

- **The horizon barely moves.**
  - At the registered leads both arms stay far above the skill threshold (lowest simultaneous lower bound 0.617), so both horizons are right-censored at 500 ms.
  - With the project's decorrelation model M14 and an oracle estimator, the narrow sector extends the horizon by only 1–140 ms (root-solved, single coherence times 0.25–4 s).
  - The horizon itself is set by the coherence time t_c, at about 1.0–1.4 × t_c.
- **An installable array needs long coherence at the scales that carry the information.** A 65 m upwind sector sits outside the 117 m auxiliary building. Its 500 ms entry-region gain is:
  - 20.5% under frozen flow;
  - 1.5% at a single t_c = 4 s, and 0.14% at t_c = 2 s;
  - but 4.95% if only the fine (2 m) structure decorrelates in 1 s while the coarse (5 m) structure lasts 10 s, and 13.9% if the coarse structure is frozen.
  - No measurement gives these band lifetimes for the relevant air. Guesalaga et al. (2014) show ground-layer decay of order 1 s, measured only within one pupil crossing.
- **The in-pupil control mostly measures the coarse main WFS.** Its 500 ms whole-pupil gain falls from 3.87% (8×8, 4.875 m subapertures) to 0.12% (32×32, 1.22 m). The sign of the README's "moving outward is worse at 10 ms" reverses with a finer main WFS. None of the tested pitches is sub-metre.
- **Most of the entry-region improvement lies outside the directly sampled air.** Only 1.6% of the 500 ms entry crescent lies inside the swept helper footprints, and 98.5% of the improvement falls outside them. That is a statement about where the improvement lands, not about mechanism. Its size varies between 11% and 18% with the prior.
- **Closed-loop relevance is untested.** The area that enters during a 2 ms servo lag is 6.5 × 10⁻⁴ of the pupil, though area alone does not bound the WFE gain. The donor has DM and feedback interfaces. The timed predictive increment into the main loop is not built, and the fusion law risks double correction.
- **The helpers have a narrow niche in height.**
  - A ground helper's surface-layer air does not reach the main beam. The main beam sees in-dome air and air above the enclosure top (80 m in the config).
  - High layers above ≈ Vτ/θ can be previewed by the main telescope's own off-axis WFS. That ceiling is about 3.4 km for θ = 5′, 10 m/s and 0.5 s.
  - Only the band in between is the helpers' own.
- **A 0.5 m single-lenslet helper is a weak probe of large scales.**
  - Under von Kármán turbulence (L0 = 25 m), 31% of its tilt variance comes from periods above 5 m, against 81% under the P0 prior.
  - Two such tilts 3.4 m apart across the wind correlate at 0.03. A 3° wind-direction error at 65 m produces exactly that miss.
  - A 2 m aperture draws 70% of its tilt variance from periods above 5 m.

## Before the field test: one simulation

The adjudication proposes a fixed-pad true wind reversal on multilayer von Kármán screens. It would compare common-star and inward-steered sightlines, with a realistic main WFS and estimated as well as true wind. I agree. It needs no field data, and it fixes the height bands, lag windows and minimum worthwhile skill for the experiment below.

## The single recommended next experiment

**An upwind, multi-star coherence test whose receiver is the main WFS of an existing enclosed telescope.**
- **Set-up:**
  - The receiver is the main WFS of an enclosed 4–10 m telescope, using pseudo-open-loop slopes.
  - The senders are upwind only: one on the wind line at about 65 m, and one crosswind control at the same distance. There is no downwind station, because it would sit in the dome wake.
  - Each sender is a 1–2 m telescope with a coarse Shack–Hartmann (50 cm subapertures), observing several bright stars including the receiver's guide star. The stars separate layers, and star differencing cancels the sender's own surface layer and mount jitter.
- **The one variable changed:** sender on the wind line vs crosswind, at the same distance and at the same moment.
- **Primary endpoint:** per height band, the conditional skill. This is how much the sender's data reduce the error of forecasting the receiver's future slopes, beyond the receiver's own history. Take the wind-line minus crosswind difference, with a simultaneous 95% interval.
- **Decision rule,** in the band from the enclosure top to ≈ Vτ/θ, against a minimum worthwhile skill Δ_min registered in advance:
  - Interval above Δ_min: the helpers can see something the main telescope cannot; P2 is worth continuing.
  - Interval below Δ_min: the concept has no niche at installable distances, and further frozen-flow simulation cannot rescue it.
  - Interval spanning Δ_min: inconclusive.
  - This replaces the earlier fixed 0.3 / 0.1 correlation gates, which the adjudication rejected.
