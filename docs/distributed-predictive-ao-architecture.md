# Distributed Upwind Wavefront Sensing for Predictive Adaptive Optics
## Development specification v4.0.2 · Fixed upwind sectors and predictive information

**Research question.** Which circumferential array provides the most additional information about the future main-pupil wavefront for a given photon budget, hardware cost, site and atmosphere? Compare the distribution and diameter of helper apertures while keeping main feedback active. The planned end-to-end performance readouts are held-out variance reduction over main history, useful look-ahead and closed-loop residual WFE. The first comparison places the same inventory of auxiliary sensors in separate fixed installations with a full ring, fixed upwind sectors and a virtual in-pupil control. Score the incoming region and whole pupil separately. The bounded P0 fixture exercises this comparison. Engineering performance and the optimum layout remain open.

~~~json
{
  "kind": "architecture_spec", "version": "4.0.2", "date": "2026-11-13",
  "language": "en", "single_ring_reference": "L01", "status": "design",
  "primary_endpoints": ["whole_pupil_rmse_nm","incoming_region_rmse_nm_by_layer",
    "paired_mse_gain_by_lead","useful_horizon_extension_ms"],
  "initial_layouts": ["uniform_ring","custom_ring","upwind_sector"],
  "initial_mobility": "fixed_for_run", "bounded_fixture": "P0",
  "primary_confirmatory_lead_ms": 500,
  "phases": ["P1","P2","P3","P4"], "systems": ["S1","S2","S3","S4"],
  "array_studies": ["MR-A","MR-B","MR-C","MR-D","MR-E"],
  "site_studies": ["SITE-A","SITE-B","SITE-C","SITE-D","SITE-E"],
  "commissioning_only": ["E01","E02","E03","E04","E05","E06"],
  "donor_distribution": "shack-hartmann-ao-simulation",
  "donor_commit": "556c3273cc5206e9759ad4b43a2f068912163da2",
  "working_units": {"distance":"m","time":"s","angle":"rad"}
}
~~~

### From measurement to correction

Main WFS → measured residual → calibrated feedback controller → main DM. This branch runs at every control tick. The auxiliary branch measures local slopes on distinct lines of sight. It registers them in space and time, constrains the incoming layer fields and winds, and provides a rolling forecast for the science aperture. A fusion adapter requests one bounded correction for the actual actuator time using both sources. Auxiliary stations own their local calibrations. The main interaction matrix belongs to the main WFS and DM for a fixed optical configuration.

Conventional main-telemetry prediction addresses short servo delays, typically a few milliseconds in the commissioning design. Upwind prediction asks whether a previously unobserved patch can supply useful lead of tens to hundreds of milliseconds. The predictor can refresh an estimate for the same target time throughout the intervening period. A forecast lead, a sample's age and an RTC command latency are separate quantities.

### How to read the design

L01 is the 39 m single-ring benchmark. MR and SITE are the design and environmental studies. P1–P4 and S1–S4 identify phases and system variants. U, M, G and R identify modules, models, qualification gates and sources. JSON blocks are individually parseable. P0 is the bounded single-ground-layer Wiener experiment. E01–E06 retain the separate 2 m source-smoke and commissioning fixtures. A gate below describes a required verification, including new work on the site model and closed-loop forecast fusion. A measured result has an explicit fixture and evidence record. The annotated site literature index accompanies the expanded model register.

---

## Array configuration and node resolution

The system accepts an ordered list auxiliary_array.rings of arbitrary length, including an empty list. A ring is a mechanical layout group. A separate atmosphere.layers list describes refractive layers; every visible ray traverses the relevant physical layers, regardless of the ring that launched it. The complete YAML design example is in the [example configuration](../configs/examples/multi-ring.yaml). The three nominal radii, counts and diameters below illustrate the v3 full-ring profile. The [fixed-sector YAML](../configs/examples/upwind-sector.yaml) gives a v4 configuration using the same ring and slot fields.

~~~json
{
  "kind": "legacy_layout_excerpt", "schema_version": "3.0",
  "main_telescope": {"preset":"ELT_scale","aperture_m":39.0},
  "auxiliary_array": {"enabled":true, "rings":[
    {"id":"inner","radius_m":80,"telescope_count":4,"angular_offset_deg":0,
     "spacing":"uniform","aperture_m":0.5,"height_m":3,"enabled":true},
    {"id":"middle","radius_m":110,"telescope_count":6,"angular_offset_deg":15,
     "spacing":"custom","relative_azimuths_deg":[0,48,119,181,237,306],
     "aperture_m":0.8,"height_m":4,"enabled":true},
    {"id":"outer","radius_m":140,"telescope_count":8,"angular_offset_deg":10,
     "spacing":"uniform","aperture_m":1,"height_m":5,"enabled":true}
  ]}
}
~~~

**Expansion.** For uniform spacing, slot k uses α = offset + 360 k/N degrees, k = 0,…,N−1. For custom spacing, require exactly N relative angles and add the offset once. A node override of azimuth_deg sets its absolute layout angle. Each node may override guide_star_id or specify an explicit time-stamped guide direction with a source flux/magnitude; both pass the visibility test before assignment. Normalize modulo 360. Resolve radial and height overrides before deriving ENU coordinates. Each ID is ring_id/zero_based_slot and remains stable across ring reorderings, removals of other rings and dropouts. Keep IDs separate from contiguous indices allocated for a particular matrix or batch.

**Precedence.** Merge library defaults, named preset, array defaults, ring defaults and slot overrides from least to most specific. Merge nested mappings by field; explicit lists replace lists. A switch of mutually exclusive policy, such as WFS fixed_count replacing target_pitch, drops the inherited arguments of the previous policy. Validate references and reject incompatible surviving fields. Availability requires array, ring and slot to be enabled plus current per-exposure validity. Preserve configured assets and costs when they are switched off. Reject invalid/duplicate IDs or slots, nonpositive enabled apertures, colliding pads and site-excluded placements. Allow zero helpers and arbitrary subsets. Record all decisions and geometry digests in a node manifest.

**Geometry, placement and mobility.** Geometry owns the ring list and hardware inventory. Placement sets node azimuths using uniform_ring, custom_ring or upwind_sector. Mobility owns when a resolved position may change. The first implementation uses fixed_for_run: resolve once from the initial environment estimate, persist the result, and keep every position fixed through wind changes and outages. Each layout returns the same sequence of telescope states, including the empty main-only case. The public prototype generate_layout(config, EnvironmentEstimate) returns a sequence of TelescopeState records. Geometry, WFS operators, prediction and downstream control are required to consume these states through the same interfaces. Future ideal_reposition and move_settle_observe policies reserve an interface for new position epochs, settling, acquisition and telemetry gaps. A future constrained optimizer must submit ordinary configurations to the same clearance checks. Unsupported mobility requests must fail explicitly.

**Legacy inputs.** The v3 multi-ring profile remains a valid fixed example. Legacy uniform/custom spacing supplies the corresponding full-ring placement when a placement policy is absent. Preserve telescope_count, aperture_m, numeric slot identifiers and nested overrides. Older one-radius profiles can be migrated to a one-item ring list. Translate legacy explicit station lists to absolute azimuth/radius overrides. Reject ambiguous or conflicting specifications before generating measurements.

---

## Fixed upwind-sector placement

Use ENU positions in metres and internal angles in radians counterclockwise from east. API wind vectors (v_E,v_N) point downwind. For speed above the calm threshold, the upstream azimuth is atan2(v_N,v_E) + π modulo 2π. An input meteorological bearing A is clockwise from north and describes where wind originates. Its ENU transport vector is (−s sin A, −s cos A). A westerly wind therefore moves east and centres the sector on the west side. Celestial azimuth retains its distinct north-through-east convention. [R53]

Resolve each ring's placement by inheriting array-level placement and applying ring-level overrides. A manual reference specifies the upstream azimuth directly. selected_layer reads one named layer vector from the available environment estimate. ground_wind reads the near-surface environment vector. Wind reference modes are manual, selected_layer and ground_wind. Set the physical speed threshold with calm_threshold_mps (default 10⁻⁶ m/s) and the optional calm-direction override with fallback_upwind_azimuth_deg. Different rings may select different references. Two opposing layers retain their own vectors. Wake orientation always uses the site near-ground flow, even if placement follows a high layer. Persist source, epoch, layer ID where applicable, reference vector, threshold, fallback and offset. Fix an explicit fallback upwind azimuth or reject an occupied sector with an indeterminate direction.

For ring radius R, centre c = upstream azimuth + angular_offset_deg converted to radians, and width Θ strictly between 0 and 2π, set α_k = c + [k/(N−1) − 1/2]Θ for k = 0,…,N−1 and N ≥ 2. N=1 places the station at c. An empty ring emits no observations and needs no wind reference value. Uniform full rings use k/N turns and have no duplicated endpoint. Custom sector angles are signed offsets from c inside the arc. Validate the count and N=1 centre rule, then wrap final angles exactly once. Validate absolute slot overrides against the stated placement constraints. Sector width and count can change separately. These arc and footprint formulas are project Euclidean constructions, using the wind convention in R53 and optical intersection geometry in R04/R07.

Apply minimum horizontal centre distance to all installed pairs across and within rings, as well as declared pad envelopes, allowed installation area, terrain and building exclusions. Physical station clearance is an installation input independent of optical diameter. Return station IDs, actual distance, required separation or intersected volume for a rejected candidate. A disabled installed asset still occupies its pad. A virtual near-edge or in-pupil comparison uses an explicitly ideal scene with synthetic pads. It cannot establish installability at the ELT.

**Acceptance.** Exercise N=0 and N=1, more than three rings, ±180° wrap, a west wind expressed both ways, opposing layers, calm fallback/rejection, custom and absolute azimuths, incompatible pad separation across two rings, an occupied building exclusion and a wind rotation after initialization. Verify identical node states after rotation and changed advection under the new wind. Plot stations, enabled/disabled footprints, buildings, forbidden area, reference wind and an identified layer's measured and future target footprints.

---

## Main and auxiliary telescope apertures

| Model | Normative physical and numerical contract | Reference |
| --- | --- | --- |
| M22 | Build coordinates, clear-area weights, obscurations and spiders in metres for each telescope. For an endpoint grid with N samples across diameter D, dx = D/(N−1). In fixed-count SH mode, pitch = D/n. In target-pitch mode set n = max(1, floor(D/p_requested + 0.5)) and use the actual pitch D/n. Rebuild valid lenslets, gradient responses and the supported spatial band. | R06, R07, R09, R17, R20 |
| M23 | For a point source with spectral irradiance Fλ at the telescope, expected source electrons per lenslet = exposure × clear lenslet area × integral of Fλ(λ) λ/(hc) × optical throughput × QE over the band. Fλ is energy per area, time and unit wavelength; use mutually consistent spectral units. Model sky, dark and read noise separately. | R06, R17, R39 |
| M24 | Propagate the science field on the resolved pupil and produce an equal-flux diffraction reference with identical masks and sampling. The natural angular unit is λ/D radians. Using a fixed angular detector requires a new λ/D conversion. Recompute modal projection and aperture-filtered covariances on the physical geometry. | R03, R09, R10, R20, R25 |

**Main instrument.** main_telescope declares diameter, pupil height, obscuration diameter ratio, spider vanes or mask, pupil sampling, WFS lenslet geometry and sampling, DM layout/actuator pitch or count and influence maps, science wavelength, loop frequency, exposure/readout, compute and DM delay. Use 8.2 m (VLT-scale), 12 m (intermediate), 39 m (ELT-scale) or any physically valid custom diameter. These are scale presets; each resolved profile records its other optical assumptions. Site selection is independent. Changing the main diameter leaves the explicitly chosen physical site dimensions intact.

**Rebuild on aperture change.** Invalidate physical pupil coordinates, masks, footprint and overlap maps, required phase-screen support/spectral sampling, spatial averaging, valid WFS rows and identities, DM geometry, actuator response, interaction matrix/reconstructor, target basis, spatial/temporal covariance, PSF reference and angular calibration wherever dependencies differ. Preserve the specified atmospheric physical r0, L0 and layer winds when the experiment holds seeing fixed. Reuse a latent screen only after coverage, period and spectral checks on the expanded ray union. Equal matrix shape never licenses reuse across physical calibration IDs.

**Auxiliary photometry and modes.** Accept arbitrary positive diameter per slot, including 0.3, 0.5, 0.8 and 1.0 m. Resolve the selected guide's magnitude, band, zero point and spectral convention, detector, optical throughput, QE, exposure and clipping per station. Convert flux to expected source electrons with M23 and integrate expected images through the exposure before sampling detector noise. Track partial lenslet area and spot size, plate scale, truncation, background and calibrated angular slope covariance. A phenomenological slope-noise override can exercise faults, with a separate label. At equal source/throughput/exposure and filled pupils, doubling D quadruples total photons; at fixed pitch this can increase the lenslet count with similar photons per full lenslet. At fixed count the subaperture pitch doubles. These policies test different observables.

---

## Module boundaries and calibration identities

| Module | Owner and suggested path | Data and boundary |
| --- | --- | --- |
| U14 | New · geometry/auxiliary_ring, site_geometry | Resolve site, main and ring inputs into station records and valid pad footprints. Generate all global IDs before building numerical arrays. |
| U15 | New · geometry/ray_intersection, dome_obscuration and sensing/guide_star_selection | Given time-stamped candidate directions, compute clear rays, partial illumination if supported and rejection reasons, then choose available guides. Reuse the identical rays for layer footprints and wake. |
| U16 | New · atmosphere/dome_wake, local_seeing | Evolve the shared localized 3D index field and individual local disturbances. Map each physical aperture and guide ray bundle to OPD and path covariance separately from free-atmosphere layers. |
| U17 | Adapt U04 · sensing/wfs_forward_model, sensor_quality | Resolve aperture and detector response, convert sky flux to expected per-lenslet counts, output heterogeneous row IDs and causal quality metadata. Publish covariances in the units of the active calibrated rows. |
| U18 | Extend U06/U07 · prediction/sensor_fusion, sensor_gating | Use dynamically available station/row subsets for Wiener or neural prediction with masks, ages, pointing, geometry and risk. Record participation, rejections, elapsed time and fallback. |
| U19 | Extend U08/U09 · experiments/array_design | Expand candidate layouts and budgets, generate matched trial keys, rank on validation winds/sky, confirm on separate episodes, and emit uncertainty, resource use and failure cases. |

**Per-exposure data.** Bind each frame to an immutable acquisition-time telescope state or content-addressed geometry snapshot. Persist position, aperture and orientation, guide ID/direction, geometry and calibration IDs, exposure/availability times, row IDs, slope unit, covariance reference, mask, reason flags and quality. Track expected source electrons per lenslet. A new layout or guide creates a new mapping and covariance identity. Past frames keep their original geometry even after a later station state is superseded. Invalid rows are excluded or explicitly masked. Check an old/new-position pair with identical sensor ID, a blocked exposure with an all-false mask, and a valid zero-tilt exposure. Preserve all eligible science timestamps through outages.

**Information boundary.** AtmosphereTruth generates wavefronts, wind/height truth, contamination and scoring labels. EnvironmentEstimate contains the timestamp, release time, source, uncertainty and measurements available for placement, prediction or gating in the full design. The fixed prototype accepts a source-labelled wind snapshot released no later than the installation epoch. Operational time-varying estimation needs separately qualified uncertainty and update records. Exact environment inputs require an oracle label. Operational policies can choose only from estimates released before the decision. Separate ideal wake rejection from causal risk estimation. Select layouts or hyperparameters on disjoint training/validation episodes and prohibit test truth in placement, gating and forecast inputs.

**Reuse boundaries.** At the pinned source, build_pupil_geometry supports diameter, central_obstruction_ratio and the native horizontal/vertical cross spider. Use that exact path where applicable. Arbitrary vanes, segmented masks, physical pad/ray geometry, local plume fields, variable-size batching and budget accounting are experiment-side adapters requiring qualification. Native atmosphere queries share one realization for all directions. For non-coplanar launches apply the correct ray-layer intersections; a single ground-baseline crop of a directional sum assumes the same effective pupil datum. Qualify the explicit per-layer sampler or equivalent transform on finite-height fixtures.

**Calibration scope.** S1–S4 share the main DM–main WFS interaction calibration for the same main optical configuration. A change solely in helper position or pointing regenerates the affected auxiliary operators and predictor/fusion cache entries. Main calibration remains valid under that change. Key covariance caches by the actual sequence of geometry, guide, exposure, lag, supported rows, noise/quality policy and model version. A helper aperture change regenerates its footprint, lenslet mask, spot response, noise model and affected cross-covariances; a new main geometry regenerates its own main calibration. Stamp calibration assets with physical configuration, not just vector length. Separate self-reported model uncertainty from test-episode truth in run outputs.

---

## Site geometry, sky visibility and layer intersections

| Model | Geometry contract | References |
| --- | --- | --- |
| M18 | Resolve every entrance pupil, guide direction, obstacle and atmospheric slab into one timestamped east–north–up (ENU) frame. Intersect forward rays with opaque solids and transmitting layers separately. | R04, R07, R29, R30, R44 |

**Placement and rays.** Ring azimuth α is measured counterclockwise from east. Station centre is (R cos α, R sin α, terrain height + mount height). Sky azimuth A is measured eastward from north. At elevation E the unit ray is d = (cos E sin A, cos E cos A, sin E). For a physical pupil sample u, rotate its local pupil-plane coordinates into ENU at the observation time and add the station origin to obtain p. Trace p + s d for s ≥ 0. Check pad and telescope clearance against excluded volumes independently of guide-star visibility. Record each intersection distance, object, epoch, coordinate transform and site preset.

**Optional ELT scene.** ESO gives an enclosure diameter of about 93 m, a height of about 80 m and a surrounding auxiliary building diameter of 117 m. A capped cylinder is a reproducible initial enclosure envelope. The building footprint is a pad exclusion; assign a documented surveyed or scenario height and shape before enabling its optical obstruction. Expose obstruction-only, enclosure-plus-buildings and optional terrain or time-dependent slit/shutter variants. Main-pupil rays using a model of the actual opening require their own optical path through it. A generic site supplies its own scene and horizon.

**Visibility before star selection.** Define binary V_i(A,E,t) by a forward clear-ray test and the declared pupil-clearance policy. By default require clearance across the sampled pupil; optionally carry partial transmission per lenslet with separately qualified flux and centroid calibration. Reject blocked candidates before ranking visible stars for brightness, wind-layer alignment and coverage. Preserve blocked, geometrically visible, photon-qualified and selected counts. Produce a plan view of rings and excluded pads, a per-node sky map with blocked/visible stars, and a combined coverage or multiplicity map. Declare angular domain, epoch and solid-angle weighting for sky fractions.

**Layer footprint.** For a horizontal layer at site altitude h, use s = (h − p_z)/d_z when the forward crossing exists. Trace full pupils, then transport each layer footprint with its own wind to the target time. Obstruction and wake use site rays. For a positive mounting height, a mathematical zero-altitude screen may lie below the physical entrance pupil. Give a ground-layer slab finite extent or place a representative thin screen on an intercepted plane above the pupils. Preserve the common effective pupil datum explicitly only for legacy ideal fixtures. Record the convention and avoid backward ground intersections.

---

## Free-atmosphere strength along slant rays · F05

Define input J_z,l = ∫ Cn²(z) dz over layer l as a vertical integral. A straight beam crossing an entire plane-parallel layer at elevation E has J_los,l = J_z,l / sin E. For a truncated crossing use the actual integrated segment. At a common wavelength r₀(E) / r₀(90°) = sin(E)^(3/5) for identical fully crossed layers. At 30° the path strength doubles and the Fried length is 0.660 of its zenith value. Record vertical versus line-of-sight input conventions, passband and absorption separately. [R02, R49]

For future SITE optical runs, use a shared stratified 3D refractive-index field in finite slabs with independent layer seeds. Normalize each homogeneous slab from its vertical Cn² profile. Integrate along both beams, rotate gradients into each local pupil basis and form auto- and cross-ray OPD covariance by double integration of the same two-point covariance. The path integration supplies the airmass factor; do not multiply by it again. When using an equivalent thin-screen approximation, qualify its projected-frequency convention, near-axis domain and cross-covariance against this shared-volume reference. Ray/obstacle intersections alone suffice for binary visibility.

**Qualification.** In a plane-parallel homogeneous slab thick relative to the index correlation length, compare the phase structure function at fixed transverse separation at 90° and 30° with the predicted path-strength ratio, resolving finite-slab and spectral errors separately. Require identical-ray equality, reciprocal covariance under beam exchange, positive semidefinite joint covariance, correct local slope axes, and agreement with a two-beam aperture-filtered covariance or cross-spectrum in its applicable geometry. Register tolerance and valid elevation range before site forecasting. The donor directional sampler is a near-zenith model pending this additional qualification. [R04, R07, R20, R48, R49, R54]

---

For finite slabs derive transported overlap at individual altitudes before aggregation to the science rays. Publish the fraction of vertical turbulence strength covered, integrating the per-altitude intersection indicator against Cn²(z) dz with the specified projection. Refine vertical quadrature, report depth-resolved masks and keep geometric fractions separate from recovered phase variance. A 4 mrad helper traversing a 1 km slab shears 4 m across it. A 0.5 m disc centered on a target ray at mid-depth can intersect that ray over only 125 m instantaneously. A 1 ms exposure at 20 m/s along the shear can extend this to 130 m. Thin-layer L01 and volume SITE have different evidence gates. [R48, R49]

## Visibility example for a three-ring array

![Resolved circumferential array, sky visibility at the east inner station and multiplicity of clear stations](figures/multi-ring-visibility.png)

The example contains 18 installed stations, 17 enabled. The centre disks represent a 93 m diameter, 80 m high closed enclosure proxy and a 117 m diameter surrounding-building proxy. Its assigned 8 m roof height is synthetic. The azimuth/elevation maps test 33 pupil rays per enabled station at each 1° sky cell. All sampled rays must clear both solids. They describe geometry before star selection, photon losses or wake weighting.

At the east inner station (80 m east, 3 m high), the westward sky direction (azimuth 270°) is blocked at elevation 30° and clear at 80°. Across the array the same directions admit 14 and 17 stations. The shading counts clear stations, without implying that any sufficiently bright guide exists there. Generate the sky map and individual guide markers for every enabled station in a full SITE-B trial. [M18, R29, R44]

---

## Enclosure wake and optical-path nuisance

| Model | Measurement model | References |
| --- | --- | --- |
| M19 | A near-field, wind-oriented three-dimensional volume modulates a stochastic refractive-index field. Integrate that field along rays across the entrance pupil to obtain wake OPD. Proposed plume shape and strengths are scenario parameters. | R01, R03, R22, R29, R31, R32, R33, R34, R35, R41, R45 |
| M20 | Combine shared free-atmosphere and ground-layer OPD with path-specific enclosure wake and telescope-local seeing before WFS measurement. Propagate spatial, inter-station and temporal covariance when rays share turbulent volume. | R01, R02, R06, R07, R17, R32, R33 |

**Parameterized field.** Use local coordinates along the near-ground flow, across that flow, and vertically from the site datum. Freeze the scenario definition of the downwind wall, plume origin, coordinate axes, support and normalization. The reference synthetic envelope uses an origin at the downwind tangent point of the capped enclosure footprint at ground level, lateral width a(x)=a₀+kx and height H. For 0<x<L, |y|<a(x), 0<z<H, let f = cos²(πx/(2L)) cos²(πy/(2a(x))) sin²(πz/H). Set f=0 outside the support including the upstream boundary. This idealized sharp onset is a scenario choice. Attach separate seeds and supports to internal or instrument-local seeing. In a changing-wind scenario store the evolving origin/envelope and integrate the downwind velocity over time. At calm wind use a declared orientation or a separate calm plume fixture.

**Ray integration.** For illuminated pupil coordinate u store the crossed path length L_i(u,t), the wake-strength integral J_i = ∫ Cn² ds in m^(1/3), and w_i(u,t) = ∫ δn(r,t) ds in metres. J_i specifies turbulence strength; a signed OPD realization requires refractive-index fluctuations or statistically consistent correlated phase screens. Compute phase as 2πw_i/λ. Where a covariance model replaces explicit fields, the OPD covariance for two rays is the double path integral of their index cross-covariance. A uniform OPD across a pupil is piston and gives zero geometric slopes. An upwind station may still have a ray through the wake. Emit time-varying path lengths, OPD, slope-error covariance and contamination risk.

**Truth and observations.** For a linear slope sensor, y_i = H_i(w_atm,i + w_wake,i + w_local,i − w_DM,i) + n_i, with w_DM zero for the open-loop helpers. All w terms are already sampled at the physical pupil. H_i then averages mapped OPD gradients over active lenslets and the exposure. For an image-forming WFS, propagate the summed OPD to detector counts before noise and centroiding. Trace the main line of sight independently and add main internal dome seeing only under its own model. Evaluate actual science residuals against the incident science-path truth, and label any atmosphere-only target explicitly. CFD or metrology imports must declare frames, units and resolution; converting velocity or temperature to optical turbulence requires a separately validated mapping. No exterior ELT wake strength is certified by this scenario.

---

## Reproducible synthetic wake · F06

Let n₀ be a stationary, zero-mean 3D Gaussian index fluctuation with angular-wavenumber spectrum Φ(κ) = 0.033 Cn²_peak exp(−κ²/κ_m²) × (κ²+κ₀²)^(−11/6). Here κ is in rad/m, κ₀=2π/L₀ and κ_m=5.92/l₀. Define B₀(d)=∫Φ(κ)cos(κ·d)d³κ using this Fourier convention. Record grid/cutoffs and convergence. The reference scenario uses L₀=5 m, l₀=0.005 m and Cn²_peak=10⁻¹⁴ m^(−2/3). This spectrum is documented for homogeneous index fluctuations. The translating finite plume and its parameters below are synthetic. [R22, R32, R41, R54]

For two positions r,s at times t,t′ use covariance √[f(r,t) f(s,t′)] B₀(r−s−∫v_g dt) exp(−|t−t′|/t_c), integrating v_g from t′ to t. This corresponds to shared Fourier innovations with Hermitian symmetry and temporal decorrelation applied to the base field before spatial tapering. A locally constant Cn² fraction f=1/4 requires an index-amplitude multiplier 1/2. The example uses t_c=0.15 s. ΔT is scenario metadata in this model: Cn²_peak is a separate input. A calibrated thermal response requires measurements or a CFD-to-index transfer function with known units. When disabled the wake contribution is identically zero. [R22, R32–R35, R41, R54]

Integrate the specified kernel on each ray pair to obtain the complete OPD covariance, retaining the target–helper block if both cross the same volume. Separate nonintersecting rays may still have correlated samples if they pass through neighbouring parts of the plume. Use separate homogeneous fixtures at f=1 and f=1/4 for strength scaling. The open plume has supremum one at its upstream boundary. In the tapered plume the exact equal-time two-point structure function is √(f_r f_s)D₀(r−s) + B₀(0)(√f_r−√f_s)². Check this expression, the sharp onset under grid refinement, convergence of a finite-slab integral, cross-covariance for coincident and distant paths, and main-truth invariance only when the main path misses the wake. Report realized mean/variance and co-moving covariance over the admitted sample ages. Sample variance of short, finite paths need not obey a long-path seeing approximation. [M19, M20, R54]

---

## Quality-aware fusion and failure tests

| Model | Prediction policy | References |
| --- | --- | --- |
| M21 | Condition the linear predictor on released, valid measurement rows and their uncertainty. Supply the learned predictor with geometry, availability, sample age and quality. Both expose the same main-only fallback. | R13, R17, R23, R36, R38, R40, R43 |

For each station and exposure log visibility, availability reason, photon count or estimate, measurement validity, wake-risk estimate, quality-policy decision and release time. A blocked star yields no measurement. A clear star may yield a contaminated measurement. Use risk inferred from causal wind, scene, calibration and available telemetry in operational arms. Truth contamination flags and perfectly known nuisance covariance belong to a labelled oracle comparison. A star change incurs the registered acquisition, reference calibration and release delay. Attach an information-contribution estimate trained on separate episodes and keep realized held-out ablation gains on the reporting side.

**Linear fusion (F03).** Build each covariance from physical acquisition coordinates (sensor, guide, pupil/row, exposure interval and release time) and quality state. The operational implementation may use an absolute lag lattice with unavailable slots, or evaluate an age-conditioned map/interpolate a validated cache. Condition means and both C_xy and C_yy on the same masks and quality covariates if rejection is informative. Index only observed, causally released rows and include correlated detector, wake and local-seeing blocks once. Retain target–wake covariance when the science path shares the nuisance. For an uncertain nonlinear selection law fit the conditional moments to representative training episodes. Qualify the age mapping with a stationary random-quadrature sinusoid: a sample a seconds old has coefficient cos[ω(τ+a)] at unit variance. Choose two ages producing opposite signs, and repeat with a truncation rule that changes the conditional mean. [R13, R17, R38, R43, R48]

**Learned fusion and control.** Supply persistent station IDs and geometry, masks per station/lenslet, photon and corruption estimates, timestamps and ages to the CNN/ConvLSTM. Keep masked positions distinct from true zero slopes and reset or invalidate stale recurrent state under dropout or re-pointing. Train with the declared availability distribution and evaluate unseen outage/contamination episodes. For offline RMSE, when no historical helper evidence remains valid or the S3 forecast misses deadline, return the paired S2 numerical forecast for that same issue and target. If S2 also fails, both affected paths use the frozen training-mean target. Score all eligible issues and report fallback rates. A quiet release tick can still use valid historical helpers. For P4 freeze a separate command fallback (qualified main-only predictor or ordinary feedback). For the native feedback fallback the predictive increment is zero. Preserve main residual feedback, main calibration and the actual-command acknowledgement.

---

## Experiments, budgets and qualification

| Experiment | Controlled comparison | Primary readout |
| --- | --- | --- |
| MR-A | One, two and three nested rings. The example installs 4, 10 and 18 helpers. Also run a homogeneous-aperture variant. Record disabled and used counts by epoch. | Total gain as resources and placement both change. |
| MR-B | Vary inner and outer radii with fixed counts and inventory. Rotate/mismatch winds by layer, sweep speeds and guide availability. | Conditional gain versus radius, layer and wind, arrival-age coverage and horizon. |
| MR-C | Factorial main diameter × helper diameter. Separate fixed-pitch and fixed-count SH policies. Pair natural flux with runs matched in detected photons per unit time. | Whole-pupil RMSE/variance reduction per main geometry, physical modal band, flux and uncertainty. |
| MR-D | Equal inventory of 12 identical helpers as 12, 6+6 or 4+4+4. Separately optimize under identical hardware-cost ceilings and photon constraints. | Cost–gain frontier, per-installed-node and per-active-node metrics, useful horizon. |
| MR-E | Observe an irregular guide sky through obscuration and rotating wakes, outages and delayed guides. | Visibility and wake errors by ring, degradation and recovery with quality-aware fusion. |

**Budget and statistics.** Define signed incremental gain ΔR = MSE(S2) − MSE(S3) in m² on the same target. Report fractional gain, bootstrap intervals and h_use alongside raw WFE. Use actual photons and detected electrons per common time interval even when cadences differ. A synthetic cost model can sum each installed telescope, optics, mount, WFS/detector and service cost plus per-pad, ring infrastructure and compute costs. Publish weights, currency or proxy units, assumed lifetimes and weight sensitivity. Disabled installed sensors still cost hardware. Separate matched-node, matched-cost and matched-photon comparisons. Keep the same trials and sky for every arm, including auxiliary outages. Rank gains on a validation population, publish nondominated configurations and confirm on untouched test wind/sky episodes. No preferred ring or aperture count is assumed. [M10, M11, R37, R38]

**Companion site tests.** SITE-A exercises N = 0, 2, 4, 6, 8, 12 and arbitrary ring counts, uniform/custom layouts and constrained pads. SITE-B runs sky selection with no solids, dome only, dome plus buildings and optional terrain/shutters. SITE-C compares wake off, ignored contamination, known-covariance oracle and causal rejection/weighting. SITE-D jointly optimizes positions, stars, apertures and count under budgets. SITE-E injects false slopes into the controller and tests WFE increase, unnecessary DM stroke, saturation, temporal noise gain, instability, PSF halo, fallback and recovery. The roadmap specifies paired inputs and deliverables for each case.

---

## Qualification of sightlines, contamination and fallback

| Gate | Test fixture | Required evidence |
| --- | --- | --- |
| G12 | A ray from (−10,0,2) m points east at a box spanning x = 0 to 2 m, y = −1 to 1 m, z = 0 to 10 m. | At elevations 30° and 60°, classify the centre ray blocked and clear, respectively. Test tangent tolerance, partial apertures, pad collision and mounting-height shifts. Verify blocked stars never reach the estimator; reconcile sky maps and star counts with the stored rays. |
| G13 | Finite uniform-index slab, zero-wake control, tilted-index patch and two rays intersecting the same random volume. | Recover w = δn L for the slab, zero geometric piston slope, expected patch slopes and shared covariance under quadrature refinement. In a wake-only helper fixture, changing wake strength must preserve same-seed science-path incident truth. Test rays from an upwind pad crossing the wake. |
| G14 | Keep atmosphere, star field and detector randomness paired across wake-off, wake-ignored, covariance-aware and dynamic-policy arms. | Report bias, modal RMSE, conditional gain, wake-induced slope variance and recovery or loss after gating. Inject contamination and total outage; verify registered fallback, stable bounded commands and feedback-only parity. Publish unnecessary DM increments, noise amplification, saturation, residual PSD/WFE and halo. |

**Report denominators.** For each ring and the full array, report installed, enabled, visible and photon-qualified node counts, the fraction of measured node-exposures affected by wake under a stated truth threshold, and the fraction selected by each causal policy. For sky coverage weight by observed solid angle and time; for candidate yield divide eligible stars by candidates in the same catalogue/epoch/patrol set. For field access (F07), sample target/time pairs from a stated population with normalized weights w. Compute sum(w × indicator that at least the preregistered number and geometry of helpers acquire sufficiently bright allowed guides). Include zero-candidate fields with indicator zero. Report performance-qualified access using an independently frozen threshold on the same denominator. Two equally weighted fields with 10/10 and 0/0 eligible candidates have 100% pooled yield and 50% field access if one eligible guide suffices. A realistic run can seed stars from ELT-GSC1.0, then apply helper-specific passbands and mount limits. [R50, R51] Distinguish geometry, faintness, wake-risk rejection, faults and missed deadlines. Store reasons that co-occur. Compute wake-induced slope variance from paired wake-on minus wake-off slope vectors with otherwise identical incident paths. Compare like-for-like noise-free sensor expectations for that variance, then restore the physical detector for predictor and closed-loop scores.

---

## Aperture, layout and budget qualification

| Gate | Test fixture | Required evidence |
| --- | --- | --- |
| G15 | One, two, three and four rings, empty array, reordered rings, per-slot overrides, disabled rings and subsets. | Check station identities, ENU values, row placement and shape against analytic expansion. Ring count and layer count vary independently. Match configured, enabled, visible and actually used counts; rejected pads produce explicit diagnostics. |
| G16 | Inject an old main response with matching dimensions after changing D. Run filled-pupil radius/flux, wavelength/PSF and signed-tilt fixtures. | Reject stale calibration. Check proportional pupil extent, fixed-count pitch, target-pitch row counts, angular scale λ/D, 4:1 total photon ratio under doubling, calibrated covariance and rank. Qualify custom spiders separately. |
| G17 | Run identical-noise, same-atmosphere paired budget and fault trials with known station count, on/off masks and exposures. | Reconcile installed inventory and per-time photon sums. Match numerical eligibility and fallback accounting. Verify gain per cost/node and leave-one-node-out marginal gains on independent test data. Report an undefined per-node ratio at N = 0. |

**Bounded donor check.** At the pinned source in this specification, 8.2, 12 and 39 m pupils on 41 × 41 samples returned different geometry hashes and physical pitches of 0.205, 0.300 and 0.975 m. With 0.1 m lenslet pitch and eight pupil intervals per lenslet, helper diameters 0.3, 0.5, 0.8 and 1.0 m generated 3, 5, 8 and 10 lenslets across and 18, 42, 104 and 164 active slope rows (fill threshold 0.35). These are source-interface checks under the stated sampling.

For the donor’s 30×30, 3-across SH fixture, flat-AB magnitude 6, 1 ms exposure, one 700 nm quadrature node across 550–850 nm, throughput 0.5 and QE 0.8, the native physical WFS reported 7,203.54 and 28,814.17 expected source electrons per frame before detector-window losses at diameters 0.5 and 1.0 m. Its prescribed detected-electron calibration mode at a fixed 500 electrons per full lenslet instead gave the same 3,467.30 electrons per frame at both diameters. Use the physical flux mode for collecting-area studies and apply throughput, QE and area once. Keep a prescribed photon budget explicitly labelled in the photon-matched control. A fixed expected photon count tests budget matching. Physical centroid covariance, operational guide-star photometry and the full site model require subsequent qualification. [R17, R20, R39]

**Node attribution.** Report total gain divided by installed assets; separately normalize by mean actually used helpers over all common decision times. For marginal gain of node i, compare a declared full-set policy with the identical policy excluding i, refitting both on training if appropriate and freezing before test. Marginal contributions can overlap under correlated measurements. Report absolute gain, denominator, incidence of zero-used frames and per-ring availability. [M10, M11, R37, R38]

---

## L01 · Single-ring long-horizon reference

~~~json
{
  "kind": "lookahead_profile", "id": "L01", "status": "proposed",
  "lead_ms": [10,50,100,250,500], "short_lag_reference_case": "E01",
  "main_telescope": {"preset":"ELT_scale","aperture_m":39,"mask_p1":"filled_disk"},
  "auxiliary_array": {"enabled":true,"rings":[{"id":"legacy","radius_m":65,
    "aperture_m":0.5,"telescope_count":8,"angular_offset_deg":0,"height_m":0,
    "spacing":"uniform","enabled":true}]}, "zenith_angle_rad":0,
  "nominal_helper_pointing": {"inward_rad":0.004,"main_xy_rad":[0,0]},
  "mandatory_comparison": "all_same_guide_direction",
  "known_layers": [
    {"height_m":0,"strength_fraction":0.65,"wind_xy_mps":[0,10]},
    {"height_m":10000,"strength_fraction":0.35,"wind_xy_mps":[20,0]}
  ],
  "r0_m_at_500nm": 0.13, "L0_m": 25, "phase1_boiling": false,
  "episode_s": 8, "history_budget_s": 3, "issue_range_s": [3,7.5],
  "primary_forecast_pair": ["S2","S3"], "primary_lead_ms": 500,
  "candidate_train_val_test_episodes": [128,64,128],
  "population": "independent_screens_within_fixed_wind_sky_and_site",
  "score_masks": ["whole_pupil","per_layer_incoming_from_main_history"],
  "reference": "training_mean_modal_target_no_telemetry",
  "minimum_skill_fraction": 0.05, "simultaneous_lower_confidence": 0.95,
  "hold_other_factors_fixed_sweeps": {
    "high_layer_height_km": [5,10,15], "high_layer_speed_mps": [5,10,20,30],
    "wind_rotation_deg": [0,45,90,180], "exterior_radius_m": [60,65,80],
    "station_count": [4,8,16], "inward_guide_mrad": [0,2,4]
  },
  "gate_by_phase": {
    "P1":["G09","G15"], "P2":["G05","G08","G09","G10","G17"],
    "P3":["G10","G12","G13","G14","G16","G17"], "P4":["G11","G14"]
  },
  "maximum_tested_lead_ms": 500, "long_horizon_experiment_executed": false
}
~~~

**Geometry first.** This legacy fixture uses coplanar effective entrance pupils. Begin with a single known translating layer, an analytic patch and noiseless slopes. Then run the fixed two-layer case above, using one continuous realization for all sightlines. First score a filled aperture so the geometry has an analytic check. Repeat using a documented ELT-like illuminated mask, including obscuration, segmentation and declared DM modal bandwidth, before drawing ELT optical-performance conclusions. The synthetic guide directions and station positions test feasibility under specified geometry. Required follow-up includes an observable guide-star configuration, throughput, brightness and station visibility.

**Sampling under L01.** Store sensor integrations at their own cadence, with release times. For the confirmatory 1 kHz timing fixture, an 8 s record allows 3 s of history, common eligible issue times from 3.000 to 7.500 s inclusive, and truth through 8.000 s. Replace frame concatenation over thousands of lags with causal bins, layer transport or a qualified reduced feature space. Freeze lag selection on training/validation; offer equivalent main-history access to both arms. If a wind/baseline combination needs longer history, extend the screens and episodes before generating any split. Record all choices in the resolved profile.

**Scale check.** A 24 m periodic band and a 128 ms record can serve the 2 m fixture only. For L01, bound the union of transformed coordinates over all stations, guide directions, layers, exposure times and targets through the longest episode, include interpolation support, then test period and spectral convergence. The fastest nominal layer moves 160 m in 8 s. Use tiles or direct per-layer sampling when qualified against the small shared-field adapter. Record RAM, runtime, interpolation error and useful modal bandwidth.

---

## L01 · Which future regions did the array see?

For small angular separations at zenith, the incoming phase satisfies φ_l(x,t+τ) ≈ φ_l(x−v_l τ,t). Coordinates x and b are in metres in the same horizontal frame; θ is a natural-guide-star angle in radians. At time t−a a helper's pupil sample u intersects the layer at u + b_i + h_l θ_i. In main-pupil coordinates at the target time t+τ its centre is shifted by b_i + h_l(θ_i−θ_main) + v_l(a+τ). Use actual exposure times, not just the nominal frame index. For other elevations, transform each sightline and aperture into its layer plane and register projected footprints and winds before using this formula. [M03, R04, R07, R28]

**An upstream witness.** A 20 m/s eastward wind moves a layer 10 m in 500 ms. On a filled 39 m pupil, the predecessor of the centre is at x = −10 m, already inside the aperture. A future point at x = −15 m has its predecessor at −25 m, outside the main aperture. A western station at −65 m looking 4 mrad east samples −25 m at 10 km, −45 m at 5 km and −65 m at ground level. Only the 10 km layer has the intended direct path to that future point at this lead and wind. A single helper observes the line-of-sight sum of all layers. [M03, M13]

**Enclosure constraint.** ESO lists a 93 m dome and a 117 m surrounding auxiliary building. Use the corresponding concentric 46.5 and 58.5 m radii as planning proxies. The proposed 65 m radius is a synthetic exterior layout. Surveyed pads, altitude, line-of-sight clearance and available stars must be supplied to claim engineering feasibility. Also simulate an ideal, freely placed near-edge ring as a positive geometry control. For a same-star helper on the western axis, the first edge contact at 20 m/s is (65 − 19.5 − 0.25)/20 = 2.2625 s. At a 500 ms lead, a past sample at least 1.7625 s old could first reach the main edge. Temporal coherence across the entire travel time matters. [R29, R30]

**Coverage calculation.** At each layer, union the transported illuminated helper masks that contributed valid rows over released exposures (A). Let B be the transported physical main entrance pupil over the common history before lenslet rejection. Let B_valid be the subset actually sampled by valid main rows and P the future science footprint. Report the physical entrance and validity diagnostics separately. Report area(P ∩ A)/area(P), area((P ∩ A) minus B)/area(P) and area((P ∩ A) minus B)/area(P minus B). Return null if the last denominator vanishes. Publish per-layer maps, the incoming strip and full-pupil metrics. Keep union masks and estimation uncertainty distinct: SH slopes mix layers, lose piston, and can be correlated well beyond a sensed patch. [M03, M05, M10]

Even with all eight 0.5 m helper patches inside the pupil and disjoint, one instantaneous layer snapshot directly covers at most 8(0.5/39)² = 0.1315% of a filled pupil. A time history sweeps strips. A finite exposure T sweeps up to πr²+2r|v|T per helper of radius r before clipping. For eight helpers and a 1 ms exposure at 20 m/s the footprint upper bound becomes 0.1382%. Each lenslet still yields a single integrated datum. For a 10 m displacement, the new crescent relative to the current filled disk is about 32.3% of its area. These area checks verify geometry. The effect on global WFE requires a held-out forecast. [M03, R04]

---

## First Wiener experiment · ground null, upstream positive and internal control

**Ground-layer geometry null (F01).** Evaluate the original 65 m ring first under a single ground layer moving north at 10 m/s. On a 39 m filled main pupil with 0.5 m helpers, the travel required for first contact is 65−19.5−0.25 = 45.25 m. Minimum sample-to-target time is 4.525 s. The common 3 s history and 500 ms lead leave a 10.25 m gap even for an aligned station. All five leads therefore have zero direct ground-layer coverage. Steering has no effect at this layer. Require measured zero within grid tolerance and keep the run even if covariance-based skill increases. The two-layer L01 assigns that layer 65% of vertically integrated turbulence, not 65% of forecast error.

**Known-positive upstream geometry.** In the ideal single-ground-layer scene move eight 0.5 m stations to the 20.2 m near-edge geometry, with a 36° sector centred on the southern/upwind axis. A station centred exactly south makes first contact after 45 ms. An even-count sector straddles its axis, so use the actual resolved centres for every contact and area calculation. Separate concentration from radius using a uniform ring at the same radius and a wider fixed sector. A separate compact tilt injection at resolved station ring/3 returned +100 nm/m east and zero north. All main, internal and 65 m null histories returned zero for that perturbation. Its centre entered the pupil 70.07 ms later and its two signed OPD samples were −10 and +10 nm at 500 ms. Reversing transport missed the pupil. [Executed tracer](../reviews/evidence/v4-tracer.json) Use a compact translating perturbation in the verified incoming region, outside all main-history footprints. Check that it reaches the forecast aperture at the calculated issue/target times, and that the affected helper measurements lead the main observation.

**Photon-matched internal control (F02).** Place the same inventory in a virtual ring of radius 18.5 m on the same sector angles, fully inside the 19.5 m main radius. Use the same guide for the ground mechanism test. For L01 use an 18.5 m common-guide internal comparator and a radius × pointing factorial with the 65 m ring, using both the common guide and 4 mrad radial offsets. Label each factor cell by its actual per-layer footprint. At 10 km the shear is 40 m. Internal helper centres for complete footprints at both layers could be at most 2(19.5−0.25)=38.5 m apart. A single 4 mrad helper cannot satisfy both internal constraints. Fit and report the placement effect, guide effect and their interaction. A multilayer steered-versus-internal comparison includes different tomographic information. Match helper photon budget in expected detected source electrons per station and time interval, lenslet geometry, exposures, row noise law, throughput convention, main stream and issue times. Log realized counts and active rows. Shared exogenous variates may couple noise across paired arms while preserving each arm's marginal detector law. Model missing guide or detector data explicitly in operational comparisons. Virtual pads are diagnostic controls independent of the real site exclusions.

**Upper-layer witness and horizon.** In the specified L01 two-layer scene the high-layer west station at −65 m with a 4 mrad inward offset measures near −25 m at 10 km. An eastward 20 m/s wind takes that sample to −15 m in 500 ms. Independent continuous-disk integration gives 1.046% of the full high-layer pupil in previously unseen helper coverage there, versus 0.419% with common guides. The new crescent occupies 32.286% of the pupil. These figures are geometric upper envelopes. Require positive incoming area with the released exposure history at the tested lead before making a mechanism claim. Score the other layers and the summed optical target independently. [M03, R04, R07, R46–R48] · [Independent calculations](../reviews/evidence/results-v3.json)

---

## P0 · Executable fixed-layout comparison

P0 constructs a finite, nonperiodic 2D OPD field from two tensor-product cubic B-spline lattices (2 and 5 m pitch) with independent Gaussian coefficients. The field translates north at 10 m/s. The model knows the population covariance. The slopes integrate the analytic OPD gradient over active pixels of the donor's SH lenslet masks and a 1 ms shutter. The expected per-helper count is 400 detected electrons per exposure; the Gaussian centroid standard deviation scales as the assumed spot RMS divided by the square root of that count. This intentionally simplified sensing law establishes matched budgets. The spline prior uses a fixed Cartesian knot grid. Gradient variance depends on position within a grid cell. Repeat randomized knot offsets/orientations or a stationary von Kármán prior before transferring layout rankings. The +60° arm changes the installed heading while propagation and covariance retain the correct wind. The finite-dimensional spline covariance, spot model and sparse 4-exposure history do not establish the full atmospheric spectrum, photon throughput, DM-controllable bandwidth or a closed-loop optical result. [M05, M09, R12, R17, R20, R55]

The P0 fixture compares eight 0.5 m helpers at 65 m (ground geometry null), at 18.5 m inside the synthetic aperture, at 20.2 m on a uniform ring or in a 36°/110° sector, and in two four-node sectors at 20.2 and 23.6 m. It also varies sector radius and reference azimuth separately. Each augmented arm receives 12,800 expected helper electrons per issue (8 × 4 × 400). An independent atmosphere coefficient draw and noise draws define one test episode. The main-only and augmented predictions use identical main measurements and truth for 256 independent episodes. Population Wiener filters use model moments and require no fitted train/test split. Pointwise paired bootstrap intervals describe errors in this fixture. P0 uses complete synchronous batches, one packet as the row-design witness for each exposure across independent episodes, and an explicit fixed latent domain. Irregular clocks and dropout are qualified at the packet interface only. Unsupported physical optics or heterogeneous clocks in a pilot profile are rejected. The confirmatory L01 horizon and mechanism rules require the additional tests below. [Pilot configuration](../experiments/fixed_sector_pilot.json) · [Numerical results](../experiments/fixed_sector_results.json)

At 500 ms whole/incoming OPD RMSE was 44.26/78.07 nm for the main-only predictor, 43.38/76.96 nm for the internal control, and 41.45/69.85 nm for the narrow upwind sector. The regional P0 numbers use the filled-aperture entrance crescent U_l. The main WFS used 52 retained lenslets, covering 3,127 of the 3,209 sampled pupil points. The additional valid-lenslet diagnostic V_l has a different denominator. The narrow sector had 8.69% lower whole-pupil and 17.61% lower incoming-region MSE than the internal control at this sampled lead. At 10 ms, narrow versus uniform has 12.06% lower MSE on U_l but 2.55% higher MSE on V_l in the independent quadrature replay. At 500 ms narrow beats internal on both masks. [Independent mask and risk checks](../reviews/evidence/v4-population-risk.json)

Panel geometry uses a synthetic, unobstructed site for the optical predictions. A real exterior site and a virtual in-pupil control serve different purposes. [Layout and diagnostic plots](figures/fixed-sector-pilot.png)

---

## P0 · Incoming-signal intervention, executed

The fixed narrow-sector control reuses the original P0 donor geometry, background prior, four shutter windows, 12,800 expected helper electrons per issue and per-detector random streams. Each of 1,024 new episodes uses the same injected truth and detector draws in the main-only, helper-blind and helper-visible arms. The full response adds the actual averaged gradients of eight compact east/north tilt patches to the background on the same helper rows. The blind arm suppresses only those gradients. Each arm receives a separately matched population Wiener filter. The unmodified main WFS sees zero injection over its available history. The main calibration and control loop are untouched by this offline test. [Frozen intervention protocol](../experiments/p0_inflow_protocol.json) · [Observation operators](../experiments/p0_inflow_model.py)

At 500 ms the paired summed-OPD reduction, defined as blind MSE minus visible MSE, was −34.64 nm² over the whole pupil, −197.72 nm² over physical entry and −183.53 nm² over the valid-main sampling gap. Every simultaneous 95% upper bound over the 15 registered contrasts was negative. The injected-only MSE decreased by 79.61% at 500 ms. For physical entry, exact posterior risk accounting gives +6.99 nm² recovered injected variance, −197.31 nm² from reduced background precision and +0.95 nm² from the residual cross term. This test identifies a negative net contribution for this compact injected population. The broader natural-turbulence mechanism and closed-loop evidence gates remain open. [Full report and confidence bounds](p0-inflow-intervention.md) · [Machine-readable results](../experiments/p0_inflow_results.json)

## Scoring new turbulence separately from the whole pupil

For each layer l and issue/lead, intersect the main science rays with that layer at the future time. In these future coordinates let P_l be the target footprint and B_l the union of transported **physical main apertures** at the registered exposure times (before invalid-row or lenslet cuts). The incoming region U_l = P_l minus B_l is shared by every arm, including arms that see none of it. Also form V_l = P_l minus B_valid,l using the transported physical support of actually retained main lenslets. V_l includes U_l plus internal sensing gaps. Report the area, conditional risk and hit fraction on V_l separately. A reduced main lenslet mask can change the layout ranking on V_l. Map both regions back into science-pupil pixels along the registered science rays. Report the helper-seen subset A_l ∩ U_l as a coverage diagnostic with its own denominator. Fix pupil quadrature, masks, timestamps and truth independently of the layout.

On the registered pupil and basis compute e = Q(x̂−x), in OPD metres, after using the same pupil-wide piston convention for truth and prediction. For a given region M, r = Σ[w_u 1_M e(u)²] / Σ[w_u 1_M]. Use r over P and independently over each U_l. Keep the main-pupil piston reference for both scores, retaining regional offsets. Under multilayer mixing e is the error of the **summed science target** over pixels tagged by layer l's incoming geometry. A separately labelled single-layer oracle can score reconstructed layer phase; slope telemetry alone does not expose the layer truth. Overlapping per-layer masks do not yield additive variance fractions. For P0 the reconstructed sampled spline OPD substitutes for Qx and carries its own target label.

Compute means over eligible origins within each independent episode, then average episode values and take square roots to give nm RMSE. For an empty incoming mask return null for the regional score, record the count and use the same eligibility across arms. Whole-pupil scores retain the full timeline. Report the region area and episode count alongside each curve. For each mask and lead provide signed RMSE differences, signed ΔR and 1−R_aug/R_main, confidence bounds and effective sensor counts. Equal photons constrain the comparison among augmented arms; S2 has zero helper photons by construction. [M08–M11, R09, R12–R15]

**Attribution test.** Whole-pupil piston and modal projection couple errors across pixels. Positive regional skill plus a transported tracer identifies a layout with useful measurements and a direct path. To quantify the signal specific to incoming material, use a simulation-only intervention at the same geometry. Add an independently drawn, zero-mean compact perturbation to the incoming layer, confined to U_l at the target and missed by the main history. Replay identical background, guide, paths, photons and noise. In one helper likelihood include the physical perturbation, in the other zero only its response (or replace it with a statistically identical independent draw). Keep target truth identical. Recompute under the corresponding likelihood, freeze the perturbation ensemble and report paired contrast and a zero-amplitude null. Vary location, bandwidth and strength. The contrast identifies the contribution for the injected population; attributing naturally occurring broadband variance requires a qualified conditional layer decomposition, preserving its spatial covariance. [R04, R12, R47, R48]

**Registered mechanism decision.** For the positive single-layer case preselect the narrow upstream sector versus internal matched sector at 500 ms; for the L01 upper-layer comparison use its steered upstream witness versus the common-guide internal cell and report the paired factorial contrasts. Positive direct geometry, the signed tracer and the same-geometry intervention above are prerequisites for transport-specific attribution. Require a simultaneous positive lower bound for the preregistered paired risk reduction from the incoming-component intervention at the claimed region and lead. Include that contrast in the joint family across leads, arms and regions. Without this result label positive contrasts as layout effects. Require a simultaneous lower confidence bound above zero for R_internal(U_l)−R_upwind(U_l), and for gain over S2 on U_l. The ground-null case must reproduce zero geometric overlap; it may gain through denoising or correlations. For a claim of whole-pupil advantage attributable to placement, additionally require positive lower bounds for both R_internal(P)−R_upwind(P) and R_S2(P)−R_upwind(P). Report regional-only gains as regional. To attribute an extended horizon to upstream sensing, pass the joint horizon rule and the mechanism contrast at the extending lead on the region corresponding to the claim. Duplicate-channel, matched in-pupil, shuffled independent-episode and wind-rotation controls retain the same budgets, clocks, bands and estimator. [M10, M11, R04, R12, R47]

**Inference (F04).** L01 starts with 128 training, 64 validation and 128 independent test screens per fixed wind/sky/site scenario. Before unblinding, simulate the complete paired decision pipeline on independent planning draws at boundary-null and alternative settings. Use a 0.05 fractional variance change relative to S2 as the design alternative for the registered primary contrast; require at least 80% power and nominal 5% familywise false claims within Monte Carlo uncertainty. Log Monte Carlo uncertainty, seeds, learning curves and effective sample size. If the planning study is underpowered, increase episode counts through a new dated preregistration before opening test data. Joint resampling covers all arms, masks and five leads in the prespecified family; scanning layouts on confirmation data requires a separate multiplicity family or new confirmation set. For night/field populations, resample independent nights/fields and preserve within-cluster dependence. Conditional fixed-scene intervals do not describe site-wide variability. [R14, R15]

---

## L01 · Comparators, outputs and decisions

| System | Observation and forecast path | What the comparison measures |
| --- | --- | --- |
| S1 | Native main residual feedback, main DM and its main-WFS interaction matrix. | Closed-loop reference. It has no independent future-OPD output. Add persistence as a named forecast diagnostic if desired. |
| S2 | Main WFS history, matched Wiener/LMMSE and still-active main feedback in P4. | How far telemetry from the main aperture can predict on its own. Fit the regularizer on independent validation episodes. |
| S3 | Same main history plus helper slopes, with layer reconstruction/advection and physics-informed or empirical Wiener/LMMSE. | Fix a matched linear family with helper channels toggled for the data-only contrast. Report explicit advection and empirical predictor as separate sub-runs; match wind knowledge in S2/S3. |
| S4 | Same available inputs as S3, CNN/ConvLSTM forecast and the same P4 fusion contract. | Increment over S3 after the physical/linear baseline. Tune on validation and evaluate on held-out episodes, with inference/queue latency measured. |

**Conditional information.** For each lead, report R_S2 and R_S3, the paired RMSE difference in nm, and 1 − R_S3/R_S2 in the same main controllable basis. M10 gives the population linear innovation-covariance trace. This is additional linearly predictable variance, with no assumption of Gaussian mutual information in bits. Score all illuminated science-pupil modes in the configured band; report fitting loss, spatial error maps, and new-strip vs previously seen-region diagnostics. Pair mismatched-episode, crosswind/downwind, co-located, no-noise and common-star controls to distinguish sampling of incoming patches from noise averaging or improved layer separation.

**Useful horizon.** Use the common training-mean target as a frozen no-telemetry reference. Define skill_j(τ) = 1 − R_j(τ)/R_ref(τ). Preregister a proposed 0.05 minimum skill. Resample paired independent test episode IDs, keeping all leads and arms together. For S2/S3 use simultaneous one-sided 95% lower bands across both arms and all five leads, using a paired maximum-deviation bootstrap on dimensionless statistics. Normalize each MSE contrast by its corresponding frozen positive reference risk or use a prespecified studentized maximum; compare like units within the maximum. Compute it over the whole preregistered family using common episode draws. Apply simultaneous two-sided bands for extension and mechanism decisions as specified below. The usable horizon is the longest contiguous prefix of tested leads whose lower bounds exceed 0.05; return 0 if the prefix is empty, flag a pass through 500 ms as right-censored. Report h_S3 − h_S2 on this grid, isolated passing leads and the paired incremental-gain curve with its own simultaneous bounds. If a reference denominator is zero, label that lead undefined. A difference of demonstrated prefixes is descriptive. Skill above threshold can arise from co-located denoising; the spatial-mechanism decision above determines whether an attributable upstream result may be reported. To claim a resolved extension, use joint two-sided simultaneous bands for skills and paired S3–S2 differences: require a passing S3 prefix, a positive incremental lower bound at the extending lead, and an S2 upper bound below the threshold at an earlier or equal lead within that prefix. Otherwise label the extension unresolved. [M10, M11, R14, R15]

**Release evidence.** P1 releases independent geometry and coverage checks. P2 releases paired information/RMSE and horizon curves versus layout, wind and altitude. P3 repeats with imperfect models and reports skill degradation, including negative gains. P4 releases residual WFE, servo-lag contribution, modal temporal PSD, Strehl, halo, stability and measured latency for paired controllers. P2 admits forecast scores for S2–S4; the four actual feedback/control runs belong to P4. Record censored bounds, failed regimes and null results as research outputs.

---

## Components and replaceable boundaries

The open-loop data flow is U01 → U02 → U03 → U04 → U06 → U07 → U08. In parallel, U03 supplies independently timed truth to U05 → U06. U09 records manifests and results. U10–U13 extend the same interfaces to inferred layers, advection, timed control and optical metrics. The fit process can read truth labels only for authorized splits. At prediction time its sole data input is the causal feature record.

| Module | Owner and proposed path | Contract and substitution point |
| --- | --- | --- |
| U01 | New · config/ and src/dpao/config | Resolve typed SI configuration, scenario, seeds, layout, clocks, mask and calibration IDs. Reject incompatible units, shapes and row identities before a run. |
| U02 | Donor adapter · src/dpao/atmosphere | Build once per realization. Evaluate a shared directional field at physical times. A backend supplies metres, global grid, domain and validity mask. |
| U03 | New with donor geometry · src/dpao/sampling | Given a station, time and sightline, return a local OPD grid, mask and area weights. An ideal injected field uses the identical interface. |
| U04 | Donor adapter plus new exposure/noise · src/dpao/sensors | Turn local subexposures into a station measurement with row IDs, units and timing. Select geometric slopes or separately qualified image-forming WFS. |
| U05 | Donor modes/DM plus new projection · src/dpao/targets | Fit a fixed target basis to geometry once. Encode an instantaneous science-pupil OPD into a labelled coefficient vector in metres. |
| U06 | New · src/dpao/telemetry | Store the common sensor universe, timestamped truth and validities. Build history windows by release time and requested arm. Stream by episode. |
| U07 | New · src/dpao/predictors | Fit, freeze and predict. Inputs are feature blocks, target coefficients and a training policy. Dense, streamed and operator backends share this contract. |
| U08 | New · src/dpao/evaluation | Match episode and decision IDs. Score paired arms, apply controls, calculate uncertainty and export all registered cases. |
| U09 | New · src/dpao/provenance and tests/ | Record source, environment, processing identities, costs and gate evidence. Keep tiny analytic fixtures independent of the donor. |

**Implementation contract.** The run coordinator requests station and layer objects from ordered registries. Array shapes come from those objects. A change of mask, direction, unit, basis, time policy or row order creates a new schema or calibration identity. Reject incompatible checkpoints on replay. Use an installable package in the new repository and resolve tests through its public entry points.

**Proposed entry points.** qualify(donor, profile) returns a gate report. simulate(profile, split, episode) yields observations and truth. fit(dataset, arm, lead) saves a predictor with preprocessing. evaluate(paired_records, predictor_ids) produces seed-level metrics and contrasts. A single run identifier resolves all four steps.

---

## Look-ahead modules, clocks and release gates

| Module | Owner and proposed path | Contract and acceptance |
| --- | --- | --- |
| U10 | New · src/dpao/layers | Fit the causal joint layer state and wind, uncertainty, timestamp and observability mask. A separate oracle supplies true velocities and heights for P1. Registered slopes are the operational input. |
| U11 | New · src/dpao/advection | Use U10, the science footprint and the selected target time to advect and combine layers. Publish controllable modal coefficients, forecast age, basis ID and uncertainty. U07 also accepts empirical Wiener and optional ConvLSTM backends. |
| U12 | New adapter · src/dpao/control | Augment the existing main feedback path with one timed predictive increment. Consume the actual applied-command history, calibrated mapping and eligible forecast, then acknowledge the final command. |
| U13 | Donor adapter · src/dpao/science | Propagate each arm's actual residual to the focal plane and accumulate equal-flux long exposures. Persist wavelength, pupil, pixel scale, PSF normalization and halo regions. |

**Forecast store and RTC trace.** Persist observation start/end, packet availability, estimate issue/input cutoff, forecast ready time, absolute target time, DM command issue and physical application. An offline curve bars every sample released after its issue time. The RTC consumes only completed forecasts ready by its decision deadline. Its short execution delay is measured directly. A rolling state can retain earlier auxiliary evidence after newer measurements arrive. Keep original forecast vintages in shadow mode so the 500 ms prediction can be scored independently of the final refresh. Log age of the external observations contributing to each applied estimate.

| Gate | Applies to | Acceptance evidence |
| --- | --- | --- |
| G09 | P1 · U02, U03, U10, U11 | Known layer, analytic tracer: verify sign, first intersection, zero ground-layer angular shift and transported masks at all five leads. Test common-star exterior geometry and the steered 10 km witness; quantify spatial and timing error under refinement. |
| G10 | P2/P3 · U06–U11 | Enforce disjoint episodes, same released input cutoff and matched S2/S3 histories. Record a duplicate/independent-helper null, covariance conditioning, numerical refinement at the 39 m scale, simultaneous bands and all failed leads. Validate co-moving correlation versus physical age and spatial band, the registered null/positive/internal contrasts, offline fallback coverage, and measured wind errors in P3. |
| G11 | P4 · U12, U13 | Feedback-only parity, signed DM poke, zero fused increment, limits, delayed-command acknowledgement, stale prediction fallback, deadline accounting, stability and equal-flux PSF, split noise/delay attribution, fractional application-time forecast and flat-wavefront clipped/subset/modal POL tests. Pass these checks for each main calibration before attributing an optical gain. |

**Calibration identity.** Changing auxiliary geometry affects footprint and predictor calibration. Changing the main hardware geometry, wavelength configuration or measured response can require a distinct main calibration. Retain the donor's framework and the same main calibration within a four-arm comparison. Qualify any 39 m generated or measured matrix on that main pupil. The source-smoke tests on the 2 m DM are evidence only for their stated fixture.

---

## Data, sampling and clocks

| Record | Required fields and shape | Meaning |
| --- | --- | --- |
| GridSpec | grid_id, x_m[nx], y_m[ny], mask[ny,nx], weight[ny,nx] | Arrays indexed [y,x]. Position vectors, sightlines and winds use physical (x,y). Local coordinates are station-centred. Positive x is east, positive y north. |
| StationSpec | ring_id, sensor_id, origin_enu_m[3], geometry_id, pointing_id, pupil_grid_id, wfs_id, clock_id | Surveyed physical baseline from main. Station IDs persist through wind rotations and layout ablations. |
| SlopeFrame | episode_id, station_id, frame_id, start_ns, end_ns, available_ns, geometry_snapshot_id, guide_id, guide_direction_enu, row_ids[r], values[r], valid[r], unit, calibration_id, noise_id, reason_flags | Geometric rows are station-qualified (lenslet ID, x/y slope). Unit rad_wavefront_slope. Pixel rows have a distinct unit and schema. |
| TruthFrame | episode_id, target_ns, basis_id, coeff_m[q] | Instantaneous independent main-pupil sample from the shared atmosphere. Scoring truth cannot enter the feature builder. |
| Window | episode_id, issue_ns, lead_ns, arm_id, feature_ids[p], values[p], target_key | Order by declared station, physical exposure/lag ID and donor row. Bind each value to the acquisition-time geometry. Preserve release timestamps and join truth at issue + lead. |
| Prediction | episode_id, issue_ns, lead_ns, arm_id, predictor_id, basis_id, coeff_m[q] | Pair on common case, episode, time, target and basis. Persist feature and calibration identities with the predictor. |

Use integer nanoseconds for joins. Convert to SI seconds only at model boundaries. A frame can enter a window when available_ns ≤ issue_ns. Default available = exposure end; later latency, clock offsets and per-station cadences belong in ClockSpec. For heterogeneous cadences, admit only unique released frames inside the age limit. Use M21 physical-lag or timestamp-conditioned operators and conditional means; recency order alone cannot select a covariance. Never fill with a later frame. E01 uses common complete windows. In MR/SITE keep all eligible main decision times; select available helper rows, record masks and execute the main-only fallback on total helper loss.

**Resolution controls.** The phase-screen domain and spectral cutoff, shared field extent and pitch, local pupil grids, WFS lenslet pitch and mask, exposure substeps, station cadence and forecast lead are independent settings. Target order and DM actuator pitch are independent of WFS lenslet count. A new sensor count, station clock or layer count must be expressible by configuration. Declare units, pixel-centre convention, allowable support, grid transforms and sampling policy in every profile.

**2 m commissioning grid.** Endpoint-inclusive diameter with spacing 1/48 m gives 97 × 97 main and 25 × 25 auxiliary samples, eight intervals per lenslet. Use a 6 m computational pupil on 289 × 289 points for every pilot ring. Its 3 m radius contains the far outer rim at 2.50 m plus the interpolation stencil. It is a numerical window. Each real WFS sees only its own local aperture.

**Commissioning exposure and truth.** Frame k ends at k ms and integrates the preceding 1 ms. Use four uniformly weighted midpoint substeps, then add one slope-noise draw per row and exposure. Predict the instantaneous main truth at t + τ. The newest measurement's midpoint is t − 0.5 ms. Keep the intentional distinction at τ = 0, which is a current-time reconstruction diagnostic.

---

## Layer estimation and optional learned prediction

| Model | Definition and qualification | Reference |
| --- | --- | --- |
| M13 | Reconstruct layer OPD from the joint masked slope operator using the M02 prior and M03 footprints. Fit a regularized minimum-variance estimate per layer, advect by its wind, sum at the science footprint and project using M08. Infer wind from moving peaks in causal lagged slope cross-covariances when geometry resolves them. Record ambiguous layers, errors and covariance conditioning. | R04, R07, R13, R21 |
| M14 | For a layer Fourier coefficient at spatial frequency k, evolve by a = ρ exp(−2πi k·v Δt), adding an independent innovation with the same spatial spectrum scaled by sqrt(1 − ρ²). Preserve real-field symmetry. The project parameterization ρ = exp(−Δt/t_c) preserves the assigned coherence time as cadence changes. Validate spatial PSD and co-moving covariance versus lag. | R03, R21, R22, R46 |
| M15 | The optional CNN/ConvLSTM maps time-ordered station measurements, validity masks, coordinates and ages to the same future modal OPD as S3. Preserve physical gaps in the input map. Use identical targets, data availability, splits, score and noise as S3. Freeze network selection on validation episodes, reset recurrent state at episode boundaries and report measured inference latency. | R23 |
| M16 | Retain main residual feedback. Where the predictor needs incident-wave slopes, reconstruct pseudo-open-loop slopes using the matched main-WFS response to the actually applied actuator shape over the exposure. Fuse a prediction for a named actuation time with the correction the feedback loop already expects at that time. The residual-increment law in the timed-fusion section is a proposed project design. | R10, R20, R24 |
| M17 | Derive pupil RMS, residual-mode temporal PSD and time-averaged focal-plane intensity from residual OPD under the physically applied commands. Derive Strehl and halo from the image at a common wavelength and sampling. Measure total delay sensitivity, then separate atmospheric tracking, noise transfer and nonlinear interaction by paired factorial runs. | R20, R25, R26, R27 |

**Identifiability and robustness.** Ideal P1 supplies true layer heights and wind vectors to the physical oracle. In P3 compare imposed wind errors with telemetry-estimated winds, including missed, merged or wrongly associated peaks. Station measurements mix line-of-sight layers. Direction-diverse footprints and distinct velocities can help separate them. Co-pointed, co-moving layers can be indistinguishable. Simulation-layer truth belongs in oracle and diagnostics, outside deployment features. Set the S4 trigger using validation episodes. If an S3 test result triggers S4 development, evaluate S4 on fresh confirmation episodes. Report the measured effect of phase decorrelation, guide geometry, latency and spatial coverage on each usable horizon.

---

**Auxiliary pointing and tilt.** P0 assumes a stationary mount and known absolute pointing. Each helper has one lenslet yielding just two absolute slopes. Model guide-loop commands and mount motion at acquisition time, along with encoder axes, delay and angular jitter covariance. A common tilt rejection leaves zero helper rows in P0. Inject pointing motion with flat atmospheric input and compare absolute-tilt, calibrated guide-command restoration and tilt-rejected arms at matched photons in P3. The assumed 0.2 arcsec spot RMS and 400 electrons imply 10 mas centroid RMS per axis. Independent 10 mas pointing jitter would double the measurement variance in this illustrative case. [R56]

## Timed fusion with the existing main AO loop

**Main calibration owner.** At the pinned donor commit, calibration/interaction.py exposes calibrate_interaction_matrix and InteractionMatrix. control/loop.py exposes validate_closed_loop_components and run_closed_loop. control/controller.py exposes LeakyIntegratorController.update and accept_applied_commands. Source inspection found one main WFS, a command projector, a delayed feedback update, DM synthesis and acknowledgement of actual applied commands. Frame observers receive read-only telemetry. Add a project-side fusion/timing adapter and qualify feedback-only replay before using it. All S1–S4 runs for one hardware configuration retain the same main DM, main WFS calibration and actuator order. External sensors have their own calibrations and geometric registration. [R20, R24]

**Causal path (F08/F09).** For linearized main sensing, y_res = H_w(w − F_act u_act) relative to a common reference. Recover incident slopes with y_POL = y_res + G_act u_eff, where G_act = H_w F_act maps the full **applied actuator coordinates** to the calibrated active WFS rows, and u_eff is exposure-weighted applied actuation. A modal/subset interaction matrix needs a matching coordinate map; after asymmetric clipping a requested modal command can leave its calibrated span. Synthesize the actual OPD and project through the calibrated sensor, or supply a full-actuator response with measured gain and row identity. For nonlinear physical WFS use a qualified operating-point correction with a measured validity envelope or an exposure-integrated forward/iterative estimator. A centroid of a time-integrated image can differ from the centroid response to an average phase. Mask or fall back outside qualification. A pure signed correction applied on a flat atmosphere must return zero incident slope within the declared calibration/noise tolerance. [R10, R17, R20, R24]

**Application-time forecast.** Provide the same S2 and S3 model family evaluated for (last eligible input cutoff, absolute expected DM application time), including fractional lags or qualified causal interpolation. At the example 1 kHz timing, an exposure ending at 1.0 ms releases at 1.3 ms; with 0.4 ms compute and 0.3 ms DM delay it applies at 2.0 ms. The corresponding lead is 0.7 ms from release, 1.5 ms from exposure midpoint. Keep a short-lag application predictor in addition to the five shadow leads, and use only vintages released by each deadline. Log forecast target, issue, finish, actual application and science exposure. The donor's frame-k reconstruction becomes visible to its WFS in frame k+L+1 under its integer L convention. Test a fractional-delay impulse with a shutter: updates must have zero effect on prior exposures. Save original and refreshed vintages separately and ablate earlier helper evidence for a long-vintage attribution. [R12, R20, R24]

**Illustrative fusion law for validation.** At the application time, let u_base be the correction request from ordinary feedback, including prior applied commands and any pending known updates. Let c_base be the controllable OPD coefficients that this request would deliver, and c_hat the predicted incident OPD at the same time. Request u_base + β J(c_hat − c_base), where J maps the supported target subspace into bounded increment requests for the calibrated main DM. Verify mapping error and constrain stroke and slew. Keep one queue for each physical delay and one final DM application. Return the actual applied vector, including clipping, to the native controller. Validate β on separate episodes; β = 0 must reproduce native S1. A forecast equal to c_base must yield zero predictive increment. Dropouts, stale timing and failed inference revert to ordinary feedback for that tick. Test sinusoidal and step injection, saturation recovery, wind mismatch, delay jitter and sustained-loop boundedness before comparing science outputs. [M07, M08, M16]

**Science readout and delay attribution (F10).** Propagate each arm's delivered residual with the actual command trajectory and common science shutter. Integrate intensity through an exposure and accumulate an equal-flux long-exposure PSF at the registered wavelength. Report unocculted Strehl, predeclared halo annuli in λ/D, WFE and one-sided temporal PSD with declared window, sampling and units. Do not score a same-frame post-update donor diagnostic as delivered science light. Hold controller gains, sample/hold, clipping policy and fitting fixed across the latency ablation. Compare latency settings for four matched inputs: flat/noiseless zero, turbulence/noiseless, flat/noise-only and combined. Differences of delay-induced variance across these conditions identify the atmospheric component, noise transfer and their interaction by inclusion–exclusion. Report the combined change as total sensitivity. In a unit-variance white-noise-only integrator with gain 1/2, the steady variances at queue delays 0 and 1 are 1/3 and 3/5, respectively. This fixture tests that pure noise is not reported as atmospheric servo lag. P4 arms share exogenous draws and hardware, with arm-specific residuals, commands and applied science fields. [R20, R25–R27, R52]

---

Freeze the fixed science-axis long-exposure intensity, normalized to the peak of the equal-flux diffraction reference, as the delivered primary Strehl. Average intensities on registered science coordinates without per-frame recentering. Report freely located peak Strehl separately. Centre halo annuli on the science optical axis and record angular sampling. Test a constant first-Airy-zero tilt on a filled disk and time-varying jitter. A translated diffraction pattern retains peak Strehl one while the ideal on-axis value can vanish. [R20, R25]

## Physical and numerical model registry

| Model | Definition, assumptions and implementation | Reference |
| --- | --- | --- |
| M01 | OPD w is in metres. At reference wavelength λ, phase φ = 2πw/λ. Keep OPD through sampling, sensing and truth. Remove a weighted constant from each aperture where needed. | R01, R09, R20 |
| M02 | At zenith, J_l is integrated layer Cn², f_l = J_l / sum(J), and r0^(−5/3) = 0.423 (2π/λ)² sum(J). Each independent layer uses r0_l = r0 f_l^(−3/5). For k in cycles/m use phase PSD 0.0229 r0_l^(−5/3) (k·k + L0^(−2))^(−11/6) in rad² m²; the donor rounds 0.0229 to 0.023. Scale to OPD power by (λ/2π)². Apply each strength once. | R02, R03, R20 |
| M03 | Frozen flow and thin NGS layers. With local coordinate u, station centre b_i, altitude h_l, small guide angle θ_i and downwind v_l, w_i(u,t) = sum_l w_l,0(u + b_i + h_l θ_i − v_l t). Shared layers are independent of each other. Phase-only propagation at zenith omits scintillation. | R04, R06, R07, R28 |
| M04 | Rectilinear bilinear interpolation on the shared field at u + b_i, with grid order (y,x). For nonzero θ, request the donor's directional field first; it already applies h_l θ_i. Require a finite interpolation stencil at every active pixel and fail on out-of-domain samples. Mask and re-piston locally. | R07, R08, R20 |
| M05 | Uniform illumination per active lenslet. Geometric SH output is the illuminated-area mean of ∇w, then its rectangular exposure mean. For a translating sinusoid at k, the centred temporal response is sinc(T k·v), with sinc(x) = sin(πx)/(πx). For a full square lenslet of pitch d, the phase-domain (1/d)∫∇φ dA of R06/R07 converts to a mean angular OPD slope by λ/(2πd). Apply one row-specific factor per side of a covariance. Partial or weighted lenslets require the actual normalized clear-area operator. The default synthetic measurement adds independent normal noise per row and exposure. Its amplitude and independence are project assumptions. | R06, R07, R17 |
| M06 | Optional image-forming SH backend. Propagate to lenslet spot intensity, integrate expected detector electrons over subexposures, apply Poisson counting and Gaussian read noise once per read, then centroid. A measured, signed pixel-to-slope response or separate learned pixel-input profile is required. | R17, R20 |
| M07 | Linear DM, OPD-equivalent command a_j. Raw influence j is proportional to exp(−distance²/(2σ²)), σ = 0.35 actuator pitches, peak-normalized on the sampled pupil. Sum a_j F_j. The Gaussian width and normalization are donor choices. This commissioning DM models static controllability. | R10, R20 |

**Transport check.** At forecast lead τ, a measurement taken a seconds before issue time has a relative parcel-centre offset b_i + h_l(θ_i − θ_main) + v_l(τ + a). For frame j back on the pilot clock, its midpoint age is j Δt + T/2. Compute the intersection area of two disks with this offset or count a refined mask. Under +x wind a feature observed at the western aperture must move east into the main aperture. [M03, M05]

**Spectrum and support.** Retain the donor's periodic Fourier band and analytic low-frequency terms; record actual period, periodic-band cutoff, low-frequency quadrature and subharmonic depth. For every layer inspect the bounding extent of all sampled u + b_i + h_l θ_i − v_l t over the entire episode. Ensure the used extent along each axis is less than the periodic length, and compare with doubled period and expected spatial covariance. The coverage check alone cannot establish low-frequency accuracy. [R03, R20]

---

## Target, estimator and inference models

| Model | Definition and use | Reference |
| --- | --- | --- |
| M08 | Weighted piston-free, DM-projected target. The 2 m fixture uses donor real circular Zernikes through radial order seven. Project their sampled maps onto the DM span and orthonormalize with science-pupil weights. Recalibrate the basis and retained bandwidth for L01. Construction below fixes rank, signs and interpretation. | R09, R10, R11, R20 |
| M09 | Finite-history Wiener/LMMSE predictor with empirical covariances and Tikhonov regularization. Fit a separate affine map per case, arm and lead, with training-only standardization. Use a linear solve or equivalent damped least squares. | R12, R13, R16 |
| M10 | Incremental linear information. For centred main history m and external history e, u = e − C_em C_mm⁺ m. The exact population residual covariance drop from adding e is C_xu C_uu⁺ C_ux, positive semidefinite. The pseudoinverse uses a consistent supported subspace. | R13 |
| M11 | Paired modal MSE, RMS reduction and cluster bootstrap. Each independent test atmosphere is the resampling unit. Preserve all arm pairs and time dependence within an episode. Recalculate each statistic inside each draw. | R10, R14, R15 |
| M12 | Scale-up solver. With N rows of the same training-centred, standardized design Y as M09, stacked without a 1/√N covariance factor, and fitted ridge λ, a damped least-squares solver such as LSQR uses damping sqrt(Nλ). Supply products Yv and Yᵀu. Log stopping rule, residuals and measured agreement with the small dense fit. | R12, R16 |

**Target calibration (M07–M08).** Let D be the diagonal matrix of positive pupil weights summing to one, uniform over active pixels in the pilot. Cw = w − 1(1ᵀDw) removes piston. With F = C F_raw and Z = C Z_raw on active pixels, the weighted projector is P_F = F (D^(1/2) F)⁺ D^(1/2). Form B = P_F Z. Determine rank and select an independent ordered subset before QR. Scan the preset donor order, accepting a column only if it increases the supported SVD rank using one absolute threshold fixed from the full weighted B (10^(−10) times its largest singular value). Verify the selected span reproduces all B columns to tolerance; fail/recalibrate profiles with ambiguous rank or poor conditioning. Use reduced QR of the supported D^(1/2) B subset, enforce a positive diagonal, and undo the weight to obtain Q. Fix input order to the saved donor (n,m) sequence, with the two tilt columns first. Apply the relative 10^(−10) cutoff in the SVD of the weighted F and check that B has the preregistered rank under the same rule (35 for E01; freeze q after the 39 m calibration for L01). If target rank changes, version the basis before fitting. Store Q, F geometry, D, retained/rejected labels, tolerance, singular values, QR signs and per-mode raw fit residuals. On B=[b,2b,c] with independent b,c, the supported basis must retain both b and c. Verify P_Q B≈B, P_B Q≈Q, (I−P_F)Q≈0, and QᵀDQ≈I. [F11, R10, R11]

For future OPD w, target x = QᵀD Cw has units of metres. Qx reconstructs its component in the calibrated controllable subspace. Since QᵀD Q = I, its squared pupil RMS error equals sum_k (x_k − xhat_k)². Keep the sum over modes. Report all 35 coordinates for E01 and optionally the last 33 for a projected-tilt-excluded diagnostic. The optional map Q(x − xhat) shows error in this subspace. With pupil-wide piston removed, report ideal unconstrained DM fitting power ||(I−P_F)w||²_D separately from controllable power omitted by the target ||(P_F−P_Q)w||²_D. These orthogonal terms sum to the full target-truncation power. Report bounded-actuator delivered residual independently.

**Fitting (M09).** Let C_ab be the mean outer product of centred a and b over training rows. Scale each feature by its training standard deviation, subtract the target training mean, and solve (C_yy + λI) Kᵀ = C_yx. Restore the target mean after prediction. Record constant features and remove them by a frozen feature mask. For the M12 operator use exactly these means/scales and the same centred target with its restored affine intercept. Multiplying one raw sensor family by 1,000 must leave predictions unchanged (up to solver tolerance) under both the dense and matrix-free implementation. [F12, R12, R16] Estimate the covariance from the noisy observations used in deployment. Ridge is a fitted regularizer; adding the slope-noise covariance again would count it twice. Exact population monotonicity under M10 places no positivity constraint on a fitted model's held-out gain.

---

## AO Simulation reuse contract

**Pinned source.** Use the clean release/scao-off-axis-science snapshot identified in the first JSON block. Both local donor lines advertise package version 0.1.0. The other main checkout at f0f453a3 had local changes and its layered interface exposed only on-axis opd_at. Use one coherent source snapshot. Build and install a wheel from the selected commit, record its SHA-256 and verify the actual imported module path inside the new environment. Runtime code should import shwfs_ao by package name. [Pinned donor tree and package metadata](https://github.com/xhvoid/Shack-Hartmann-AO-Simulation/tree/556c3273cc5206e9759ad4b43a2f068912163da2)

Paths below are relative to src/shwfs_ao/. “Direct” means the listed producer can be called using its native contract. “Adapt” assigns the experiment extension to a new wrapper. The physical camera is optional in commissioning and qualified for realistic sensing in P3.

| Route | Donor file and public callable | How to use it and what still needs testing |
| --- | --- | --- |
| Direct · U03/U04 | core/geometry.py · build_pupil_geometry. wfs/shack_hartmann/geometry.py · build_shack_hartmann_geometry | Local grids, masks, lenslet identities and fill. Qualify axes, sample pitch, row ordering and clipping per geometry. |
| Adapt · U02/U03 | backends/native/layered_atmosphere.py · FrozenFlowLayer, LayeredFrozenFlowAtmosphereConfig, LayeredFrozenFlowAtmosphere.directional_opd_at | Construct one shared wide field for each realization. Query once per time and distinct guide direction, then crop all station footprints. The callable accepts time and guide angle on a fixed grid. Baselines and heterogeneous local grids belong in U03. |
| Direct + adapt · U04 | wfs/shack_hartmann/geometric.py · NativeGeometricShackHartmannSensor.measure | Use the returned vector, row IDs, validity and measurement_unit. Average noiseless slope samples, then add the external noise model once. The native include_noise flag has no effect on this geometric path. |
| Direct · U02/U04 | core/random.py · NamedRandomStreams. core/wavefront.py · phase_to_opd, remove_piston | Stable random domains and unit helpers. Register per-episode and per-sensor noise domains. The native pupil piston helper is appropriate for uniform active weights. |
| Direct + adapt · U05 | backends/native/modes.py · polar_pupil_coordinates, generate_zernike_modes. backends/native/dm.py · square_grid_actuator_layout, gaussian_influence_functions, synthesize_opd | Call to build raw modes and OPD influence columns. The independent project owns weighted projection, ordered orthogonalization and calibration records. |
| Optional · U04 | wfs/shack_hartmann/physical_measurement.py · PhysicalShackHartmannSensor.measure_exposure | Native output is centroid displacement in pixels. Qualify exposure, flux, read noise, calibration, valid mask and unit conversion before substituting for radian slopes. |
| New · U01, U06–U09 | Experiment-side registry, data contract, predictor, evaluation and evidence | Implement independently. Use the paired episode schema and qualification gates in this document. The donor controller enters through U12 in P4. |

**If copying is necessary.** Vendor the selected package-relative dependency closure as a unit, with its transitive imports, build/resource aliases, tests, MIT notice, third-party DATA_LICENSES.md and required resource manifests. Record copied paths, original SHA, patch diff and fixture hashes. Run the same qualification suite as for the wheel. Copying a standalone legacy phase-screen file or an isolated method would omit parts of the verified interface.

---

## Donor evidence and release gates

**Source smoke, 12 November 2026.** The clean pinned checkout was imported under CPython 3.14.3 and NumPy 2.5.4, with native threads capped at two. The tests below were bounded source-tree calls. The new environment's installed wheel, statistical physics checks and end-to-end comparison remain pending.

| Probe | Observed on the pinned source | Consequence |
| --- | --- | --- |
| Slope sign and rows | Plane w = 2e−6 x − 3e−6 y. Main 120 valid lenslets, 240 rows; one auxiliary 9 lenslets, 18 rows. Maximum absolute slope error below 1.4e−20 rad. Geometric outputs identical for both values of include_noise. | At H = 8, p_A = 1920 and p_B = 2496. Add a separately keyed noise draw for E01. |
| Common-field crop | Seed 17, t = 2 ms, 6 m grid, 12 m smoke period. All active samples finite across main and both near and far rings. Regridded centre agreed with the aligned native crop within 2.23e−21 m. Local mean magnitudes below 1e−20 m. | Establishes a feasible single-time adapter. The proposed 24 m commissioning period and end-to-end interpolation require G03 and G07. |
| Direction and replay | Zero guide angle agreed exactly with opd_at. A 10 µrad shift at 10 km registered 0.10 m. Same atmosphere stream key replayed, changed realization keys gave different draws. | Verify translation sign independently and replay determinism after packaging. |
| DM and modes | 113 actuators, 35 nonpiston modes, first IDs Z1_+1 and Z1_-1. A 1 nm OPD-equivalent command peaked at 1 nm. Raw piston-free Zernike relative fit residuals were 29.6–62.5%, about 30.1% for either tilt. Projected rank was 35. | Publish individual raw fitting losses. Score prediction in the projected basis. The large residuals make a raw 35-mode “DM-controllable” target misleading. |
| Physical WFS | A calibrated 3 × 3 fixture with two subexposure inputs returned 18 valid pixel rows in deterministic and noisy calls. | This exercises the camera interface. No angular calibration, photon-budget equivalence or forecast gain was established. |

### Required qualification record

For every reused callable record package SHA, wheel hash, importing environment, symbol, input arguments, units, shape, row IDs, mask, expected output, actual output, tolerance, fixture hash, reviewer and status. Allowed statuses are pending, passed, failed and skipped_optional. A smoke observation is evidence attached to a gate. Promotion to passed requires the declared check in the independent installation. Upgrading the donor, grid, sampling rule or optical backend invalidates dependent calibrations and gates.

**First acceptance fixture.** Use one installed donor, one tilted plane, one translating sinusoid, two sensor geometries and one fixed-seed atmospheric episode. Persist its expected telemetry and target identifiers. Repeat through the default entry point after changing import location and after toggling auxiliary order. Record the failing quantity for each failed gate and rerun after correction.

---

## Commissioning fixture · 2 m pupil

~~~json
{
  "kind": "pilot_config", "id": "pilot_v1", "scope": "commissioning",
  "main": {"id": "M", "diameter_m": 2.0, "lenslets_across": 12},
  "aux": {"ids": ["W","E","N","S"], "diameter_m": 0.5, "lenslets_across": 3},
  "unit_vector_xy_in_aux_id_order": [[-1,0],[1,0],[0,1],[0,-1]],
  "gap_m": {"near": 0.03, "mid": 0.25, "far": 1.0},
  "pupil": "circular_unobscured", "min_fill_fraction": 0.35,
  "all_guide_directions_rad": [0,0], "zenith_angle_rad": 0,
  "r0_m_at_500nm": 0.13, "outer_scale_m": 25, "inner_scale": "none",
  "single_layer": [{"fraction": 1, "h_m": 0, "wind_mps": [15,0]}],
  "two_layers": [
    {"fraction": 0.65, "h_m": 0, "wind_mps": [10,0]},
    {"fraction": 0.35, "h_m": 10000, "wind_mps": [0,25]}
  ],
  "shared_diameter_m": 6, "grid_intervals_per_m": 48,
  "screen_period_rule": "pupil_diameter", "screen_period_factor": 4,
  "cadence_ms": 1, "exposure_ms": 1, "midpoint_samples": 4, "release_lag_ms": 0,
  "atmosphere_root_seed": 172903, "noise_root_seed": 172904,
  "history_frames": 8, "history_sensitivity_frames": [4,16],
  "noise_sigma_fraction_of_training_axis_rms": 0.1,
  "dm_actuators_across": 13, "dm_width_in_pitches": 0.35,
  "max_zernike_radial_order": 7, "projected_modes": 35, "relative_svd_cut": 1e-10,
  "train_val_test_episodes": [128,32,32], "duration_ms": 128,
  "common_integer_issue_ms_inclusive": [16,108],
  "ridge_grid_after_standardization": [0.0001,0.001,0.01,0.1,1],
  "bootstrap_draws": 10000, "bootstrap_seed": 9403,
  "cases": {
    "E01": {"layers":"two_layers","ring":"near","lead_ms":[2],"noise":"on"},
    "E02": {"layers":"single_layer","rings":["near","mid","far"],
            "lead_ms":[0,1,2,4,8,20],"noise":["off","on"]},
    "E03": {"layers":"two_layers","lead_ms_by_ring":{"near":[1,4],"mid":[1,2,4]}},
    "E04": {"parent":"E01","history_frames":[4,16],"null_at_history_frames":8},
    "E05": {"parent":"E01","wind_rotation_deg":30,"fit_policy":"frozen_E01"},
    "E06": {"parent":"E01","internal_radius_m":0.72,"optional":true}
  }
}
~~~

**Where to put the telescopes.** The centre distance is b = (D + d)/2 + g. The three rings have b = 1.28, 1.50 and 2.25 m. At 15 m/s, an instantaneous parcel at the upwind auxiliary's near edge first touches the main pupil after 2.0, 16.7 and 66.7 ms. These are edge-to-edge travel times for collinear disks. A 2 ms exposure-end forecast has a distribution of parcel ages, and the older history can already contain useful information. Plot the per-layer shifted disk overlap against lead and history age. Correlation also exists outside overlap. The 3 cm gap is an idealized close-packing case. [M03, M05]

**Interpret the heights correctly.** Both sensors sight the same star at zenith, so a 10 km layer has the same relative station displacement as a ground layer. What distinguishes the two layers here is their wind direction, speed and strength. With the commissioning winds, W previews the ground layer and S the fast high layer. For a guide-star diversity extension, declare each direction and use its actual height-dependent footprint. [M02, M03]

---

## Commissioning cases · E01–E06

| Experiment | Atmosphere, layout and lead | Paired comparison or readout |
| --- | --- | --- |
| E01 | Two layers, near ring, noisy, 2 ms, H = 8 | Local 2 ms regression fixture. A = M. B = M + W + E + N + S. Same realized main telemetry, truth, history, timestamps and test episodes. |
| E02 | Single +x layer, each of the three rings; 0, 1, 2, 4, 8 and 20 ms | Compare A with A+W, A+E, A+N and A+all. Show noiseless and noisy cases. E probes downstream information, N crosswind. |
| E03 | Two layers, near and mid rings, 1 and 4 ms; mid ring at 2 ms | Compare A and B with E01's estimator protocol. Show interval and signed gains for every setting. |
| E04 | E01 geometry and leads fixed at 2 ms | Refit with H = 4 and H = 16 in both arms. Run a mismatched external-episode control and a duplicate-channel analytic check. |
| E05 | E01 with both wind vectors rotated +30° in physical (x,y) | Apply the original E01 preprocessing, weights and predictor to new telemetry for the paired test seeds. Report shift from nominal, including losses. |
| E06 | Optional two-layer 2 ms mechanism control, matched to E01 | Move the four virtual auxiliaries inside the main footprint, on cardinal axes at 0.72 m radius. Keep diameter, lenslets, independent noise, history and row count fixed. Compare M + internal subpupils with M + external subpupils to measure sensitivity to placement at matched channel count. |

**Fair comparison.** Generate the union of enabled sensors on one realization. Slice A from that recording. Key each noise draw independently of station enumeration. Both arms retain the same main features; the main-only model receives the full same-length history and its own validated regularization. Keep target, noise level, input availability, target origins and basis identical. At any given case and lead, refit both arms except the explicitly frozen E05. Reuse nominal E01 test seed identities and station noise keys for its rotated E05 counterpart. Cache A across layouts only after equality of the main stream and labels is verified.

**Splits and leakage.** Derive independent episode seeds from the recorded root and (experiment family, split, episode, domain). Share the parent family in paired cases. Reserve a separate pool for independent external controls. Each 128 ms episode has 128 exposures, with the first ending at 1 ms. Use all 93 integer decision times from 16 to 108 ms inclusive in the pilot, common to H up to 16 and leads up to 20 ms. No window crosses an episode. The choices give 11,904 nominal training origins; adjacent windows are correlated. Fit preprocessing only on training episodes; select ridge by validation mean episode MSE. On ties choose the larger ridge. Freeze before test. Publish learning curves by nested training-episode count. If an optimum hits a grid boundary, revise using validation, version the grid and freeze before opening test results.

**Noise and controls.** Estimate one clean slope RMS per axis from fully illuminated main lenslets across the E01 training episodes; fix that calibration for all stations, splits and cases with the pilot pitch. Add independent zero-mean Gaussian draws at that RMS times 0.1. Save the two σ values in radians. All active rows of an axis share its noise level, including partially illuminated rows. A photon-budget comparison needs the image-forming backend. Noiseless runs and matched timing distinguish geometry from extra independent measurements. In the null control, pair the entire external history with an independent atmospheric episode from the same split and case; refit and evaluate under that rule. Preallocate distinct one-to-one external episode keys in each split. Keep temporal coherence within each external history.

**Interpretation.** E06 compares two placements at equal sensor count; its difference can include both spatial coverage and correlations with the main WFS. Freeze E01 as the short-lead reference before test. E02–E05 diagnose directionality, timing, finite training and wind robustness. Compare auxiliary azimuths, mismatched histories and noise-free performance before attributing a reduction to upstream preview. An operating-point result applies to this sensor quality, horizon and projected target.

---

## Component and commissioning acceptance

Tolerances below are proposed initial acceptance criteria. Freeze them with the resolved profile before the relevant comparison. Apply deterministic tolerances to analytic fixtures and ensemble tolerances to independent realizations. A statistical result compatible with zero remains reportable.

| Gate | Applies to | Required check and acceptance |
| --- | --- | --- |
| G01 | U01–U05, U09 | Build from the pinned source in a clean environment; import all selected public symbols, verify resource loads, run relevant donor tests plus independent adapter fixtures, save versions and wheel hash. |
| G02 | U03, U04, M01, M05 | Inject a signed plane and constant piston. Recover the two slopes on all declared valid rows within 1e−12 rad absolute. Test unequal pitches/partial illumination and compare angular analytic cross-covariance against a direct ensemble after per-row unit conversion. Reorder stations and verify bitwise equality of the shared main stream. |
| G03 | U02, U03, M02–M04 | Verify a moving sinusoid and two physically offset pupils against direct evaluation, both axes and both signs. Zero-angle equality and finite active stencils are mandatory. Check subpixel offsets against predicted linear-interpolation error and convergence at half pitch. |
| G04 | U04, U06, M05, M06 | Match analytic exposure attenuation and midpoint phase on a translating sinusoid to within 1% of input amplitude for the qualified low-frequency band. Select fixtures with abs(T k·v) ≤ 0.25. Reject any window with a future release. For M06 also test flux, read-noise variance, slope gain/sign and validity using held-out tilts if that optional backend is selected. |
| G05 | U05, M07, M08 | Recover piston invariance, positive QR convention, 35 retained directions on the 2 m fixture and a 1 nm OPD actuator check. Require max absolute QᵀD Q − I entry below 1e−10 and injected basis coefficient relative error below 1e−9. Verify F11 rank loss, projector identities and the two independent fitting floors. Save raw mode fit residuals. |
| G06 | U06–U08, M09–M11 | Analytic scalar fixture: Var(x) = 1, m = x + n1 and e = x + n2 with mutually independent unit-variance x, n1, n2. Exact population MSE_A = 1/2 and MSE_B = 1/3, giving a relative reduction of 1/3. Exact duplicated inputs add zero under the unregularized pseudoinverse. Match analytic MSE within 1e−10. Check cross-split episode keys are disjoint. |
| G07 | U02–U05, M02–M05 | Double period, grid resolution and exposure samples in separate scans. Compare ensemble phase structure function to the finite-L0 spectral integral at preselected baselines (1/6, 0.5, 1 and 2 m). Suggested tolerance 10% per bin after resolving Monte Carlo uncertainty. |
| G08 | U06–U09, M09–M12 | Replay paired A/B timing, feature and basis IDs from the stored episode. Compare candidate solver on identical pilot measurements to the dense reference: proposed relative RMS prediction difference ≤ 1e−4. Verify null controls, paired confidence intervals and resource preflight. |

**Sampling decision for G07.** Reuse the same physical periodic length and band for the 1/48 → 1/96 m pitch scan, with matched Fourier coefficients and low-frequency draws. The donor offers band_draw_reference_screen_size and band_limit_screen_size. Evaluate extra high frequencies in a separate run. At 3 cm gap the baseline clearance spans only 1.44 coarse samples. Recheck the most sensitive close-ring cases. Compare four versus eight subexposures on identical paths. When period changes the frequency lattice changes, so compare ensembles and their uncertainties. Use Dφ(r) = 2 ∫ PSDφ(k) [1 − cos(2πk·r)] d²k. Report the finite-band oracle and the physical finite-L0 result to distinguish discretization from truncation. [M02, M04, M05]

**Resolution of a gain.** Before test, use independent qualification episodes to compare E01 gains across accepted refinements. A proposed tolerance is a change in fractional gain ≤ 0.01 absolute (one percentage point), with the uncertainty of the change reported. If sampling variation is of the same order as the claimed gain, label the gain numerically unresolved and report the finer result or refine further. This check is separate from the confidence interval due to test atmospheres.

---

## Scaling the commissioning solver

| Profile | Fixed-pitch example | Upper-bound feature count and dense cost |
| --- | --- | --- |
| 2 m pilot | 12 main lenslets across; four 3-across auxiliary sensors | At H = 8, at most 2,880 features; one float64 Gram matrix costs 66.36 MB. Active-mask B has 2,496 features and costs 49.84 MB. |
| 8 m extension | 48 main lenslets across, same physical lenslet pitch and auxiliary apertures | At most 37,440 features; one Gram costs 11.21 GB. Forecast target rank and main DM pitch must be declared separately. |
| 39 m extension | 234 main lenslets across, same physical pitch and auxiliary apertures | At most 876,672 features; one Gram costs 6.15 TB. Use sampled physical pupils and qualify an operator or reduced basis before a full run. |

**Four-helper scaling example.** These estimates use four helpers and eight frames for every diameter. Recompute from actual active rows and lag representation for the eight-helper L01 profile. For matched cadence and two slopes per valid lenslet, p = 2H sum_i n_active,i. The upper bounds substitute full square lenslet counts before pupil masking. A dense float64 Gram costs 8p² bytes, a q-output coefficient matrix 8qp bytes. Numbers use decimal units and exclude factorization, copies and telemetry. Accumulating statistics by episode removes the need to retain all training rows in RAM while keeping the quadratic Gram cost. At larger p, use streamed Yv/Yᵀu products with M12 or a versioned, training-only reduced modal feature basis. Compression changes the prediction problem: log retained rank and skill loss on the same pilot episodes. Never assume spatially separated stations have zero cross-covariance. [M09, M12]

**Scaling an aperture.** Compute the wide-field extent from the union of all illuminated footprints plus interpolation support. Scale the phase-screen period and requalify low frequencies, high-frequency cutoff, trajectories, slopes and target calibration. Permit per-layer and per-station samplers through the existing contracts. For an optimized arbitrary-coordinate Fourier backend require same-realization parity on the small fixture. Changing the telescope obscuration, pupil weights, actuator density, q or field layout establishes a distinct physical profile. Benchmark one episode for wall time, peak resident bytes and storage before scheduling an ensemble. Partition work by independent episode; share calibrated assets and avoid storing full OPD movies by default.

**Statistics to publish.** For episode s in arm j, let r_js be the average over common origins of the sum of squared modal errors in m². Define R_j as the equally weighted average of r_js across episodes. Report RMS_j = 10⁹ sqrt(R_j) nm, delta_rms_nm = RMS_A − RMS_B, and gain_fraction = 1 − R_B/R_A when R_A > 0. Report raw R_A and R_B, the paired episode differences and the fraction with r_Bs > r_As. Resample whole matched test episode IDs with replacement, recompute each pooled statistic and take its 2.5th and 97.5th percentiles. The interval is conditional on the frozen predictors; training-set variability needs separate repeated fits. A zero denominator yields null for the ratio. [M08, M11]

**Commissioning decision.** Report E01 as a positive short-lag result only if its paired interval for delta_rms_nm lies above zero and numerical convergence is adequate. Report an interval spanning zero as inconclusive at this sample size. Report degradation if the interval lies below zero. Publish every executed secondary case (label optional cases skipped), slope SNR, mode-resolved errors, projected tilt-excluded score, per-layer coverage versus history age, learning curves and mismatch-control results.

**Replay deliverables for the future repo.** Persist a resolved configuration and calibration manifest, split/seed inventory, gate report, immutable chunked sensor/target episodes, trained preprocessing and weights, per-episode metrics and summary intervals. Include physical units, timings, resource use and hashes for package, code, data, masks and basis. A resumed run must reuse only complete, identity-matched episodes; write per-episode records atomically and derive comparisons from completed paired keys.

---

## Reference register · optics and sampling

Each entry states which part of the design it supports. Experiment geometry, winds, sensor-quality setting and acceptance thresholds are design variables. Published performance figures from other systems are outside the proposed gain calculation.

| Reference | Source and locator | Design use |
| --- | --- | --- |
| R01 | Devaney & Thiébaut (2017), Eq. 10. [Author manuscript](https://arxiv.org/pdf/1708.08223#page=3) | Optical path versus phase conversion. |
| R02 | Tokovinin & Kornilov (2007), Table 1. [Author manuscript](https://arxiv.org/pdf/0708.0195#page=2) | Integrated turbulence strength and Fried parameter. |
| R03 | Martinez, Kolb, Tokovinin & Sarazin (2010), Eq. 2 and §§2–3. [Paper](https://arxiv.org/pdf/1003.4593) | Finite-outer-scale phase spectrum, structure function and screen-size effects. |
| R04 | Kaiser, Tonry & Luppino (2000), Eq. 35 and Figs. 15–16. [Author manuscript](https://arxiv.org/pdf/astro-ph/9912181#page=24) | Physical telescope separation, guide angle and time history in a multiple-telescope tilt estimator. |
| R05 | Cunningham et al. (2012), Proc. SPIE 8450, §§3.3–3.4. [Workshop paper](https://home.strw.leidenuniv.nl/~kenworthy/papers/2012SPIE.8450E..31C.pdf#page=4) | Helper-telescope ring proposed for upstream sensing around an ELT. |
| R06 | Correia & Teixeira (2014), §2A, Eqs. 1–3 and 7–8; §2B, Eq. 14. [Author manuscript](https://arxiv.org/pdf/1410.6055#page=5) | Frozen transport, spatial and temporal SH averaging, frequency response and additive observation noise. |
| R07 | Martin et al. (2017), Appendix A.1, author Eqs. 44 and 46. [Author manuscript](https://arxiv.org/pdf/1610.04704#page=25) | NGS layer footprints and wavefront slopes; a station translation is added in this design. |
| R08 | SciPy developers, RegularGridInterpolator, parameters and notes. [Official implementation documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.RegularGridInterpolator.html) | Linear interpolation on a rectilinear grid and bounds handling. |
| R09 | Noll (1976), Zernike polynomials and atmospheric turbulence, Eqs. 1–4 and Table I. [Paper](https://doi.org/10.1364/JOSA.66.000207) | Circular-pupil basis and normalization. Persist the donor's actual (n,m) order. |
| R10 | Alda & Boreman (1993), Eqs. 1–7. [Paper](https://doi.org/10.1364/AO.32.002431) | Influence-matrix representation, modal fitting and residual wavefront variance. |
| R11 | Å. Björck (1996), Numerical Methods for Least Squares Problems, Ch. 1. [SIAM monograph](https://doi.org/10.1137/1.9781611971484.ch1) | Least-squares projection and orthogonalization; using sampled pupil weights is the project construction. |

---

## Reference register · estimation and implementation

| Reference | Source and locator | Design use |
| --- | --- | --- |
| R12 | Guyon & Males (2017), Adaptive Optics Predictive Control with Empirical Orthogonal Functions, §§2.1–2.5. [Author manuscript](https://arxiv.org/pdf/1707.00570) | Causal finite-history AO prediction and regularized regression. |
| R13 | A. El Gamal, Stanford EE278, Lecture 4, pp. 4–15 to 4–21. [Projection and innovations notes](https://isl.stanford.edu/~abbas/ee278/lect04.pdf) | Orthogonality principle, sequential linear projections and population innovation identity. |
| R14 | Efron (1979), Bootstrap methods: another look at the jackknife. [Paper](https://doi.org/10.1214/aos/1176344552) | Bootstrap resampling and uncertainty for statistics computed from independent units. |
| R15 | Field & Welsh (2007), Bootstrapping clustered data. [Paper](https://doi.org/10.1111/j.1467-9868.2007.00593.x) | Cluster-level resampling; the independent cluster in this design is a paired atmospheric episode. |
| R16 | Paige & Saunders (1982), LSQR. [Authors' algorithm and publications](https://web.stanford.edu/group/SOL/software/lsqr/) | Matrix-free damped least squares with products by a design and its transpose. |
| R17 | Thomas et al. (2006), Comparison of centroid computation algorithms in a Shack–Hartmann sensor, §§2.2–2.3. [Paper](https://doi.org/10.1111/j.1365-2966.2006.10661.x) | Diffraction spot, photon statistics, read noise and centroiding in the optional physical path. |
| R18 | Baïle & Muzy (2023), Leveraging data from nearby stations to improve short-term wind speed forecasts, §4 and Figs. 8–10. [Author manuscript](https://arxiv.org/pdf/2207.14679#page=13) | Local-only and local-plus-neighbours comparison with local history retained. |
| R19 | Monk (2016), Forecasting for Control and Environmental Impacts of Wave Energy Converters, Ch. 6. [Thesis](https://pure.plymouth.ac.uk/ws/portalfiles/portal/38463978/2016monk10133684phd_edited.pdf#page=200) | Distinguishes upstream-sensor forecast benefits from downstream controller outcomes. |
| R20 | Shack-Hartmann-AO-Simulation, pinned release snapshot. Exact public callables are listed in the AO Simulation reuse contract. [Source tree](https://github.com/xhvoid/Shack-Hartmann-AO-Simulation/tree/556c3273cc5206e9759ad4b43a2f068912163da2) | Actual spectrum discretization, coordinates, optical units, sensor outputs, mask, modes and Gaussian influence-function convention. |

### Commissioning gate dependencies

~~~json
{
  "kind": "qualification_policy", "profile": "pilot_v1",
  "required_gates": ["G01","G02","G03","G04","G05","G06","G07","G08"],
  "optional_in_pilot": ["M06"],
  "commissioning_pair": {"case":"E01","arm_A":["M"],"arm_B":["M","W","E","N","S"]},
  "status_for_installed_package": "pending",
  "full_pilot_executed": false,
  "required_identity_keys": [
    "spec_version","source_sha","wheel_sha256","environment_id",
    "resolved_config_id","split_manifest_id","sampling_id","row_schema_id",
    "noise_calibration_id","basis_id","predictor_id","evaluation_id"
  ]
}
~~~

---

## Additional model references

| Reference | Source and locator | Design use |
| --- | --- | --- |
| R21 | Guesalaga et al. (2014), Cn² and wind profiler method to quantify frozen-flow decay, §§3–4. [Paper](https://arxiv.org/pdf/1402.6934) | Observed layer-specific slope correlation peaks and their decay in GeMS data. |
| R22 | Srinath et al. (2015), A computationally efficient autoregressive method for generating phase screens, Eqs. 2–3. [Paper](https://arxiv.org/pdf/1512.05424) | Stochastic Fourier innovations and frozen-flow advection. |
| R23 | Swanson et al. (2021), Closed loop predictive control of adaptive optics systems with convolutional neural networks. [Paper](https://arxiv.org/pdf/2103.06327) | CNN and ConvLSTM precedents in simulated AO. The distributed long-horizon array is a new experiment. |
| R24 | Basden et al. (2019), Efficient implementation of pseudo open-loop control for adaptive optics on Extremely Large Telescopes, Eqs. 1–2. [Paper](https://arxiv.org/pdf/1903.12124) | Main residual slopes, DM interaction matrix and fractional-delay alignment. |
| R25 | Véran et al. (1997), Estimation of the adaptive optics long-exposure point-spread function using control loop data. [Paper](https://doi.org/10.1364/JOSAA.14.003057) | Relation of the AO residual to science PSF and Strehl. Direct simulation uses the donor propagation implementation. |
| R26 | Welch (1967), The use of fast Fourier transform for the estimation of power spectra. [Paper](https://doi.org/10.1109/TAU.1967.1161901) | Averaged segmented temporal power spectra. |
| R27 | Cantalloube et al. (2020), Wind-driven halo in high-contrast images, I. [Paper](https://doi.org/10.1051/0004-6361/201937397) | Servo-lag and the directional halo seen with SPHERE. Noncoronagraphic simulated halo and instrumental contrast require distinct labels. |
| R28 | G. I. Taylor (1938), The spectrum of turbulence. [Original paper](https://www.ams.jhu.edu/~eyink/Turbulence/classics/Taylor38b.pdf) | Advection of a turbulence pattern over times when its intrinsic evolution is small. |
| R29 | European Southern Observatory, ELT Dome technical specifications. [Enclosure and surrounding building](https://elt.eso.org/telescope/dome/) | Mechanical scale for synthetic exterior arrays, including the 93 m enclosure and 117 m auxiliary building. |
| R30 | European Southern Observatory, ELT facts. [Telescope dimensions](https://elt.eso.org/about/facts/) | Nominal 39 m primary aperture. Actual illuminated pupil and installable sites require a more detailed model. |

---

## Enclosure and dome-seeing references

Each entry lists the evidence type and scope. See the [annotated literature index](../research/array-site-literature-index.md) for the full thematic reading.

| Reference | Source and evidence type | Design use and evidence limit |
| --- | --- | --- |
| R31 | EnginSoft, ELT wind-screening study, contractor CFD and wind-tunnel comparison. [Project report](https://www.enginsoft.com/expertise/cfd-analysis-for-large-telescope-in-chile.html) | A porous model represented the windscreen. Changing incidence and telescope elevation changed the simulated flow. The reported validation concerns aerodynamic wind screening. External optical-path covariance at candidate helper pads is a separate measurement. |
| R32 | Lai, Withington, Laugier & Chun (2019), AIR FLOW, site measurements. [Paper](https://doi.org/10.1093/mnras/stz396) | A small interferometric cell measured the local 2D phase structure function inside the CFHT dome and UH 2.2 m telescope tube. CFHT vent configurations changed the measured turbulence; UH tube measurements included slow, large refractive fluctuations. A cell samples a small volume. Converting that observation to WFS slopes needs the actual beam path. |
| R33 | Osborn & Alaluf (2023), line-of-sight optical Dome Turbulence Monitor, simulation and site demonstration. [Paper, Figs. 4–8](https://doi.org/10.1093/mnras/stad2428) | An 18 cm telescope boresighted with the ESA Optical Ground Station in Tenerife sampled single-star scintillation. Temporal covariance distinguished a moving high layer from a near-stationary peak attributed to enclosed turbulence. The four-hour example shows the evolution of one monitored path. An advecting external wake can have a different covariance signature. |
| R34 | Pan Nian & Ma Wen-Li (2015), 4 m Chinese Large Telescope retractable enclosure, CFD and wind-tunnel testing. [Article](https://doi.org/10.1364/OE.23.025376) · [Authors’ abstract](https://pubmed.ncbi.nlm.nih.gov/26480059/) | The study propagated CFD-derived refractive-index fluctuations using phase screens. A 1:120 wind-tunnel model checked the airflow calculation. The reported seeing below 0.13 arcsec for winds below 5 m/s was an optical estimate for the modeled CLT design. |
| R35 | Marangola, Urbach & Stubbs (2025), multi-beam optical seeing sensor, prototype data. [Paper](https://doi.org/10.1142/S2251171725500059) · [Authors’ full text, §§3–5](https://arxiv.org/html/2508.00678v1) | Four strobed beams sampled local differential motion on the Rubin 1.2 m AuxTel optical path. Its vertical component continued to grow with beam separation in the example. Their 1.4 arcsec lower bound uses 1,000 closed-dome images in Fig. 8 and includes dome and mirror-path contributions. The open-dome sequence is a separate condition. It does not calibrate exterior helper paths. |

---

## Reconstruction, budgets and fault-detection references

Each entry lists the evidence type and scope. See the [annotated literature index](../research/array-site-literature-index.md) for the full thematic reading.

| Reference | Source and evidence type | Design use and evidence limit |
| --- | --- | --- |
| R36 | Clare, Le Louarn & Béchet (2010), noise-weighted reconstruction, end-to-end AO simulation. [Paper](https://doi.org/10.1364/AO.49.000G27) | In laser tomography, elongated spots had unequal and correlated x/y slope errors. Including them in a MAP reconstructor improved simulated performance. This motivates testing the measured covariance of available rows. External wake covariance must be obtained separately. |
| R37 | Joshi & Boyd (2009), sensor subset selection, mathematical model. [Authors’ paper and examples](https://web.stanford.edu/~boyd/papers/sensor_selection.html) | A fixed-cardinality design selects k observations from candidate locations and can compare a relaxed objective bound with a discrete solution. Use equal installed counts to test one versus several rings. Atmospheric forecast error and budget constraints must be defined for this project. |
| R38 | Liu et al. (2016), selection with correlated measurement noise, theory and simulation. [Author manuscript](https://arxiv.org/abs/1508.03690) | Measurement selection changes the effective information when noise errors are correlated. A common wake can correlate slopes across nodes. Compare empirical predictive error for each allowed subset, including main-only. |
| R39 | ESO, ELT imaging exposure-time calculator, signal-to-noise definitions. [Count-model documentation](https://etimecal.hq.eso.org/observing/etc/doc/elt/etc_img_model.pdf) | The radiometric model specifies photon-collecting area, source flux, efficiency and exposure when calculating electrons. Use the WFS bandpass, throughput and detector response for each helper. An imaging aperture or a historical ETC preset does not calibrate a WFS. |
| R40 | Caliskan & Hacizade (2014), fault detection and isolation, dynamic UAV simulation. [Paper](https://skoge.folk.ntnu.no/prost/proceedings/ifac2014/media/files/1013.pdf) | Normalized Kalman innovations helped identify sensor faults in a simulated vehicle. For AO, calibrate false rejection, missed contamination, reacquisition and closed-loop failure under clean and adverse episodes before using such a gate. |

---

## Site, wake and covariance references

Each entry lists the evidence type and scope. See the [annotated literature index](../research/array-site-literature-index.md) for the full thematic reading.

| Reference | Source and evidence type | Design use and evidence limit |
| --- | --- | --- |
| R41 | Y. Zhang et al. (2024), MUST dome design, multiphysics simulation. [Paper](https://doi.org/10.1093/mnras/stae871) | Solar loading, heat transfer, night ventilation, transient large-eddy simulation and ray tracing were combined to estimate image broadening. The study provides a possible CFD-to-optics workflow with telescope-specific boundary conditions. |
| R42 | Sánchez García et al. (2020), San Pedro Mártir boundary layer, site-monitor data and CFD. [Paper, Table 1 and conclusions](https://academic.oup.com/mnras/article/496/4/5552/5867776) | Seeing statistics varied with wind direction. The model used terrain and local atmospheric constraints; enclosure and support buildings were left for future work. Use a separate natural ground-layer baseline before adding a building wake. |
| R43 | L. Zhang et al. (2020), adaptive identification of noise covariances, estimator theory. [Paper](https://doi.org/10.1109/ACCESS.2020.2982407) | The identifiability of process and measurement noise is constrained by the rank of an innovation-covariance system. A large residual alone cannot uniquely assign errors to the wake. Use independent telemetry and held-out validation when learning weights. |
| R44 | Pharr, Jakob & Humphreys, Physically Based Rendering, 4th ed., §6.3. [Ray–cylinder intersection](https://pbr-book.org/4ed/Shapes/Cylinders) | Roots and axial clipping provide an analytic side-surface test. A closed building proxy also needs caps and positive ray distances. Test tangent and above-roof cases, blocked and clear azimuth/elevation pairs, and a station inside a forbidden footprint. |
| R45 | Gunn et al. (2006), SDSS 2.5 m telescope at Apache Point, enclosure design rationale, §5. [Project paper](https://arxiv.org/pdf/astro-ph/0602326#page=40) | The team explicitly considered neighboring telescope sightlines crossing building wakes carrying ground-cooled air. This supports tracing the complete guide ray through the wake volume. Angular phase covariance and control impacts at the ELT require independent evidence. |


---

## Additional independent sources for the revised qualification tests

| Reference | Source and locator | Design use and evidence limit |
| --- | --- | --- |
| R46 | Schöck & Spillar (2000), Method for a quantitative investigation of the frozen flow hypothesis, Table 1 and footnote a. [Primary measurements](https://opg.optica.org/josaa/abstract.cfm?uri=josaa-17-9-1650) | Across seven Starfire datasets cumulative correlation exceeded 0.9 for 14–48 ms and 0.5 for 60–261 ms. Validate coherence by actual spatial band and sample-to-target age. |
| R47 | Ono et al. (2016), multi-time-step tomography, RAVEN laboratory comparison, Table 4. [Authors’ paper](https://arxiv.org/pdf/1604.02849) | Older guide-star measurements improved present reconstruction. This motivates separating tomography from future upstream mechanism. |
| R48 | Plantet et al. (2022), spatiotemporal statistics for two distinct beams, §§2–5. [Primary derivation](https://doi.org/10.1364/JOSAA.431520) | Cross-spectra of piston-removed phase and Zernike coefficients for two apertures and source directions supply a benchmark outside the shared numerical sampler. |
| R49 | Farley et al. (2019), Identifying optical turbulence profiles for realistic tomographic error in adaptive optics, Eq. 2. [Authors’ paper](https://arxiv.org/pdf/1906.03511#page=2) | Zenith-angle factor in the integrated Fried parameter and variability of the vertical profile. Cross-LOS and finite-slab kernels are project qualifications. |
| R50 | Wang, Ellerbroek & Véran (2009), sky coverage in laser guide star AO systems, §1. [Primary methodology](https://doi.org/10.1364/AO.48.005076) | Probability of attaining a performance criterion over science fields, distinct from per-candidate retention. |
| R51 | ESO (2026), ELT Guide Star Catalogue, v1.0. [Observatory release](https://www.eso.org/sci/publications/announcements/sciann17784.html) | A catalogue for realistic field/epoch tests. Apply the auxiliary WFS flux, patrol and selection model separately. |
| R52 | Jolissaint (2010), Synthetic Modeling of Astronomical Closed Loop Adaptive Optics, Eqs. 59–61. [Primary derivation](https://arxiv.org/pdf/1009.1581#page=21) | Delay-dependent noise transfer motivates turbulence-only, noise-only and combined error budgets. |
| R53 | ECMWF/Copernicus, ERA5 wind speed and meteorological direction. [Direction convention and conversion](https://confluence.ecmwf.int/pages/viewpage.action?pageId=133262398) | Transform clockwise-from-north “from” bearings to east/north transport components before placing stations. |
| R54 | Vorontsov, Vorontsov, Filimonov & Polnau (2020), Atmospheric Turbulence Study with Deep Machine Learning of Intensity Scintillation Patterns, Appendix A, Eqs. A1–A2. [Spectrum used in the study](https://www.mdpi.com/2076-3417/10/22/8136) | Three-dimensional index spectrum and inner/outer-scale conventions. The dome wake envelope, its exponential time correlation and budgets are project scenarios requiring independent evidence. |
| R55 | Unser (1999), Splines: A Perfect Fit for Signal and Image Processing. [Author publication](https://bigwww.epfl.ch/publications/unser9902.pdf#page=3) | Printed pp. 23–24, Eqs. 1–3 and 6 provide the centered cubic used by P0. The chosen pitches, independent coefficient law and translating OPD realization are synthetic. |
| R56 | Martin (1987), Image motion as a measure of seeing quality, §I. [Primary paper](https://adsabs.harvard.edu/pdf/1987PASP...99.1360M) | Absolute single-aperture image motion contains telescope motion. A differential measurement suppresses common motion. The helper jitter level and guide-loop response require separate measurement. |


---

## Review findings and required evidence

| Finding | Implementation or protocol decision | Acceptance evidence |
| --- | --- | --- |
| F01 | Keep L01's ground-layer null and the steered high-layer witness. Use a separately named ground positive. | Reproduce first-contact bounds, continuous footprint fractions and per-arm exposure-supported overlap. |
| F02 | Gate mechanism claims on upwind versus matched internal sensors and a signed upstream witness. | Compare full pupil and physical-entry/valid-support masks. Require a matched-geometry incoming-component intervention for transport-specific attribution. |
| F03 | Timestamp and geometry-condition the linear operator. Offline issues always receive numerical forecasts. | Opposite-signed age fixture, informative censoring, total outage, stale history and deadline traces. |
| F04 | Freeze independent episode populations and confirmatory multiplicity family. | Boundary-null false-extension calibration and alternative power before unblinding, then simultaneous paired intervals. |
| F05 | Specify vertical strength, shared slant-path normalization and pupil projection. | 90°/30° structure-function ratio and two-beam covariance over the validated elevation range. |
| F06 | Multiply a shared 3D index field by √f and integrate along each ray. | Locally constant strength level, two-ray covariance, optical-path convergence and main-path inclusion/exclusion. |
| F07 | Score field access and achieved performance across target/time including empty fields. | Two-field 100% candidate-yield/50% field-access fixture and a registered realistic guide-selection population. |
| F08 | Serve forecasts at actual application times and score actual delivered science exposures. | Fractional-delay shutter impulse and independent original-vintage/rolling forecasts. |
| F09 | Map physically applied actuator OPD into the calibrated WFS row space. | Flat-input POL on full, modal, subset, asymmetrically clipped and intra-exposure commands. |
| F10 | Factor delay sensitivity into atmospheric, noise and interaction terms. | Noise-only integrator variance, matched factorial replays and equal feedback settings. |
| F11 | Select an independent projected basis before QR; separate DM fitting and target truncation. | Deliberate dependent columns, realized rank, weighted projector identities and orthogonal energy accounting. |
| F12 | Convert phase-domain SH operators per pitch and standardize identically for dense and iterative fits. | Unequal-pitch analytic/empirical covariance comparison and 1,000-fold feature-rescaling invariance. |

The first-round [independent review](../reviews/independent-v3-review.md) documents the derivations and historical checks. Gate specifications describe acceptance criteria; results are scoped to their cited execution records.
