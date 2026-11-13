# Can upstream sensors improve a local forecast?

Meteorological and oceanographic evidence for distributed predictive adaptive optics · Revised 13 November 2026

**Yes, under identifiable conditions.** Dutch weather stations provide a direct test of the sensing idea. A predictor kept the target station’s wind history and gained accuracy when neighbouring stations were added. A wind turbine provides a direct test of the control idea. Its existing feedback loop regulated speed more tightly when an upstream lidar delivered a coherent preview, and less tightly when that preview was unreliable. At a wave power plant, more accurate forecasts sometimes delivered little extra electrical power in a control simulation. [Wind stations, Fig. 8](https://arxiv.org/pdf/2207.14679#page=13) · [Wind turbine, Table 2](https://www.nlr.gov/docs/fy15osti/55222.pdf#page=10) · [Pico plant, Ch. 6](https://doi.org/10.24382/4262)

### The closest meteorological test

**Baïle and Muzy (2023) held the prediction task fixed and increased the observing network.** At nine Dutch target stations, they predicted hourly mean wind speed one to six hours ahead. They retained local history and progressively added observations from the nearest 1 to 41 other stations. Linear regression, a fully connected neural network and gradient-boosted trees each had a local-only counterpart. The results section (§4) gives 2001–2018 for fitting and 2019–2021 for evaluation. The earlier data description gives inconsistent split dates; the dates here follow §4. [Leveraging data from nearby stations to improve short-term wind speed forecasts](https://doi.org/10.1016/j.energy.2022.125644) · [Full text, §4.1 and Figs. 8–10](https://arxiv.org/pdf/2207.14679#page=13)

For the neural network, one-hour root-mean-square error (RMSE) fell from about **0.79 to 0.65 m/s**. At two hours it fell from about **1.03 to 0.81 m/s**, roughly **22%**. These are readings from Fig. 8 averaged over target sites. At one hour, most benefit was already available from about ten neighbours. At two hours it took about twenty. A directional analysis at De Bilt found larger gains when the added station lay upwind. The network comparison used complete observations, so including more stations also reduced the number of eligible hours. Performance during live outages remains untested. [Baïle and Muzy, Table 1 and Figs. 8–10](https://arxiv.org/pdf/2207.14679)

### What the comparisons establish

This focused review follows 12 papers and one doctoral thesis through their methods, comparators and results. A local-only versus local-plus-remote comparison within one predictor family estimates the value of additional inputs. A forecast checked at an independent station or drifter tests whether spatial information reaches the target. A controller switched between feedback and feedback plus preview tests actuator performance. Each answers a different part of the AO question. Percent changes below retain the original metric and comparator. Approximate readings from figures are labelled.

---

## Weather forecasts under changing conditions

### Cloud shadows in Utrecht

**Elsinga and van Sark (2017)** converted rooftop photovoltaic power into one-minute irradiance estimates. Of 202 installations, 133 passed filtering and 11 central sites served as targets. The algorithm correlated local and peripheral histories, inferred cloud travel direction and lag, and shifted the upwind measurements to forecast irradiance at each target. When suitable peers were unavailable it used local clear-sky-index persistence, which assumes the latest fraction of clear-sky irradiance persists. [Short-term peer-to-peer solar forecasting in a network of photovoltaic systems](https://doi.org/10.1016/j.apenergy.2017.09.115) · [Author’s full account, Ch. 4, Table 4.5](https://research-portal.uu.nl/files/38022028/Elsinga.pdf)

At **5–8 minutes**, skill against local persistence was **+5.99% on 56 high-variability days, −16.0% on 126 low-variability days and −1.61% overall**. Using a sky camera to estimate direction changed those scores to +8.95%, −12.6% and +2.03%. Skill here is one minus the fitted slope of daily forecast RMSE against daily reference RMSE. The authors selected the variability threshold from the observed crossover. Deploying it as a real-time decision rule would require a separate test. [Elsinga and van Sark, Ch. 4, §§4.3–4.5](https://research-portal.uu.nl/files/38022028/Elsinga.pdf)

### Cloud motion and smoothing in Tucson

**Lorenzo, Holmgren and Cronin (2015)** interpolated a clear-sky-index map from 16 instruments and shifted it using forecast winds at the estimated cloud layer. They verified irradiance at a central sensor on 46 cloudy days. At ten minutes the forecast achieved **141.44 W/m² RMSE** and **18.63% skill** against local clear-sky-index persistence. Yet simply persisting the spatial average of the same network gave slightly lower RMSE beyond about four minutes in Fig. 10. The advected forecast retained more fluctuation, then approached the spatial average by about 30 minutes. Removing an upwind sensor impaired a seven-minute forecast in one single-layer case. Both an accurate arrival-time prediction and a smoother forecast can lower RMSE. Removing an upwind sensor helped distinguish these effects. [Irradiance forecasts based on an irradiance monitoring network, cloud motion, and spatial averaging](https://doi.org/10.1016/j.solener.2015.10.038) · [Full text, Table 1 and Figs. 9–14](https://forecasting.energy.arizona.edu/media/papers/Lorenzo_et_al_2015_Irradiance_Forecasts_based_on_an_Irradiance_Monitoring_Network_Cloud_Motion_and_Spatial_averaging.pdf)

### Typhoon tracks with extra atmospheric profiles

**Chou et al. (2011)** ran forecasts with and without aircraft-deployed dropsondes around western North Pacific typhoons. Both runs kept the routine observations. Vertical profiles constrain the storm environment and steering flow. The US GFS used three-dimensional variational assimilation and the European IFS used four-dimensional variational assimilation. Forecast storm positions were verified against the Joint Typhoon Warning Center best track. Across 42 GFS DOTSTAR cases, the extra data improved **57% of tracks at 24 h** and **67% at 48 h**. Mean 24 h position error fell about **10%**. The IFS had a stronger starting forecast, and adding observations increased its mean error at 48 and 72 h in the smaller 2005–2009 comparison. A positive mean and a win on any individual storm are distinct claims. [The Impact of Dropwindsonde Observations on Typhoon Track Forecasts in DOTSTAR and T-PARC, §§2–4, Figs. 2–5 and 9](https://elib.dlr.de/66965/1/2010MWR3582.pdf)

---

## A physical feedback loop with upstream preview

### What happened on a turbine

**Schlipf et al. (2014)** kept the CART2 turbine’s rotor-speed feedback controller and added a feedforward blade-pitch command. A nacelle-mounted Doppler lidar sampled the approaching wind at five ranges from **42.7 to 85.3 m**. The team aligned these readings using mean wind speed, averaged them into a rotor-effective wind estimate and filtered frequencies that correlated poorly with conditions at the rotor. Available preview depended on wind travel time, scan duration and filter delay. The target was an area-average disturbance, making this a particularly close analogue for prediction of an aperture-averaged mode. [Field Testing of Feedforward Collective Pitch Control on the CART2 Using a Nacelle-Based Lidar Scanner, §§3–5](https://www.nlr.gov/docs/fy15osti/55222.pdf)

| Measured field condition | Generator-speed standard deviation | Tower-base damage-equivalent bending moment |
| --- | ---: | ---: |
| Feedback alone | 6.89 rpm | 4.85 kN·m |
| Feedback plus highly correlated preview | 4.74 rpm | 4.38 kN·m |
| Feedback plus weakly correlated preview | 8.77 rpm | 5.79 kN·m |

With useful preview, speed variation fell about **31%** relative to feedback alone. With weak correlation it rose about **27%**. The authors traced corrupted returns to hard targets, probably a meteorological mast and guy wires. Four usable data blocks provided 32-second sections sampled under different winds in the three rows. The reversal is direct evidence that feedforward can help or harm physical control. The percentages have limited precision as estimates of typical operating performance. [Schlipf et al., Tables 1–2, §§4.3–5.2](https://www.nlr.gov/docs/fy15osti/55222.pdf#page=10)

### What survived a turbulence-model change

**Guo, Schlipf and Cheng (2023)** repeated feedback-only and feedback-plus-preview simulations using identical wind fields for each pair. OpenFAST modelled a 5 MW turbine with a four-beam lidar and a ROSCO feedback controller. The study used two evolving turbulence models, Mann and Kaimal, three atmospheric stability classes, and 12 seeds per class. Each run retained 30 minutes after initialization. The authors explicitly budgeted scan averaging, filter lag and pitch-actuator delay. [Evaluation of lidar-assisted wind turbine control under various turbulence characteristics, §§2–5](https://wes.copernicus.org/articles/8/149/2023/)

Rotor-speed standard deviation fell by **up to 40%** in the simulated conditions. Kaimal-model tower-base fatigue-load reductions ranged from **3.6% to 13.4%** above 16 m/s. Load relief generally ranked highest in unstable air and lowest in stable air. The Mann model predicted greater spatial coherence and generally larger benefits. The result supports testing more than one temporal-evolution model in AO and reporting the frequencies that actually drive residual error. [Guo et al., Figs. 13–14 and §6](https://wes.copernicus.org/articles/8/149/2023/#section6)

---

## Can a wave gauge predict the next crest?

### Two experiments at the same Pico power plant

**Paparella et al. (2015)** forecast water level inside the plant’s oscillating-water-column chamber using its local sonar history, then added a pressure-derived wave measurement **60 m up-wave**. The unloaded chamber had a dominant period near 10 s. The linear autoregression used 30 local samples. Its augmented version (ARX) also used upstream history, with about **7 seconds** of direct propagation preview. Two field records covered about 25 and 10 hours. In the first deployment the local model won at leads from 10 s to roughly 22–27 s, depending on filtering. In the second it won at every tested lead. A small neural ARX model also underperformed linear ARX in both deployments. Crucially, the study applied an offline forward-and-backward filter. Future samples contributed to the filtered inputs. [Up-Wave and Autoregressive Methods for Short-Term Wave Forecasting for an Oscillating Water Column, §II and Figs. 8–11](https://mural.maynoothuniversity.ie/id/eprint/9434/1/JR-Up-Wave-2015.pdf)

**Monk (2016)** revisited Pico using six pairs of operational records and predicted the chamber’s **excitation elevation**, inferred for the operating plant. On unfiltered data, adding the up-wave channel generally preserved more forecast skill beyond **3 s** over the tested 0.5–20 s range. In record Z5,2 at 10 s, goodness of fit rose from about **40 to 57 points** (Fig. 6.8, graphical reading). Strong offline filtering largely erased the difference. In simulated valve control using recorded conditions, better forecasts reduced turbine stall occurrence for the envelope controller, while the incremental change in electrical power varied by case. The physical valve trial used local autoregression. The two Pico studies differ in plant state and target, and Monk’s own filtering comparison shows why preprocessing matters. [Forecasting for Control and Environmental Impacts of Wave Energy Converters, Ch. 6, Figs. 6.8, 6.10 and 6.17](https://pure.plymouth.ac.uk/ws/portalfiles/portal/38463978/2016monk10133684phd_edited.pdf#page=200)

### Directional seas in simulation and offshore

**Chen et al. (2023)** trained a neural network on simulated directional seas and compared local history, two upstream buoys, and both together. In a linear wave field with 12 s peak period, 8.6° directional spread and a well-aligned array two peak wavelengths upstream, local history gave about half a period of useful prediction. With both sources, the variance-normalized mean-square error (MSE) stayed around or below 0.1 to roughly **five periods** near the central direction (Fig. 8, 300 realizations, approximate contour reading). This is a favourable geometry in a synthetic ocean. [Wave-by-wave prediction for spread seas using a machine learning model with physical understanding](https://doi.org/10.1016/j.oceaneng.2023.115450) · [Full text, §4.1 and Figs. 7–8](https://api.research-repository.uwa.edu.au/ws/portalfiles/portal/399430077/THESIS_-_DOCTOR_OF_PHILOSOPHY_-_CHEN_Jialun_-_2024_.pdf#page=68)

**Chen et al. (2024)** used 204 s of three-axis motion from three upstream buoys to forecast surface elevation at a fourth off Albany, Australia. They evaluated 12 s forecast errors during the first hour of each six-hour block in an **88-day deployment**. Relative buoy motion shifted the phase of forecast crests. In one case the standard neural network predicted the crest about 2 s early. Correcting for geometry improved timing. Aligned seas supported useful forecasts up to about three peak periods in favourable cases. Both the neural and physics-based models struggled when one of two swells arrived about 60° off-axis. The target buoy supplied training labels and verification, while the upstream buoys supplied the forecast inputs. [Phase-resolved wave prediction with varying buoy positions in the field using machine learning-based methods, §§4–5 and Figs. 10, 13–14](https://doi.org/10.1016/j.oceaneng.2024.118107)

---

## Coastal currents and observation-network design

### Independent verification after the observations stop

**Sperrevik, Christensen and Röhrs (2015)** used a regional ocean circulation model (ROMS) off northern Norway. Four-dimensional variational assimilation adjusted the initial state using the preceding 24 h of observations. Four runs used six temperature/salinity profiles, coastal radar surface-current vectors, both observing systems, or neither. Each model then ran freely for four days. Seven surface drifters provided independent trajectory observations. [Constraining energetic slope currents through assimilation of high-frequency radar observations, §§2 and 4](https://os.copernicus.org/articles/11/237/2015/os-11-237-2015.pdf)

During the **first 48 forecast hours**, trajectory skill was **0.16 with profiles, 0.33 with profiles plus radar, 0.30 with radar alone and 0.18 with neither** (1 is perfect). This is a score difference of 0.17 for adding radar to profiles. Drifters left the footprint quickly, limiting this test to one initialization. A separate comparison with no assimilation supported a directional improvement but was inconclusive for speed. The experiment also used retrospective atmospheric forcing. [Sperrevik et al., §4.3, Table 3 and Figs. 8–9](https://os.copernicus.org/articles/11/237/2015/os-11-237-2015.pdf#page=9)

### What the baseline changes in the Ibiza Channel

**Hernandez-Lasheras et al. (2021)** combined satellite sea level and temperature plus Argo profiles in ROMS using local ensemble optimal interpolation, then added surface velocities from two coastal radars. Against 13 independent drifters, the direct-restart version reduced mean separation at 48 h from **18.9 to 12.8 km**, a **32%** reduction calculated from the reported distances. The paper’s **53%** figure uses **27.2 km with no assimilation** as its baseline. With a gradual model restart, adding radar vectors changed 16.7 to 14.0 km. Benefits concentrated inside coverage, and some individual tracks worsened. Daily particle releases used fields updated every three days. The 48 h measures trajectory duration, and some trajectories can experience a later assimilation cycle. [Evaluating high-frequency radar data assimilation impact in coastal ocean operational modelling, §§2.3–2.4, 3.3–3.4 and Figs. 8–10](https://os.copernicus.org/articles/17/1157/2021/os-17-1157-2021.html)

### Testing a proposed array before building it

**Hernández-Lasheras et al. (2025)** added two hypothetical mainland radar sites to the two island sites. One ocean simulation generated reference fields and noisy observations, and a second simulation assimilated them. In August, the background model had the wrong flow direction in the western channel. The expanded layout cut meridional surface-current RMS error **19% relative to the existing layout** and raised correlation from **0.57 to 0.71**. The increment was smaller in September–October, when the background already captured the main flow. These are period-wide comparisons of cycling model fields. The simulations shared equations and atmospheric forcing and used idealized observation errors. [High frequency radar observing system simulation experiment in the Western Mediterranean Sea](https://doi.org/10.1016/j.ocemod.2025.102553) · [Full text, §3.2 and Figs. 9–10](https://arxiv.org/html/2406.03579v1)

---

## What the evidence implies for predictive AO

The proposed ELT experiment asks whether an auxiliary WFS sees turbulence before it enters the 39 m main pupil and whether that observation extends the useful forecast horizon. Score piston-free, DM-controllable optical path difference over the whole pupil at 10, 50, 100, 250 and 500 ms from issue. The weather and ocean results motivate the comparison. They provide no estimate of the achievable AO horizon or optical performance.

### Identify what the array adds

Give the main-only and distributed Wiener/LMMSE predictors the same main history, atmospheric realization, target and eligible times. Report RMSE in nm and conditional MSE reduction, **1 − MSE(distributed) / MSE(main)**, at each lead. Compare each arm with one frozen reference to measure horizon extension. Evaluate CNN/ConvLSTM using the same causal inputs after measuring the linear gain. [Wind-station input comparison](https://arxiv.org/pdf/2207.14679#page=13) · [Local, upstream and combined wave predictors](https://doi.org/10.1016/j.oceaneng.2023.115450)

### Test geometry, latency and loss of coherence

At 20 m/s a frozen layer travels 10 m in 500 ms. Trace the future main pupil backwards using each layer’s wind. Project each timestamped auxiliary measurement using its baseline, guide-star angle and layer height. Separate incoming regions unseen by main history from repeated measurements and from reconstruction by spatial correlation. Compare dome-constrained and ideal layouts. Perturb wind, pointing, photon noise, data age and layer decorrelation. Report paired gains for held-out episodes, including losses and differences between a narrow strip and the full pupil. [Moving-buoy registration](https://doi.org/10.1016/j.oceaneng.2024.118107) · [Pico filtering experiment](https://doi.org/10.24382/4262) · [Turbulence-evolution comparison](https://wes.copernicus.org/articles/8/149/2023/)

### Measure what reaches the science image

Keep the main WFS residual measurement, the calibrated main DM response and the existing feedback controller active. Refresh preview estimates as telemetry arrives, reconcile them with feedback, and issue one command at its scheduled application time. Compare feedback alone with forecast-assisted feedback on matched disturbances. Record latency, stability, residual WFE, temporal spectra, Strehl and the PSF halo. A reduction in offline forecast RMSE still needs this optical test. [Irradiance smoothing and timing](https://doi.org/10.1016/j.solener.2015.10.038) · [Measured closed-loop turbine response](https://www.nlr.gov/docs/fy15osti/55222.pdf#page=10)


### Translation to the fixed-sector experiment

The local-history baseline, the directional comparisons and the mixed field outcomes suggest three distinct tests. First verify where a helper can directly see a future pupil parcel. Next compare the upstream layout against equally illuminated in-pupil sensors and a uniform ring, on both the common incoming region and the whole pupil. Finally compare the delivered optical residual under causal command timing. Keep empty fields, unavailable helpers and adverse winds in the operational population. The proposed fixed-sector experiment and its optical geometry are specified in the [simulation roadmap](../docs/simulation-roadmap.md). The [source-by-source audit](../reviews/independent-v3-sources.md) identifies the comparator and observable behind each cross-domain result.
