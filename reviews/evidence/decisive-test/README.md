# How much do upwind measurements add at short forecast leads?

**13 November 2026.** At 3 and 10 ms, adding the exterior helpers reduced whole-pupil MSE by less than 0.002% in both GeMS-based models (`gems_scaled` and `gems_flat`). This holds for the 65 m sector around the 39 m telescope and the line 16 m from the centre of the 8 m telescope. The perfectly frozen and fourfold-lifetime runs test how strongly that result depends on the assumed decay.

## What was computed

`decisive_test.py` reuses the von Kármán population-LMMSE engine of `../coherence-scaling/` (same prior, boundary-integral slope operators, noise law, piston-removed OPD target and gain metric) and changes three things.

1. **Main WFS sampling.** The 39 m simulations use 8, 16, 32 and 48 lenslets across the pupil (4.9, 2.4, 1.2 and 0.81 m pitch). The 8 m telescope uses 16 across (0.5 m pitch).
2. **Decay model.** [Guesalaga et al. (2014), Fig. 16](https://arxiv.org/pdf/1402.6934#page=17) give a fitted rate of decline in the slope correlation peak of 0.157 v + 0.365 per second, with v in m/s. At 10 m/s the rate is 1.935 s⁻¹. The linear fit reaches half the initial peak energy after about 0.26 s, or 2.6 m of travel. The models below translate this observation into assumptions about how individual spatial frequencies evolve.
3. **Forecast lead.** The study covers 3, 10, 50, 100 and 500 ms. The helper history includes older samples to allow time for transport across the gap.

Scene: one ground layer with the pilot strength (r0 = 0.168 m, L0 = 25 m), 10 m/s northbound wind, eight 0.5 m single-lenslet helpers, 400 detected electrons per 1 ms helper exposure, matched (oracle) estimator.

| Model | Definition | Role |
|---|---|---|
| `frozen` | no decay | ceiling |
| `gems_scaled_x4` | as below, every lifetime × 4 (τ_L0 = 16 s) | generous sensitivity |
| `gems_scaled` | capped von Kármán local-turnover closure; τ_L0 = 4.0 s, set so the comoving correlation of a 0.5 m tilt is 1/2 at 0.26 s | favourable reading of the measurement |
| `gems_flat` | every spatial frequency decays as exp(−1.935 Δt) | pessimistic reading |

`gems_scaled` gives lifetimes of 4.0, 1.0, 0.54 and 0.28 s at wavelengths of 25, 10, 5 and 2 m. It keeps more correlation than the measured linear fit beyond 0.25 s (0.31 against 0.03 at 0.5 s).

## Validation

With the pilot's ages, 8 × 8 sampling and a 500 ms lead, the script reproduces the four stored `vk_layers.json` entry-region gains (12.4208, 14.4720, 1.1324, 8.5112%) to 2 × 10⁻¹³ percentage points. The helper increment is computed by a Schur complement on the main-only factorisation, so small gains are not lost to cancellation.

## Results

Gain = reduction of the MSE of the piston-removed OPD target, relative to main-only, in percent.

### ELT, exterior 65 m sector, whole pupil

| Model | Lead | 8 across | 16 | 32 | 48 |
|---|---|---:|---:|---:|---:|
| frozen | 3 ms | 1.77 | 0.63 | 0.11 | 0.12 |
| frozen | 500 ms | 17.0 | 21.9 | 27.7 | 29.9 |
| gems_scaled_x4 | 3 ms | 0.050 | 0.0031 | 0.0005 | 0.0003 |
| gems_scaled_x4 | 500 ms | 1.48 | 1.47 | 1.50 | 1.49 |
| gems_scaled | 3 ms | 0.0015 | 0.0001 | 0.00003 | 0.00001 |
| gems_scaled | 500 ms | 0.051 | 0.045 | 0.042 | 0.041 |
| gems_flat | any | < 10⁻⁷ | < 10⁻⁷ | < 10⁻⁷ | < 10⁻⁷ |

On the entry region at 500 ms the 65 m sector gives 0.19% (`gems_scaled`) and 4.2% (`gems_scaled_x4`) at 48 across, against 31% frozen. At 48 across and 500 ms the `gems_scaled` whole-pupil error is 959.25 nm rms main-only and 959.05 nm with helpers.

### ELT, virtual 20.2 m sector (inside the dome), whole pupil

| Model | Lead | 8 across | 16 | 32 | 48 |
|---|---|---:|---:|---:|---:|
| frozen | 3 ms | 5.26 | 2.15 | 0.74 | 0.19 |
| gems_scaled_x4 | 3 ms | 2.65 | 0.80 | 0.15 | 0.041 |
| gems_scaled | 3 ms | 1.32 | 0.31 | 0.055 | 0.017 |
| gems_scaled | 500 ms | 1.34 | 1.15 | 1.07 | 1.02 |
| gems_flat | 3 ms | 1.29 | 0.35 | 0.057 | 0.015 |

The short-lead gain falls by a factor of 3–5 for each refinement of the main WFS: it comes from the helpers resolving structure the coarse main WFS misses, as the v5 review found for the spline prior.

### 8 m telescope, 0.5 m main lenslets, whole pupil

Eight helpers on a crosswind line, 1 m apart.

| Helper line | Model | 3 ms | 10 ms | 50 ms | 100 ms | 500 ms |
|---|---|---:|---:|---:|---:|---:|
| 16 m from centre | frozen | 6.86 | 7.05 | 21.2 | 47.2 | 76.9 |
| 16 m from centre | gems_scaled_x4 | 0.019 | 0.024 | 0.57 | 2.98 | 30.0 |
| 16 m from centre | gems_scaled | 0.0005 | 0.0016 | 0.043 | 0.24 | 6.07 |
| 16 m from centre | gems_flat | 0.0014 | 0.0008 | 0.005 | 0.023 | 0.36 |
| 0.7 m outside the edge (virtual) | gems_scaled_x4 | 0.40 | 0.35 | 3.03 | 11.5 | 26.3 |
| 0.7 m outside the edge (virtual) | gems_scaled | 0.037 | 0.044 | 0.78 | 3.10 | 10.9 |
| main-only rmse, gems_scaled (nm) | | 117 | 168 | 325 | 440 | 853 |

At 500 ms, 73% of an 8 m pupil is new air and the main-only forecast is close to open loop.

## Interpretation

- The small short-lead gains quoted above apply to the exterior layouts. The virtual near-edge layouts can add more information, particularly when the main WFS samples the pupil coarsely.
- With perfect frozen flow, the 8 m telescope gains 6.86% at 3 ms from the 16 m line. Old helper measurements still describe the same screen. Even with lifetimes four times the scale-dependent model values, the gain falls to 0.019% at 3 ms. It reaches 2.98% at 100 ms and 30.0% at 500 ms.
- Under `gems_scaled`, refining the main WFS from 8 to 48 lenslets across has little effect on the 65 m sector at 500 ms. The gain changes from 0.051% to 0.041% over the whole pupil and from 0.23% to 0.19% in the entry region.
- For the 8 m telescope, the 6.07% gain at 500 ms under `gems_scaled` brings the whole-pupil error from 853 to 827 nm RMS. The main WFS alone gives 117 nm RMS at 3 ms. These forecasts do not establish closed-loop performance.

## Limits

- The scene favours the helpers: all turbulence in one layer they can sense, known wind and spectrum, no dome, no mount jitter, no layer mixing. `coherence-scaling/` shows that ten layers, wind error and model mismatch each lower the gain further.
- Mapping the published peak-energy decay onto a comoving correlation is this script's assumption. The measurement covers lags up to about 0.5–1 s at Gemini South (8 m pupil), not a 45 m transit.
- The 39 m cases stop at 48 lenslets across (0.81 m). Only the 8 m cases reach a pitch of 0.5 m.
- The target is full-resolution OPD, so unresolved fine structure is in the denominator. Absolute reductions in nm² are in the JSON.
- Frozen-flow rows move by up to 0.6 pp (whole) and 2.2 pp (entry) when quadrature is refined (`conv` case: 16 across, 7 chord nodes, 14 target panels, against `elt16`). Rows with decay move by at most 0.12 pp (whole) and 0.8 pp (entry).
- The 39 m cases use main samples up to 2 s old and helper samples up to 5.1 s old. The finer runs (`elt32s` and `elt48s`) use only three main samples, aged 0, 0.05 and 0.5 s. At 32 across this change moves gains by at most 0.25 percentage points over the whole pupil and 0.07 in the entry region. The 8 m case uses main and helper histories up to 0.5 and 1.6 s respectively.

## Reproduce

Follow the [setup instructions](../../../README.md#reproduce-the-forecast-results) from the repository root. Each run took about 10–12 minutes and used about 5 GB of memory in the original environment. The calculation uses population covariances and makes no random draws.

`decisive_test.json` holds the validation and the cases `elt8`, `elt16`, `elt32`, `vlt` and `conv`; `decisive_test_fine.json` holds `elt32s` and `elt48s` (main ages 0, 0.05 and 0.5 s only).
