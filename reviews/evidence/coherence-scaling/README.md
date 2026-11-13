# Scale-dependent comoving lifetimes

## Latest: wind directions from soundings (`igra_winds.py`, `vk_wind_draws.py`)

ESO publishes no wind directions for its ten-layer profile. The Paranal Stereo-SCIDAR wind profiles (Osborn et al. 2018) and the ten-layer reference profiles of Farley et al. (2022) are available only on request. As a public measured substitute, `igra_winds.py` uses the NOAA IGRA v2 soundings from Antofagasta (CIM00085442, about 130 km north of Paranal; `data-igra/`, 19.7 MB zip, SHA-256 `16995fe2…49b5`). Winds are interpolated to Paranal's altitude plus each ESO layer height. 6,811 soundings from 2000–2026 span all nine upper layers; launches are at about 12 UTC (local morning).

```bash
/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python -I igra_winds.py data-igra/CIM00085442-data.txt igra_winds.json
/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python -B vk_wind_draws.py vk_wind_draws.json --workers 6
```

**Layer directions are not independent.**

| ESO layer | 0.6 km | 1.2 km | 2.5 km | 5 km | 9 km | 11.5 km | 12.8 km | 14.5 km | 18.5 km |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mean direction (from, °) | 331 | 298 | 270 | 273 | 279 | 279 | 278 | 271 | 102 |
| circular std (°) | 83 | 82 | 60 | 45 | 31 | 29 | 37 | 58 | 88 |
| within 30° of the next layer | 65% | 53% | 64% | 73% | 89% | 83% | 63% | 23% | — |
| same, layers shuffled | 22% | 24% | 36% | 48% | 59% | 58% | 43% | 16% | — |

Independent uniform directions would give 17%. Circular correlations between the 5–12.8 km layers are 0.42–0.73, with median direction differences of 11–19°. The 0.6 km layer differs from the jet-stream layers by a median of about 65°. The 18.5 km layer (1.1% of the turbulence) is decoupled.

**Effect on the ten-layer result** (16 draws per ensemble; median [min, max] of the 500 ms entry-region gain, %; published ESO speeds and fractions; runtime 22 min):

| Ensemble | τ_L0 | 65 m common | 65 m steered | 20.2 m common |
|---|---|---|---|---|
| soundings, ground wind from north | frozen | 3.01 [2.54, 3.31] | 3.08 [2.76, 3.54] | 2.42 [1.97, 3.69] |
| | 32 s | 1.43 [1.18, 1.63] | 1.48 [1.34, 1.86] | 2.12 [1.65, 3.35] |
| | 8 s | 0.33 [0.26, 0.40] | 0.39 [0.34, 0.57] | 1.54 [1.11, 2.65] |
| soundings, ground follows the 0.6 km layer | frozen | 2.54 [2.41, 3.59] | 2.69 [2.60, 2.83] | 3.99 [3.30, 6.15] |
| | 32 s | 1.16 [1.11, 1.65] | 1.27 [1.18, 1.37] | 3.62 [2.92, 5.45] |
| independent uniform | frozen | 3.02 [2.56, 4.49] | 3.06 [2.60, 3.35] | 2.49 [1.49, 5.04] |
| | 32 s | 1.49 [1.17, 2.25] | 1.51 [1.19, 1.74] | 2.16 [1.29, 4.35] |

- The 65 m sector never reaches 5% in any of the 48 draws. Its gain is about 3% under frozen flow whatever the direction model, because it comes from the ground layer.
- The direction model matters for the narrow 20.2 m sector: 2.4% when the low layers cross the ground wind, 4.0% when the 0.6 km layer shares the ground direction, 6.7% when every layer is aligned. It reaches 5% in 3 of 16 frozen draws in the second ensemble.
- Independent uniform directions give nearly the same medians as the soundings with a northerly ground wind, but a wider spread.

Limitations: the station is at sea level on the coast, so the ground layer is not observed and the lowest layers are less representative of Paranal; launches are in the morning, not at night; Osborn et al. (2018) report 27° rms direction scatter between Stereo-SCIDAR and ECMWF at Paranal from shear inside turbulent layers, which is not added here; 16 draws per ensemble.

## Latest: mismatch, general lifetimes and the ESO ten-layer profile (`vk_layers.py`, `vk_layers.json`)

`vk_layers.py` generalises the engine below: several independent layers, an estimator built from an assumed model and scored under a different true one, and lifetimes of the form ρ = exp(−(Δt/τ(f))^β) · exp(−2π²f²σ_w²Δt²) with τ(f) = τ_L0 · min(1, (f·L0v)^−p). With the same quadrature it reproduces `vk_fourier_lmmse.json` to 10⁻¹¹; the production quadrature (6 chord nodes, 10 target panels) differs by at most 0.06 pp. Two co-moving half-strength layers equal one layer to 10⁻¹².

```bash
/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python -B vk_layers.py vk_layers.json --workers 6
```

Runtime 5 min on 6 processes. All gains are 500 ms entry-region gains over main-only unless stated.

### A. ESO ten-layer atmosphere

Profile: the donor's packaged `eso_elt_drm_ten_layer` (r0 = 0.13 m, L0 = 25 m, ground layer 33.5% at 12.1 m/s). ESO publishes no wind directions. "Aligned" puts every layer northbound; "veering" turns the direction 10° per layer. "Steered" points the helpers 4 mrad radially inward.

| Scenario (all layers frozen) | 65 m common | 65 m steered | 20.2 m common |
|---|---:|---:|---:|
| aligned | 3.61 | 2.65 | 6.74 |
| veering | 2.62 | 2.93 | 4.23 |

| All layers share τ_L0 (aligned) | 4 s | 8 s | 16 s | 32 s | 64 s | frozen |
|---|---:|---:|---:|---:|---:|---:|
| 65 m common | 0.09 | 0.35 | 0.89 | 1.63 | 2.35 | 3.61 |
| 65 m steered | 0.10 | 0.30 | 0.68 | 1.21 | 1.73 | 2.65 |
| 20.2 m common | 3.14 | 4.33 | 5.24 | 5.85 | 6.24 | 6.74 |

- The 65 m sector stays below 5% in every scenario, including fully frozen flow. The single-layer pilot (65% in one ground layer) gave 12.5%.
- Steering 4 mrad inward does not rescue it: −1.0 pp with aligned winds, +0.3 pp with veering winds.
- The narrow 20.2 m sector reaches 5% at τ_L0 ≈ 14 s with aligned winds and never with veering winds.
- With a frozen ground layer and evolving upper layers the 65 m gain is 2.2–3.3%; with an evolving ground layer and frozen upper layers it is 0.3–2.6%. The exterior gain still comes from the ground layer.

### B. Estimator mismatch (single pilot ground layer)

65 m sector; rows are the assumed τ_L0, columns the true τ_L0:

| assumed \ true | 4 s | 8 s | 16 s | 32 s | 64 s | frozen |
|---|---:|---:|---:|---:|---:|---:|
| 4 s | 0.25 | 0.83 | 1.45 | 1.89 | 2.16 | 2.46 |
| 8 s | 0.04 | 1.13 | 2.56 | 3.74 | 4.51 | 5.44 |
| 16 s | −0.57 | 0.77 | 3.02 | 5.16 | 6.68 | 8.60 |
| 32 s | −1.30 | −0.10 | 2.65 | 5.60 | 7.82 | 10.79 |
| 64 s | −1.76 | −0.92 | 1.95 | 5.37 | 8.08 | 11.85 |

- Overestimating the lifetime by 4× or more makes the exterior helpers harmful. Underestimating it keeps a positive but reduced gain.
- A frozen-flow estimator in evolving air is far worse for the main-only predictor itself: +75% entry MSE at a true τ_L0 of 4 s, +14% at 32 s.
- Wind error is the sharpest sensitivity. With an assumed 10 m/s northbound wind, a true speed of 9 or 11 m/s gives −2.5% / −1.6% at τ_L0 = 32 s (oracle: +2.1% / +10.7%), and a 5° / 10° direction error gives −0.3% / −5.8% (oracle: +5.4% / +5.0%). The 20.2 m sector stays at +9.8% to +11.9% in the same cases.
- Outer scale: assuming 25 m when the truth is 10 m gives 0.0% (oracle 2.7%); when the truth is 50 m, 3.9% (oracle 5.2%).
- r0 error of ±20–25% changes nothing (signal-to-noise is high).

### C. Unknown wind-velocity error (estimator knows its rms σ_w per axis)

| σ_w | 0 | 0.1 | 0.25 | 0.5 | 1.0 m/s |
|---|---:|---:|---:|---:|---:|
| 65 m, frozen | 12.42 | 11.59 | 8.89 | 4.75 | 1.20 |
| 65 m, τ_L0 = 32 s | 5.60 | 5.39 | 4.52 | 2.77 | 0.83 |
| 20.2 m, frozen | 14.47 | 14.45 | 14.30 | 13.78 | 12.22 |

The exterior sector needs the transport velocity to about 0.1–0.25 m/s (1–2.5%).

### D. Requirement surface: τ_L0 for a 5% exterior gain (single pilot ground layer, optical L0 = 25 m)

| p | β | L0v | τ_L0 | τ at 25 m | τ at 10 m | 20.2 m sector: τ_L0 |
|---|---|---|---:|---:|---:|---:|
| 2/3 | 1 | 25 m | 16.8 s | 16.8 s | 9.1 s | 2.3 s |
| 2/3 | 1 | 50 m | 25.7 s | 16.2 s | 8.8 s | 3.3 s |
| 2/3 | 2 | 25 m | 10.2 s | 10.2 s | 5.6 s | 1.5 s |
| 2/3 | 2 | 50 m | 15.8 s | 10.0 s | 5.4 s | 2.2 s |
| 1 | 1 | 25 m | 20.1 s | 20.1 s | 8.0 s | 2.7 s |
| 1 | 1 | 50 m | 38.3 s | 19.1 s | 7.7 s | 4.8 s |
| 1 | 2 | 25 m | 12.1 s | 12.1 s | 4.8 s | 1.8 s |
| 1 | 2 | 50 m | 23.4 s | 11.7 s | 4.7 s | 3.3 s |
| von Kármán local closure | 1 | 25 m | 27.4 s | 27.4 s | 6.9 s | 3.5 s |

Roots come from a √2-spaced τ grid with monotone interpolation. The requirement is nearly invariant when stated at fixed wavelengths: the 25 m structures must live 10–27 s and the 10 m structures 5–9 s. The time-shape exponent β matters most (Gaussian decay needs about 40% less). The velocity outer scale only relabels τ_L0.

### Limitations

- Wind directions for the ESO profile are synthetic; all layers share one τ_L0 closure.
- The main WFS is the pilot's 8×8 (4.875 m lenslets); the 500 ms main-only residual is about 1.1–1.5 µm rms OPD and is dominated by structure neither sensor resolves. A finer main WFS changes every gain.
- History stops at 4.2 s. At 10 m/s the 65 m helpers barely reach the pupil edge within history plus lead (47 m against 45.25 m), which is why a true 11 m/s wind raises the oracle gain to 26.7% under frozen flow.
- Mismatch cases vary one parameter at a time. No dome or building effects.

---

## Single-layer estimate: von Kármán prior with a lifetime per Fourier mode (`vk_fourier_lmmse.py`)

This supersedes the two-band results further down. The spline prior is replaced by an isotropic von Kármán OPD spectrum for the L01 ground layer (65% of r0 = 0.13 m at 500 nm, so r0 = 0.168 m). Every spatial frequency is an independent OU process in the frame moving with the wind. Its lifetime τ(f) comes from a von Kármán velocity spectrum through one of three closures (local turnover, cumulative strain, sweeping). The model is normalised by τ_L0, the lifetime at wavelength L0, and capped there: nothing outlives the energy-containing eddies. Lenslet slopes are exact mean gradients over each lenslet region. Geometry, ages, photon noise, the 500 ms target, regions, piston removal and the gain metric are the pilot's.

Run (≈ 9.5 min, 3.5 GB, no random draws):

```bash
/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python -B vk_fourier_lmmse.py vk_fourier_lmmse.json
```

Checks recorded in the JSON:
- The Hankel table matches the closed-form von Kármán covariance to 1.7 × 10⁻⁴ of B(0).
- The structure function matches 6.88 (r/r0)^(5/3) to within 0.25% at 0.1–2 m.
- Helper G-tilt for pure Kolmogorov gives a coefficient of 0.1699 against Tyler's 0.170.
- Tilt is reproduced exactly (10⁻¹³).
- Truncating at 8 cycles/m removes 0.13% of the helper slope variance.
- Refining the quadrature (nodes 8 → 14, boundary points 16 → 32, target panels 16 → 20) changes the 65 m entry gain from 1.130% to 1.129%.

**Frozen-flow ceiling, 500 ms gain (entry / whole, %)**

| L0 | narrow 20.2 m | exterior 65 m | main-only entry skill |
|---|---|---|---|
| 10 m | 8.6 / 5.5 | 4.5 / 1.4 | 0.26 |
| 25 m | 14.4 / 9.2 | 12.5 / 5.5 | 0.63 |
| 50 m | 17.5 / 11.5 | 18.4 / 9.3 | 0.82 |
| spline pilot | 18.3 / 13.9 | 20.5 / 11.2 | — |

**65 m entry gain vs τ_L0, L0 = 25 m, capped (%)**

| τ_L0 | 4 s | 8 s | 16 s | 32 s | 64 s | 128 s | frozen |
|---|---:|---:|---:|---:|---:|---:|---:|
| local | 0.25 | 1.13 | 3.01 | 5.59 | 8.08 | 9.92 | 12.46 |
| strain | 0.23 | 1.00 | 2.63 | 4.97 | 7.42 | 9.41 | 12.46 |
| sweeping | 0.22 | 0.94 | 2.47 | 4.67 | 7.04 | 9.06 | 12.46 |

**τ_L0 needed for a 5% gain in the 65 m entry region (root-solved), with the implied lifetimes at smaller scales**

| L0, closure | τ_L0 | τ(10 m) | τ(5 m) | τ(2 m) |
|---|---:|---:|---:|---:|
| 25 m, local | 27.4 s | 6.9 s | 3.7 s | 1.9 s |
| 25 m, strain | 32.2 s | 6.1 s | 2.8 s | 1.3 s |
| 25 m, sweeping | 35.2 s | 5.7 s | 2.1 s | 0.7 s |
| 50 m, local / strain / sweeping | 31.0 / 39.4 / 45.8 s | 4.2 / 3.4 / 2.8 s | | |
| 10 m, any | unreachable: frozen ceiling is 4.5% | | | |

Reading:
- At L0 = 25 m, the 65 m sector reaches 5% only if the energy-containing eddies keep their pattern for about 30 s. That is a comoving length V·τ_L0 ≈ 270–350 m, 4–5 times the baseline. Structures of 10 m wavelength must then live about 6–7 s.
- The two-band estimate (t_c of the "5 m band" ≈ 8–10 s) was too optimistic. It gave the 10–25 m structures one shared lifetime; in a continuous spectrum, 10 m structures live only ⅙–¼ as long as the L0-scale ones.
- L0 matters as much as the lifetimes. Small L0 moves variance to scales that evolve quickly and caps the exterior gain at 4.5% (L0 = 10 m), even under frozen flow.
- The closure changes the required τ_L0 by about ±15%. Removing the cap adds at most 0.5 pp anywhere in the sweep.
- The narrow 20.2 m sector needs τ_L0 ≈ 4 s for 5% at L0 = 25 m.

Limitations: a single ground layer (no 10 km layer); a matched estimator that knows the spectrum, wind and lifetimes; closure-based τ(f) with equal velocity and optical outer scales; the pilot's noise and geometry; no dome wake. No site lifetime is calibrated.

---

## Two-band model (superseded)

`lifetime_scaling.py` reuses the v5 adjudication model (`../adjudication-v5/coherence_check.py`) unchanged and ties the two spline-band lifetimes together as t_c(5 m) = t_c(2 m) · 2.5^p. Before the sweep it recomputes five stored adjudication rows; all five match to 0 pp.

Run (15 s, no random draws):

```bash
/Users/xuhan/Documents/ao-scao-off-axis-candidate/.venv/bin/python -B lifetime_scaling.py lifetime_scaling.json
```

## 500 ms entry-region gain over main-only, 65 m exterior sector (%)

| t_c(2 m) | equal (p = 0) | Kolmogorov (p = 2/3, ×1.84) | sweeping (p = 1, ×2.5) | ×10 (review's optimistic row) |
|---|---:|---:|---:|---:|
| 1 s | 0.001 | 0.074 | 0.28 | 4.95 |
| 2 s | 0.14 | 1.01 | 1.97 | 8.65 |
| 4 s | 1.52 | 4.15 | 5.81 | 12.18 |
| 8 s | 5.35 | 8.92 | 10.55 | 15.20 |
| frozen | 20.50 | 20.50 | 20.50 | 20.50 |

## Lifetime needed for a given entry-region gain (root-solved)

| Layout, goal | equal | Kolmogorov | sweeping | ×10 |
|---|---|---|---|---|
| 65 m, 5% | t_c(5 m) = 7.6 s | 8.4 s | 8.8 s | 10.1 s |
| 65 m, half of frozen (10.25%) | 15.9 s | 17.8 s | 19.1 s | 27.2 s |
| 20.2 m, 5% | 1.5 s | 1.8 s | 1.9 s | 3.1 s |
| 20.2 m, half of frozen (9.13%) | 3.3 s | 3.8 s | 4.2 s | 7.8 s |

The corresponding t_c(2 m) is t_c(5 m) divided by the ratio in the column header.

## Reading

- The 5 m band carries the exterior signal. Across all four scalings, a 5% exterior gain needs t_c(5 m) ≈ 8–10 s, i.e. a 5 m-band comoving length V·t_c ≈ 76–101 m at 10 m/s, 1.2–1.6× the 65 m baseline. Half of the frozen-flow gain needs 16–27 s.
- A coherence measurement for an exterior ring should therefore resolve the lifetime of the coarse band directly at baselines of tens of metres. The fine-scale lifetime matters much less there.
- The Kolmogorov and sweeping columns assume both bands lie deep in the inertial range (ℓ ≪ L0) with scale ∝ pitch. That premise fails for this prior; see the next section.

## Von Kármán check (`vk_lifetime_ratio.py`, `vk_lifetime_ratio.json`)

The pilot bands are white coefficients on cubic B-spline lattices. Their variance-weighted median wavelengths are 9.0 m (2 m pitch) and 22.9 m (5 m pitch). The coarse band therefore sits at the L01 outer scale (L0 = 25 m), where τ ∝ ℓ^(2/3) does not hold. With a von Kármán velocity spectrum and three closures (local turnover, cumulative strain, sweeping), the band lifetime ratio t_c(5 m)/t_c(2 m) becomes:

| L0 | local | strain | sweeping |
|---|---:|---:|---:|
| 10 m | 6.3 | 7.7 | 8.6 |
| 25 m | 3.0 | 3.8 | 4.6 |
| 50 m | 2.2 | 2.7 | 3.4 |
| ∞ (Kolmogorov) | 1.84 | 1.84 | n/a |

65 m sector, 500 ms entry-region gain:

| t_c(2 m) | Kolmogorov | L0 = 50 m | L0 = 25 m | L0 = 10 m |
|---|---:|---:|---:|---:|
| 1 s | 0.07% | 0.18–0.78% | 0.53–1.5% | 2.8–4.2% |
| 2 s | 1.0% | 1.6–3.3% | 2.7–4.8% | 6.4–7.9% |
| 4 s | 4.2% | 5.2–7.6% | 6.9–9.0% | 10.5–11.7% |

t_c(5 m) needed for a 5% gain stays at 8.7–10.0 s in every von Kármán case.

- At a given fine-band lifetime, the Kolmogorov column understates the exterior gain by a factor of roughly 3–15 at L0 = 25 m. Extrapolating from a measured small-scale lifetime to the coarse band depends strongly on L0.
- The requirement on the coarse band itself (≈ 9–10 s) is unchanged.
- Only the lifetime ratio follows von Kármán here. A consistent von Kármán spatial prior would also remove variance near and beyond L0, which works against the exterior ring. This run includes only the favourable side.
- Lifetimes at scales beyond L0 are closure extrapolations; velocity and optical outer scales are taken equal.

## Limitations

- Two spline bands only; no continuous scale-dependent lifetime.
- Inertial-range scalings are heuristics; ground-layer and dome-wake air need not be inertial.
- Matched estimator (the predictor knows the true lifetimes); single frozen ground layer with a fixed wind vector; pilot priors and photon budget.
- No absolute lifetime is calibrated at any site; t_c(2 m) is swept.
