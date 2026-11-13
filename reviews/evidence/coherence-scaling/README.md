# Scale-dependent comoving lifetimes

## Latest: main WFS sampling 8×8 → 16×16 → 32×32 (`vk_main_sampling.py`)

Question: how does the 500 ms helper gain change when the main WFS is refined from the pilot's 8×8 (4.875 m lenslets) towards the ELT's sampling? Same model as `vk_layers.py` (ESO ten-layer profile, published fractions, heights and speeds, all layers sharing τ_L0 with the local closure, matched estimator). Only the main WFS changes: an overridden copy of the pilot profile sets `main_lenslets_across` = N and `main_pupil_samples` = 8N + 1 (65, 129, 257). `experiments/fixed_sector_pilot.json` and the existing scripts are untouched. `min_lenslet_fill_fraction` and the pilot noise rule (`instrument(profile, True)`, fixed photon flux density) are kept, so the main slope noise grows with N: 4.4–5.6, 8.7–12.7 and 17.5–27.1 nm/m at N = 8, 16, 32. The main WFS keeps the full ten-age history at every sampling; nothing was thinned.

```bash
python -B vk_main_sampling.py vk_main_sampling_8x8.json --lenslets 8 --nodes 6 --draws 16 --selfcheck --workers 1
python -B vk_main_sampling.py vk_main_sampling_32x32.json --lenslets 32 --nodes 6 --draws 4 --workers 2
python -B vk_main_sampling.py vk_main_sampling_check_32x32_nodes3.json --lenslets 32 --nodes 3 --draws 0 --workers 1
```

Environment: Python 3.13.18, numpy 2.5.4, scipy 1.18.1, donor at `556c3273`, Linux, 2 cores, 16 GB.

**Status: the study was stopped before it was complete.** Finished: 8×8 (aligned + 16 sounding draws), 32×32 (aligned + 4 sounding draws), and the aligned case at 16×16. Not run: the 16×16 sounding draws, the target-panel convergence checks, and the finer chord-node checks (12 nodes at 8×8 and 16×16). See "What did not run" below.

**Result: the gains hardly depend on the main WFS sampling. The exterior 65 m sector's entry-region gain falls slightly as the main WFS gets finer (by 0.0–0.2 pp) and stays below 5% in every case.**

Aligned winds. Gains are entry / whole pupil in %, with the augmented residual in nm rms (entry / whole) in brackets:

| τ_L0 | main WFS | main skill (entry / whole) | main-only residual, nm (entry / whole) | 65 m common | 65 m steered | 20.2 m common |
|---|---|---|---|---|---|---|
| frozen | 8×8 | 0.445 / 0.649 | 1357 / 1054 | 3.61 / 1.72 (1332 / 1045) | 2.65 / 1.46 (1339 / 1046) | 6.74 / 3.41 (1311 / 1036) |
| frozen | 16×16 | 0.496 / 0.738 | 1293 / 911 | 3.42 / 1.83 (1271 / 903) | 2.53 / 1.50 (1277 / 905) | 6.63 / 3.35 (1250 / 896) |
| frozen | 32×32 | 0.516 / 0.775 | 1268 / 845 | 3.48 / 2.03 (1246 / 836) | 2.64 / 1.67 (1251 / 838) | 6.31 / 3.44 (1227 / 830) |
| 32 s | 8×8 | 0.418 / 0.593 | 1390 / 1136 | 1.63 / 0.69 (1379 / 1132) | 1.21 / 0.64 (1382 / 1132) | 5.85 / 2.40 (1349 / 1122) |
| 32 s | 16×16 | 0.456 / 0.648 | 1344 / 1056 | 1.48 / 0.67 (1334 / 1052) | 1.10 / 0.62 (1337 / 1052) | 5.48 / 2.14 (1307 / 1044) |
| 32 s | 32×32 | 0.467 / 0.664 | 1330 / 1031 | 1.46 / 0.67 (1321 / 1028) | 1.09 / 0.62 (1323 / 1028) | 5.16 / 2.03 (1296 / 1021) |
| 8 s | 8×8 | 0.358 / 0.490 | 1459 / 1271 | 0.35 / 0.13 (1457 / 1270) | 0.30 / 0.19 (1457 / 1270) | 4.33 / 1.39 (1428 / 1262) |
| 8 s | 16×16 | 0.385 / 0.519 | 1429 / 1234 | 0.32 / 0.13 (1426 / 1233) | 0.27 / 0.19 (1427 / 1233) | 3.93 / 1.21 (1400 / 1227) |
| 8 s | 32×32 | 0.392 / 0.525 | 1420 / 1227 | 0.31 / 0.12 (1418 / 1226) | 0.27 / 0.19 (1418 / 1226) | 3.66 / 1.12 (1394 / 1220) |

Sounding directions, ground wind from the north (`sounding_ground_north`), the same first 4 draws at both samplings. Gains are the median [min, max] entry gain / median whole-pupil gain in %; skill and residuals are medians:

| τ_L0 | main WFS | main skill, entry | main-only residual, nm (entry / whole) | 65 m common | 65 m steered | 20.2 m common |
|---|---|---|---|---|---|---|
| frozen | 8×8 | 0.409 | 1400 / 1201 | 3.13 [2.54, 3.31] / 1.08 | 3.15 [2.76, 3.41] / 1.13 | 2.42 [1.97, 3.64] / 1.18 |
| frozen | 32×32 | 0.489 | 1303 / 1015 | 3.01 [2.43, 3.31] / 1.12 | 3.12 [2.68, 3.36] / 1.20 | 2.27 [1.86, 3.46] / 0.98 |
| 32 s | 8×8 | 0.373 | 1443 / 1269 | 1.50 [1.18, 1.60] / 0.49 | 1.51 [1.34, 1.70] / 0.51 | 2.12 [1.65, 3.25] / 0.85 |
| 32 s | 32×32 | 0.426 | 1380 / 1176 | 1.38 [1.07, 1.48] / 0.45 | 1.40 [1.23, 1.58] / 0.49 | 1.91 [1.47, 2.98] / 0.67 |
| 8 s | 8×8 | 0.313 | 1510 / 1386 | 0.34 [0.26, 0.37] / 0.11 | 0.38 [0.34, 0.46] / 0.13 | 1.56 [1.11, 2.49] / 0.48 |
| 8 s | 32×32 | 0.339 | 1482 / 1350 | 0.32 [0.24, 0.34] / 0.10 | 0.35 [0.32, 0.44] / 0.12 | 1.39 [0.95, 2.21] / 0.40 |

The per-draw residuals and augmented residuals are in the JSON files (`sounding_ground_north` → `per_draw`). The 16 draws at 8×8 give the medians already listed in the section below.

Reading:
- 65 m common, entry region: 8×8 → 32×32 changes the gain by −0.13 pp (aligned, frozen), −0.17 pp (aligned, 32 s) and between −0.15 and 0.00 pp per sounding draw. The steered set moves between −0.13 and +0.06 pp. The largest 65 m entry gain in any 32×32 case is 3.48%.
- 16×16 is not monotone for the frozen aligned case (3.61 → 3.42 → 3.48%); the differences are at the level of the quadrature error below. With evolving turbulence the gain falls monotonically.
- The whole-pupil 65 m gain under frozen aligned flow rises from 1.72% to 2.03%; with sounding directions it is flat (1.08 → 1.12%).
- The narrow 20.2 m sector loses 0.4–0.7 pp with aligned winds (6.74 → 6.31% frozen, 4.33 → 3.66% at 8 s) and 0.0–0.3 pp per sounding draw. It still exceeds 5% only with aligned winds at τ_L0 ≥ 32 s.
- The main-only entry residual falls by only 7% (1357 → 1268 nm, frozen aligned) for a 16-fold increase in lenslets; the whole-pupil residual falls by 20% (1054 → 845 nm). The earlier statement that the residual "is dominated by structure neither sensor resolves" is therefore not supported for the entry region: resolving it with the main WFS removes little, and the helper gains do not move in either direction by more than 0.7 pp.

### 8×8 reproduction

`vk_main_sampling_8x8.json` → `reproduction_of_stored_8x8` and `selfcheck_vs_vk_layers`:
- `vk_layers.json`, `eso_ten_layer` → `scenarios` → `aligned` → `all_layers_same_tau`, all three τ_L0, sets and regions: maximum absolute difference in gain (pp) and main skill 2.1 × 10⁻¹³. Frozen entry gains: 3.6133% (`65m_common`), 2.6507% (`65m_steered`), 6.7376% (`20.2m_common`).
- `vk_wind_draws.json`, `sounding_ground_north`, all 16 draws: maximum gain difference 2.0 × 10⁻¹³ pp.
- Covariance blocks against `vk_layers.layer_blocks` (two layers, two lifetime models; both the lattice and the direct main–main assembly): 2.6 × 10⁻¹² of the largest covariance. Scores against `vk_layers.evaluate`: 1.8 × 10⁻¹⁴ pp.
- `vk_layers.py /tmp/check.json --only validation` reproduced the stored `validation` section of `vk_layers.json` to 5.8 × 10⁻¹² in this environment.

### How 32×32 was made to fit

None of the approximating levers was needed (no thinned history, no reduced target panels, six chord nodes at every sampling). Three exact reorganisations, all recorded in the script docstring:
- A main–main block depends on the two ages only through their difference: 40 distinct differences instead of 55 age pairs, summed over layers before the full matrix is built.
- Lenslets whose square lies inside the pupil (732 of 814 at 32×32) are translated copies of one template, so their covariances are evaluated once per lattice offset. Edge lenslets are evaluated row by row. At 16×16 the lattice and direct assemblies agree to 5.7 × 10⁻¹³ in every reported number.
- The main-only Cholesky factor is reused for the three helper sets through the Schur complement.

Measured cost (one BLAS thread per process; "case" is one wind configuration with all three τ_L0):

| main WFS | main rows | boundary points | time per case | peak memory per worker |
|---|---:|---:|---:|---:|
| 8×8, 6 nodes | 1,040 | 1,536 | 64 s | 1.3 GB |
| 16×16, 6 nodes | 4,160 | 5,760 | 7 min (11 min with direct assembly) | 1.1–1.2 GB |
| 32×32, 3 nodes | 16,280 | 10,452 | 15 min | 4.9 GB |
| 32×32, 6 nodes | 16,280 | 20,904 | 41 min | 4.9 GB |

The 32×32 production run (5 cases, 2 workers) took 125 min.

### Convergence checks (aligned winds, entry region)

| main WFS | chord nodes | main-only residual, nm (entry / whole) | 65 m common | 65 m steered | 20.2 m common |
|---|---:|---|---:|---:|---:|
| 16×16, frozen | 2 | 1309.4 / 952.4 | 3.368 | 2.501 | 6.581 |
| | 3 | 1301.6 / 934.2 | 3.391 | 2.517 | 6.625 |
| | 4 | 1297.2 / 922.2 | 3.406 | 2.521 | 6.609 |
| | 6 | 1293.1 / 911.5 | 3.420 | 2.528 | 6.632 |
| 16×16, 8 s | 2 | 1432.4 / 1237.8 | 0.323 | 0.277 | 4.003 |
| | 6 | 1428.5 / 1234.2 | 0.320 | 0.274 | 3.932 |
| 32×32, frozen | 3 | 1270.0 / 850.4 | 3.467 | 2.631 | 6.315 |
| | 6 | 1268.0 / 844.8 | 3.476 | 2.640 | 6.310 |
| 32×32, 8 s | 3 | 1420.8 / 1227.2 | 0.312 | 0.269 | 3.671 |
| | 6 | 1420.4 / 1227.0 | 0.311 | 0.269 | 3.656 |

- Gains change by at most 0.07 pp between 2 and 6 nodes at 16×16 and by at most 0.015 pp between 3 and 6 nodes at 32×32.
- The residuals converge more slowly, and from above: at 16×16 the whole-pupil residual is still falling by 11 nm (1.2%) from 4 to 6 nodes, at 32×32 by 6 nm (0.7%) from 3 to 6. The 8×8 value uses the pilot's 6 nodes (0.06 pp against 8 nodes in `vk_layers.json`); its residual convergence was not checked beyond that. The decline of the main-only residual with sampling is therefore known to about 1%, which does not affect the reading above.

### What did not run

- 16×16 with sounding directions: the production run was stopped before its first case finished. The only 16×16 results are the aligned case.
- Target-panel convergence (10 → 16 panels) at any sampling. The production value of 10 panels was validated only at 8×8 (`vk_layers.json`). A finer main WFS gives the residual map structure at the lenslet pitch, so this check matters most at 32×32 and is still open.
- Chord-node checks with 12 nodes at 8×8 and 16×16.
- More than 4 sounding draws at 32×32.

The five `vk_main_sampling_early_16x16_*.json` files are the timing and convergence runs made while the script was being developed. They record the hash of earlier revisions of `vk_main_sampling.py` (`5e799b5f…` direct assembly for the `nodes2/3/4/6` files, `bc713c77…` for `nodes6_lattice`), not of the committed script (`d6972a67…`). The revisions differ in assembly speed only; the committed revision reproduces the 8×8 references above, but it was not rerun at 16×16.

### Limitations

- Matched estimator that knows every layer's wind, strength and lifetime; all layers share one τ_L0 closure.
- Lenslet rows are exact mean gradients of a spectrum truncated at 8 cycles/m. Aliasing, spot shape and read noise of a real Shack–Hartmann are absent; noise follows the pilot photon rule only.
- 32×32 has 1.22 m lenslets, still 2.4 times coarser than the ELT's roughly 0.5 m. The trend from 16×16 to 32×32 is small, but 64×64 or finer was not run.
- Wind directions are synthetic (aligned) or four morning soundings from a coastal station; the helpers and the 4.2 s history are the pilot's.

---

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
