from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Tuple

from klens.render_svg import ALL_SVG_STYLES


@dataclass(frozen=True)
class RepresentationJustification:
    id: str
    kind: str
    title: str
    category: str
    invariant: str
    why_representation: str
    visual_channels: str
    blind_spots: str
    papers: Tuple[str, ...]
    validation_check: str

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        raw["papers"] = list(raw["papers"])
        return raw


SURFACE_JUSTIFICATIONS: Tuple[RepresentationJustification, ...] = (
    RepresentationJustification(
        id="journey",
        kind="surface",
        title="3D Journey Map · Causal Potential Wells",
        category="Primary Interactive Surface",
        invariant="V(x, z) = -log(rho(x, z) + eps) (Boltzmann) / linear / absolute potential relief over online Procrustes-stabilized (PC1, PC2) states Z(t) with spoken_mask vs. carry-forward present_mask",
        why_representation=(
            "A 2D scatter plot hides basin depth, speaker attraction wells, and whether an apparent convergence "
            "is a deep shared basin or a flat diffuse plateau. Rendering density as sculpted 3D gravitational wells "
            "paired with plasmodial bridge/oppose veins and causal playback lets observers see coalition gravity, "
            "mid-debate basin migrations, and silent carry-forward ghosts simultaneously without future leakage."
        ),
        visual_channels=(
            "Depth/elevation = potential well V(x,z) (Boltzmann log default, toggleable to Linear/Absolute); "
            "solid orbs = spoken_mask active turns, hollow dotted rings = SOM+ silent carry-forward; "
            "Four-Ink veins = Sage/Indigo convergence bridges vs. Sienna dissent tension; "
            "Role Crowns = Triad/Layer-2 badges."
        ),
        blind_spots=(
            "Floor coordinates project d-dimensional states onto 2 principal axes (PC1 x PC2); high-dimensional "
            "orthogonal dissent can appear artificially close in 2D shadow. Always cross-check exact d-dim "
            "overlaps and angles in the Triad, Rigor, or Fields plates."
        ),
        papers=("2608.05956", "2506.15589", "2410.19685"),
        validation_check=(
            "Toggle Scale (Boltzmann vs. Linear vs. Absolute) and scrub causally from R1 to R_T: verify that "
            "silent speakers render as hollow SOM+ rings (never fabricating ego-motion) and that Hungarian "
            "migrations match the Flow plate."
        ),
    ),
    RepresentationJustification(
        id="folio",
        kind="surface",
        title="2D Folio Broadsheet & Round Tomograph",
        category="Primary Interactive Surface",
        invariant="Quote-grounded turn-by-turn state trajectory paired with Orrery constellation, per-round Tomograph strips, and all 27 Archival SVG lenses",
        why_representation=(
            "3D views excel at basin topology but cannot be scanned linearly like a scholarly broadsheet or "
            "verified sentence-by-sentence against verbatim quotes. Folio pairs an unoccluded 2D Orrery with a "
            "synchronized Round Tomograph and inline Analytical Atlas so every spectral spike or role tag is "
            "immediately auditable against the exact utterance that triggered it."
        ),
        visual_channels=(
            "Archival Cotton/Dusk Folio broadsheet layout; voice glyphs = speaker identity & Triad class; "
            "Tomograph columns = round-by-round participation, spread, and shift intensity; "
            "tabular-nums readouts = exact |lambda_2|, T_cert, T_CK, K*, and FCR."
        ),
        blind_spots=(
            "Single-column reading prioritizes quote auditability over spatial basin depth; use 3D Journey "
            "for multi-coalition well relief or Compare for cross-config sensitivity sweeps."
        ),
        papers=("2608.05956", "2605.15343", "2612.03780"),
        validation_check=(
            "Click any flagged inflection round in the Round Tomograph and confirm the displayed verbatim "
            "utterance matches the speaker, round index, and directional shift reported by the analytical lens."
        ),
    ),
    RepresentationJustification(
        id="workbench",
        kind="surface",
        title="Furnas 3D+2D Archival Observatory",
        category="Primary Interactive Surface",
        invariant="Degree-of-Interest (DOI = API - D) fisheye coupling between WebGL potential wells, Hungarian migration arcs, conformal forecast cones, and 2D SVG lenses",
        why_representation=(
            "Long deliberations (T >= 15, N >= 10) overwhelm uniform-detail displays. Furnas fisheye focus "
            "docks the 3D manifold into picture-in-picture while elevating focal round Field Notes, Spoiler-Free "
            "causal curtains, and any selected 2D analytical plate in one offline zero-CDN instrument."
        ),
        visual_channels=(
            "Parabolic arcs = Hungarian coalition migrations; translucent 3D cone = Koopman + 90% conformal "
            "forecast horizon; Causal Curtain = strict prefix masking (zero future peek)."
        ),
        blind_spots=(
            "Dense simultaneous chrome increases cognitive load compared to 3D Journey or 2D Folio; intended "
            "for deep forensic audits and standalone offline HTML sharing."
        ),
        papers=("2506.15589", "2610.28285", "2602.12583"),
        validation_check=(
            "Enable the Spoiler-Free Causal Curtain and step round-by-round to confirm alerts and Field Notes "
            "never leak future-round information before their causal onset."
        ),
    ),
    RepresentationJustification(
        id="monograph",
        kind="surface",
        title="Archival Research Monograph",
        category="Primary Interactive Surface",
        invariant="Paper-scoped narrative synthesis binding bibliography provenance, canonical dataset telemetry, embedded plates, and optional SHA-256 replication receipt",
        why_representation=(
            "Tables of metrics alone sever mathematical results from their epistemic guards and credit boundaries. "
            "The Monograph weaves live computed plates, source-paper claims, KLens extensions, and falsification "
            "notes into a self-contained peer-review document."
        ),
        visual_channels=(
            "Long-form archival typography (Newsreader + JetBrains Mono), inline SVG plates, explicit "
            "Credit Boundary callouts separating cited paper scope from KLens original instruments."
        ),
        blind_spots=(
            "Static narrative layout is optimized for reading and peer review rather than live parameter "
            "sweeping; toggle '--with-receipt' in Tab 05 to embed exact live assertions."
        ),
        papers=("2608.05956", "2610.28285", "2602.03794"),
        validation_check=(
            "Enable '--with-receipt' in Tab 05 and open a paper's Monograph: confirm the embedded checks, "
            "SHA-256 dataset hash, and Credit Boundary match the paper's exact theoretical scope."
        ),
    ),
    RepresentationJustification(
        id="lens",
        kind="surface",
        title="Direct Analytical Lens Plate (27 Archival SVGs)",
        category="Primary Interactive Surface",
        invariant="Deterministic vector plate rendering exact mathematical observables for any selected lens style in ALL_SVG_STYLES",
        why_representation=(
            "When validating a specific theorem (e.g., Split CP envelope, K* channel decay, or LOTO placebo "
            "directionality), authors need direct, distraction-free access to the exact multi-panel plate "
            "instrumenting that theorem—paired with its mathematical invariant and blind-spot contract."
        ),
        visual_channels=(
            "Zero-Matplotlib Archival SVG using Four-Ink semantic palette (Indigo structure, Sienna dissent/risk, "
            "Sage grounded convergence, Ochre caution/pivots) with tabular-nums alignment."
        ),
        blind_spots=(
            "Each plate isolates one analytical lens; cross-check complementary bedrock plates (C1–C5) when "
            "making cross-backbone or causal claims."
        ),
        papers=("2608.05956", "2610.28285", "2602.03794"),
        validation_check=(
            "Select any paper's primary lens from Tab 05 (or the Lens dropdown above) and verify every plotted "
            "value against the Replication Receipt metrics table."
        ),
    ),
)


LENS_JUSTIFICATIONS: Tuple[RepresentationJustification, ...] = (
    RepresentationJustification(
        id="dynamics",
        kind="lens",
        title="3D Concept Manifold & Dynamics",
        category="Manifold & Positional Geometry",
        invariant="Potential surface V(x,z), turn-by-turn contraction rate r(t) = ln(D_{t-1}/D_t), reframing pivots, and Hungarian migrations",
        why_representation=(
            "Combines spatial basin geometry with temporal convergence velocity in one isometric frame so "
            "observers can distinguish steady contraction from stalled oscillation or sudden reframing jumps."
        ),
        visual_channels=(
            "Isometric contour surface = concept basin density; ribbon height/ink = convergence rate r(t) "
            "(Sage contraction vs. Sienna expansion); Ochre rings = reframing pivots."
        ),
        blind_spots=(
            "Isometric 2D projection of 3D relief introduces perspective foreshortening; use 3D Journey for "
            "interactive orbit or Paths/Fields for exact orthogonal coordinates."
        ),
        papers=("2608.05956", "2506.15589", "2410.19685"),
        validation_check=(
            "Confirm contraction rate r(t) turns negative on rounds where disagreement norm D(t) expands and "
            "that pivot markers align with high Grassmannian frame rotation in Geometry."
        ),
    ),
    RepresentationJustification(
        id="paths",
        kind="lens",
        title="Directed Semantic Paths",
        category="Manifold & Positional Geometry",
        invariant="Speaker trajectories z_i(1) -> z_i(T) projected on (PC1, PC2) with centroid drift z_bar(t) and maximum-curvature inflection turns",
        why_representation=(
            "Static endpoints hide *how* speakers reached them—whether via monotonic convergence, reversal, or "
            "late pivot. Directed polylines with opening diamonds and terminal disks expose path tortuosity and "
            "attach verbatim quotes to top inflection points."
        ),
        visual_channels=(
            "Hollow diamond = opening stance R1; filled disk = final stance R_T; directed polyline = round-to-round "
            "motion; dashed line = consensus centroid drift; callouts = peak inflection utterances."
        ),
        blind_spots=(
            "2D PCA captures only the top two variance axes; speakers moving purely along PC3+ appear stationary. "
            "Inspect explained-variance ratios and cross-check Fields/Rigor."
        ),
        papers=("2602.12583", "2602.03794"),
        validation_check=(
            "Trace any high-displacement speaker from diamond (R1) to disk (R_T) and confirm no movement occurs "
            "across silent rounds under SilencePolicy.GATED."
        ),
    ),
    RepresentationJustification(
        id="footprints",
        kind="lens",
        title="Small-Multiples Positional Footprints",
        category="Manifold & Positional Geometry",
        invariant="Per-speaker normalized concept commitment simplex a_hat_i(t) in Delta^{K-1} comparing Round 1 vs. Final Round",
        why_representation=(
            "Overlaid 2D/3D plots collapse into unreadable spaghetti once N >= 8 (SCOTUS, FOMC, boards). "
            "Small-multiples polar silhouettes give every participant an unoccluded fingerprint showing exact "
            "multi-concept breadth and opening-to-closing shift."
        ),
        visual_channels=(
            "Radial spokes = K extracted macro-concepts; dashed contour = Round 1 silhouette; filled polygon = "
            "terminal silhouette; small-multiple grid = zero inter-speaker occlusion."
        ),
        blind_spots=(
            "Polar area scales quadratically with radius and hides intermediate round reversals between R1 and R_T; "
            "use Ribbons or Flow to track intermediate round transitions."
        ),
        papers=("2410.19685",),
        validation_check=(
            "Check that every speaker's spoke commitments sum to 1 on the simplex and that inactive/silent "
            "speakers preserve their last spoken silhouette without zero-vector collapse."
        ),
    ),
    RepresentationJustification(
        id="triad",
        kind="lens",
        title="Geometric Triad Compass & Eigenmode Tug-of-War",
        category="Dissent & Leverage",
        invariant="Multi-cluster local residual d_i^local, dispute-axis angle theta_i (0/90/180 deg), MAD-Z significance, and primal lambda_2 eigenvector loadings",
        why_representation=(
            "Distance from a global mean suffers from the Phantom Center problem: in a polarized 50/50 split, "
            "every speaker looks like an outlier while a moderate looks central. A polar compass plotting angle "
            "theta_i against *local cluster* residual separates 180-deg Contrarians, 90-deg Substantive Orthogonals, "
            "Procedural Chairs, and Outliers, while the bipolar bar chart isolates who drives the slow lambda_2 mode."
        ),
        visual_channels=(
            "Polar angle theta = 0 deg Consensus / 90 deg Orthogonal wedge (Ochre/Indigo) / 180 deg Contrarian wedge (Sienna); "
            "radius = local residual d_i^local; star badge = MAD Z >= 2.0 significance; Panel B signed bars = lambda_2 eigenvector tug-of-war."
        ),
        blind_spots=(
            "Triad Geometry and procedural_score are KLens originals (not in 2608.05956 or 2603.20324). "
            "Sub-dominant lambda_2 loadings track primary bilateral tug-of-war rather than 3rd-party sabotage; "
            "at d=300 TF-IDF sparsity, cosines shrink toward 0."
        ),
        papers=("2603.20324", "2608.05956", "2606.00820"),
        validation_check=(
            "Verify that 180-deg Contrarians pull opposite signs in Panel B's lambda_2 tug-of-war, while 90-deg "
            "Orthogonal saboteurs (e.g., Environmental League) trigger MAD Z >= 2.0 in Panel A & C."
        ),
    ),
    RepresentationJustification(
        id="flow",
        kind="lens",
        title="Alluvial Faction-Flow & Wedge Terms",
        category="Dissent & Leverage",
        invariant="Round-by-round coalition partitions aligned via Hungarian optimal matching, merge/split events, and inter-faction wedge terms",
        why_representation=(
            "Unaligned per-round clustering permutes cluster IDs arbitrarily, making real coalition defections "
            "indistinguishable from label swaps. Hungarian-matched alluvial ribbons reveal exact macro-faction "
            "merges, splits, and individual migrations across rounds."
        ),
        visual_channels=(
            "Vertical bands = round-t coalitions sized by membership; curved ribbons = individual speaker flows; "
            "band labels = salient faction/wedge vocabulary."
        ),
        blind_spots=(
            "Discrete cluster boundaries can discretize smooth ideological gradients; always compare against "
            "continuous pairwise cosines in Rigor or soft commitments in Envelopes."
        ),
        papers=("2506.15589", "2602.03794"),
        validation_check=(
            "Check that total migration, merge, and split counts match the 2506.15589 Replication Receipt and "
            "that speaker counts are conserved across every round column."
        ),
    ),
    RepresentationJustification(
        id="conformal",
        kind="lens",
        title="Conformal Koopman Certification & Conditioning Audit",
        category="Koopman Spectral & Certification",
        invariant="Split CP prefactor q_{1-delta} on s(zeta) = max_k d_k/(rho_hat^k d_0), Corollary 1 deadlines T_CK(eps), and Section IV-4 kappa(W) vs. RFF width D sweep",
        why_representation=(
            "A single scalar T_cert hides whether an envelope is uncalibrated (C=1 under-covers 76-100% of real "
            "debates), overly conservative (kappa(W)), or corrupted by an ill-conditioned RFF dictionary. "
            "Plotting log-disagreement against all three envelopes, Corollary 1 epsilon-curves, nonconformity scores, "
            "and the kappa(W) sweep exposes finite-sample validity at a glance."
        ),
        visual_channels=(
            "Log-scale Panel A = observed d_k/d_0 (ink) vs. C=1 (Sienna dashed), Split CP q_{1-delta} band (Indigo), "
            "and kappa(W) bound (Ochre dotted); Panel B = T(eps) curves; Panel C = nonconformity score cutoff; "
            "Panel D = RFF width D vs. kappa(W) stability."
        ),
        blind_spots=(
            "Single-trace 'rolling_empirical' mode is NOT exchangeable and is explicitly badged as diagnostic; "
            "finite-sample Split CP requires '--calibration-dir' with n_cal >= 9 at delta=0.10 (otherwise q = inf)."
        ),
        papers=("2610.28285",),
        validation_check=(
            "Verify the calibration_mode badge ('split_cp' vs. 'rolling_empirical'), confirm T_CK(0.05) tightens "
            "T_kappa while covering observed d_k/d_0, and inspect Panel D for spurious kappa(W) spikes."
        ),
    ),
    RepresentationJustification(
        id="rigor",
        kind="lens",
        title="Spectral Rigor & Out-of-Sample Walk-Forward Audit",
        category="Koopman Spectral & Certification",
        invariant="Causal 1-step walk-forward Koopman error vs. naive persistence, WF fit confidence in [0,1], and exact d-dimensional pairwise cosine shifts (zero PCA distortion)",
        why_representation=(
            "Any low-dimensional trajectory plot can fabricate apparent convergence via PCA projection loss, "
            "and EDMD can overfit short horizons. Spectral Rigor pairs out-of-sample walk-forward error against "
            "persistence alongside full d-dimensional pairwise alignment deltas so model skill is falsifiable."
        ),
        visual_channels=(
            "Error bars/lines = Koopman 1-step OOS error vs. naive persistence; confidence gauge = WF Fit Conf; "
            "pairwise matrix/dumbbell = exact d-dim R1 vs. R_T cosine shifts."
        ),
        blind_spots=(
            "Very short traces (T <= 3) yield few causal holdout steps and noisy WF confidence; interpret T_cert "
            "cautiously whenever WF Fit Conf < 0.40."
        ),
        papers=("2608.05956", "2610.28285", "2603.20324", "guo2015_echo", "1112.3670"),
        validation_check=(
            "Check that Koopman walk-forward error beats naive persistence and verify exact d-dim pairwise shifts "
            "agree in sign with any 2D trajectory convergence seen in Paths."
        ),
    ),
    RepresentationJustification(
        id="integrity",
        kind="lens",
        title="Deliberation Integrity, Conformity & Belief Engine Audit",
        category="Integrity & Stance",
        invariant="Evidence novelty decay & ECP (2612.03780), transition taxonomy (2606.00820), log-odds Belief Engine (u, a) with R^2 gating (2605.15343), and Theorem 2 conformal margin (2610.28285)",
        why_representation=(
            "Fast spectral convergence looks identical for genuine evidence-grounded agreement and sycophantic "
            "echo collapse. Juxtaposing novelty decay, transition types, (u, a) uptake-anchoring profiles, and "
            "signed stance trajectories separates epistemic progress from premature saturation."
        ),
        visual_channels=(
            "Panel A = Sage novelty rate vs. dotted disagreement norm + ECP marker; Panel B = stacked Evidence Shift "
            "(Sage) / Echo Assimilation (Sienna) / Isolation (Indigo); Panel C = (u, a) map with dashed low-R^2 ghosts (<0.25); "
            "Panel D = signed stance S_i(t) vs. Theorem 2 margin band."
        ),
        blind_spots=(
            "HONEST EPISTEMIC LIMIT: Unsupervised novelty/echo metrics measure semantic saturation, NOT factual truth "
            "(FCR AUROC = 0.37–0.52 without an external verifier; 37% self-flip baseline in 2606.00820). Check the "
            "Stance Source badge: TF-IDF/SVD is negation-blind; use Hybrid NLI for signed polarity."
        ),
        papers=("2612.03780", "2605.15343", "2606.00820", "2610.28285", "2608.02827", "1009.2653"),
        validation_check=(
            "Inspect the Stance Source badge (NLI vs. SVD), verify low-R^2 (<0.25) speakers render as dashed ghosts, "
            "and check whether ECP fires only after novelty decays below tau_adapt."
        ),
    ),
    RepresentationJustification(
        id="spectrum",
        kind="lens",
        title="Multi-Mode Spectral Waterfall & Transient-Growth Seismograph",
        category="Koopman Spectral & Certification",
        invariant="Causal prefix sub-dominant modes |lambda_2(t)|..|lambda_5(t)|, complex oscillation periods P_k = 2*pi/|arg(lambda_k)|, and exact operator power norms ||K_sub^k||_2 vs. |lambda_2|^k",
        why_representation=(
            "Reporting only terminal |lambda_2| hides three failure modes: secondary near-unit deadlock modes "
            "(|lambda_3| catching up), oscillatory ping-pong cycles (complex conjugates), and non-normal transient "
            "overshoot (||K_sub^k||_2 > 1 even when |lambda_2| < 1). This 3-panel seismograph exposes all three."
        ),
        visual_channels=(
            "Panel A = causal prefix curves across Sage (<0.85), Ochre (0.85-1.0), and Sienna (>=1.0) bands; "
            "Panel B = complex unit disk with conjugate period arcs; Panel C = Sienna ||K_sub^k||_2 vs. Indigo dashed |lambda_2|^k gap."
        ),
        blind_spots=(
            "Short horizons (T <= 5) cap deflated operator rank and can under-sample slow oscillation periods; "
            "always check Henrici non-normality nu_F alongside |lambda_2|."
        ),
        papers=("2608.05956", "2506.15589", "2602.03794", "2608.02827"),
        validation_check=(
            "Verify that Panel C's peak ||K_sub^k||_2 and non_normality_index match the 2608.05956 / 2506.15589 "
            "Replication Receipt and check Panel B for complex conjugate pairs when oscillation is present."
        ),
    ),
    RepresentationJustification(
        id="basins",
        kind="lens",
        title="Koopman Dynamical Phase-Portrait & Basin Streamlines",
        category="Koopman Spectral & Certification",
        invariant="Induced Koopman velocity field v(x,y) = E[z_{t+1}-z_t | x,y], flow divergence div(v), radial contraction v_rad(r), and empirical vs. 1-step predicted vectors",
        why_representation=(
            "Eigenvalues describe global asymptotic rates but not *where* in concept space attraction vs. repulsion "
            "operates. Evaluating the fitted Koopman operator on a 2D mesh reveals contractive sinks, saddle "
            "boundaries, and expansive repellers while Panel B2 directly audits 1-step vector fidelity."
        ),
        visual_channels=(
            "Streamline arrows = induced Koopman flow direction; Sage shading = contractive sink (div v < 0); "
            "Ochre shading = expansive repeller (div v > 0); Panel B2 solid ink vs. dashed Indigo arrows = actual vs. predicted step."
        ),
        blind_spots=(
            "Mesh flow extrapolates outside the convex hull of observed speaker points; KLens modulates streamline "
            "opacity by walk-forward confidence so low-confidence fields are never misread as exact physics."
        ),
        papers=("2608.05956", "2506.15589"),
        validation_check=(
            "Compare solid empirical displacement arrows against dashed predicted arrows in Panel B2 and confirm "
            "contractive_area_fraction aligns with Panel A's Sage sink region."
        ),
    ),
    RepresentationJustification(
        id="geometry",
        kind="lens",
        title="Extended Geometric Relationships Atlas (Layer 2)",
        category="Manifold & Positional Geometry",
        invariant="15 non-mutually-exclusive Layer-2 speaker/room descriptors (Anchor, Bridge, Wedge, Reframer, Orbiter, Spiral, Pendulum, Overton Shadow, Procedural, PR_i, Polytope, Shear, Limit Cycle) with adaptive null-Z calibration",
        why_representation=(
            "Participants rarely occupy a single mutually exclusive archetype (a speaker can simultaneously be a "
            "Convex Bridge and an Agenda Reframer). A multi-label score matrix paired with velocity-geometry "
            "scatter, Grassmannian frame-rotation bars, and dimensionality bars separates overlapping dynamical roles."
        ),
        visual_channels=(
            "Panel A = heatmap matrix of continuous [0,1] Layer-2 scores + adaptive tags; Panel B = cos(v_i, v_group) vs. "
            "persistence cos(v_i(t), v_i(t-1)) with -0.50 Pendulum floor; Panel C = Grassmannian rotation Theta(V_{t-1}, V_t) + Delta K*; "
            "Panel D = internal effective rank PR_i."
        ),
        blind_spots=(
            "Only Tier-1 descriptors (procedural, effective_rank, orbiter, anchor + within-backbone radial_velocity, "
            "spiral, shadow) are invariant across perturbations; Tier-2 descriptors (bridge, reframer, wedge) are "
            "subspace/applicability-sensitive (verify in C1 Applicability & C4 Encoder)."
        ),
        papers=("2603.20324", "2608.02827", "2602.12583", "2410.19685", "1009.2653"),
        validation_check=(
            "Confirm Anchor badges strictly satisfy the >= ceil(0.5*T) observed-speech gate (1009.2653) and "
            "compare adaptive vs. fixed threshold sensitivity via Tab 03 (Same Trace · Two Configs)."
        ),
    ),
    RepresentationJustification(
        id="leverage",
        kind="lens",
        title="Spectral Leverage & Counterfactual Keystone Map",
        category="Dissent & Leverage",
        invariant="Leave-one-out counterfactual shifts Delta|lambda_2|^{(-i)} and Delta K*^{(-i)} plus directed lead-lag vocabulary transfer L_{ij}",
        why_representation=(
            "Knowing a speaker is distant does not tell a facilitator whether removing them speeds consensus or "
            "destroys essential reasoning diversity. The 2D LOO quadrant map separates Principled Holdouts from "
            "Keystone Stabilizers and Redundant Echoes, while the L_{ij} matrix distinguishes agenda leaders from followers."
        ),
        visual_channels=(
            "X-axis = friction leverage Delta|lambda_2|^{(-i)} (Sage left = Keystone Stabilizer, Sienna right = friction); "
            "Y-axis = diversity leverage Delta K*^{(-i)} (+ = Diversity Keystone); bubble area = active spoken rounds; "
            "Panel B = directed row -> column lexical adoption matrix L_{ij}."
        ),
        blind_spots=(
            "LOO counterfactuals remove speaker i from the state matrix without re-generating counterfactual replies "
            "from remaining speakers; directed L_{ij} measures lexical adoption, not causal persuasion without C2 placebo gating."
        ),
        papers=("2602.03794", "2602.12583", "1009.2653", "guo2015_echo", "1112.3670"),
        validation_check=(
            "Confirm sign convention (+ Delta K* = Diversity Keystone) matches the 2602.03794 receipt and check "
            "top L_{ij} leader against 1112.3670 opening agenda provenance."
        ),
    ),
    RepresentationJustification(
        id="channels",
        kind="lens",
        title="K-Channels Perspective Atlas",
        category="Dissent & Leverage",
        invariant="Participation-ratio effective reasoning channels K*(t) = (sum s_k^2)^2 / sum s_k^4, K*/N utilization, named perspective basis, and causal NNLS conclusion survival",
        why_representation=(
            "Nominal speaker count N misrepresents true epistemic diversity when 20 agents repeat 2 talking points. "
            "Pairing K*(t) against the spread gate, named SVD/topic basis, NNLS survival weights, and LOO keystones "
            "shows *which* independent reasoning channels survive into the room's terminal consensus."
        ),
        visual_channels=(
            "Panel A = K*(t) trajectory vs. N ceiling and Spread gate; Panel B = named orthogonal perspective bars; "
            "Panel C = causal NNLS survival weights; Panel D = LOO Delta K* diversity keystones."
        ),
        blind_spots=(
            "Raw uncentered K* depends on embedding anisotropy and cast size N; never compare raw K* across "
            "different backbones without pairing K*/N_active and encoder stamp (epistemic guard for 2602.03794)."
        ),
        papers=("2602.03794",),
        validation_check=(
            "Check initial_k_star, terminal_k_star, K*/N_active utilization ratio, and top_diversity_keystone "
            "against the 2602.03794 Replication Receipt."
        ),
    ),
    RepresentationJustification(
        id="narrative",
        kind="lens",
        title="Deliberation Narrative & Framing Asymmetry",
        category="Integrity & Stance",
        invariant="Framing Anchor vs. Co-opted Conceder asymmetry, opening agenda provenance alignment, and catalyst bridge turns",
        why_representation=(
            "Symmetric distance matrices erase *who* moved toward *whom*. Narrative pairs opening-to-closing "
            "pull asymmetry with verbatim catalyst turns so analysts can audit institutional agenda setting "
            "and asymmetric concession directly."
        ),
        visual_channels=(
            "Directional bars/arcs = net framing pull (Indigo anchor vs. Sienna concession); timeline callouts = "
            "verbatim bridge turns rotating the group axis."
        ),
        blind_spots=(
            "Opening agenda alignment (Power Sets Agenda) can arise from formal meeting structure (e.g., Chief "
            "Justice or Fed Chair introducing the docket) rather than informal persuasion; verify with C2 Placebos."
        ),
        papers=("2612.03780", "2605.15343", "guo2015_echo", "1112.3670"),
        validation_check=(
            "Cross-check the top Framing Anchor / Agenda Setter against 1112.3670's opening_speaker_mean_alignment "
            "and later_entry_mean_alignment metrics."
        ),
    ),
    RepresentationJustification(
        id="shortcut",
        kind="lens",
        title="Counterfactual Centroid-Blending Shortcut",
        category="Koopman Spectral & Certification",
        invariant="Exact state-space transform z'_i(t) = z_bar(t) + (1 - alpha)^{t - t_0 + 1}(z_i(t) - z_bar(t)) on read-only Z.npz comparing baseline vs. steered ||Delta(t)||_2 and |lambda_2|",
        why_representation=(
            "Testing intervention sensitivity by mutating live transcripts confounds steering strength with LLM "
            "stochasticity. A deterministic read-only counterfactual overlay isolates how strongly contraction "
            "deadline T_cert responds to blend strength alpha and onset round t_0."
        ),
        visual_channels=(
            "Sienna solid curve = observed baseline ||Delta(t)||_2; Sage dashed curve = steered counterfactual; "
            "Ochre vertical dashed rule = intervention onset round t_0."
        ),
        blind_spots=(
            "Mathematical state-space sensitivity counterfactual on Z.npz, NOT an online LLM prompt-injection loop; "
            "it assumes linear damping toward z_bar(t) without modeling counter-reactions."
        ),
        papers=("2608.05956", "2610.28285"),
        validation_check=(
            "Confirm baseline and steered curves coincide identically prior to onset round t_0 and verify "
            "Z.npz remains strictly read-only (zero mutation to cached run metrics)."
        ),
    ),
    RepresentationJustification(
        id="fields",
        kind="lens",
        title="3D Concept Fields & Planar Distinction",
        category="Manifold & Positional Geometry",
        invariant="K macro-concept scalar fields f_m in R^d with in-plane energy eta_m = ||P_12 f_m||_2, vertical PC3 elevation z_m, and exact d-dim co-activation overlap Omega_AB & angle theta_AB",
        why_representation=(
            "Two concepts whose 2D projections overlap can sit on completely separate vertical strata along PC3. "
            "Pairing a 2D floor contour map with a PC1 x PC3 side elevation, tilted 3D strata, and an exact "
            "d-dim overlap matrix prevents false visual overlap claims."
        ),
        visual_channels=(
            "Solid floor contours = high in-plane energy (near z=0); dashed contours = out-of-plane PC3 strata; "
            "Panel B = PC1 x PC3 vertical separation; Panel D = exact d-dim Omega_AB & angle theta (zero PCA loss)."
        ),
        blind_spots=(
            "Panels A–C visualize the top 3 principal components (PC1–PC3); residual energy res_fid_m = sqrt(1 - eta^2 - pc3^2) "
            "lives in PC4+ and is only exact in Panel D's d-dimensional matrix."
        ),
        papers=("2608.05956", "2602.03794"),
        validation_check=(
            "Check Panel D's energy identity (eta_m^2 + pc3_fid_m^2 + res_fid_m^2 = 1) and confirm dashed contours "
            "in Panel A correspond to elevated/depressed strata in Panel B."
        ),
    ),
    RepresentationJustification(
        id="envelopes",
        kind="lens",
        title="3D Positional Envelopes & Silhouette Overlap",
        category="Manifold & Positional Geometry",
        invariant="Speaker commitment simplex a_hat_i in Delta^{K-1}, volumetric overlap O_ij = sum min(a_im, a_jm), Herfindahl sharpness H_conc = sum a_im^2, and shift Delta_TV = 0.5||a(T)-a(1)||_1",
        why_representation=(
            "A single point coordinate cannot show that a speaker straddles five issues simultaneously while "
            "another is a single-issue spear. Translucent 3D positional membranes paired with exact O_ij overlap "
            "and H_conc vs. Delta_TV scatter expose multi-issue straddlers vs. concentrated specialists."
        ),
        visual_channels=(
            "Panel A arm thickness = commitment share a_hat_im across PC3 strata; Panel B = exact O_ij heatmap; "
            "Panel C = Herfindahl sharpness H_conc (x) vs. total-variation positional shift Delta_TV (y)."
        ),
        blind_spots=(
            "3D membrane overlays saturate visually above 3–4 focal actors; use Footprints or Ribbons for "
            "unoccluded all-speaker inspection when N >= 8."
        ),
        papers=("2602.03794",),
        validation_check=(
            "Verify O_ij = 1.0 on the diagonal of Panel B and check that H_conc lies strictly within [1/K, 1]."
        ),
    ),
    RepresentationJustification(
        id="ribbons",
        kind="lens",
        title="Stacked-Strata Vertical Ribbons",
        category="Manifold & Positional Geometry",
        invariant="Per-speaker vertical commitment spine across PC3-ordered strata synchronized with mean pairwise silhouette overlap O_bar(t) vs. K*(t)",
        why_representation=(
            "Replaces 3D overlap occlusion with aligned vertical spines so analysts can compare every speaker's "
            "strata concentration side-by-side and directly observe the inverse coupling between rising shape "
            "overlap O_bar(t) and collapsing reasoning channels K*(t)."
        ),
        visual_channels=(
            "Panel A vertical ribbon width = commitment share per PC3-ordered stratum; Panel B dual series = "
            "mean positional overlap O_bar(t) vs. effective channels K*(t)."
        ),
        blind_spots=(
            "Vertical stratum ordering follows PC3 sign (arbitrary up to reflection); compare magnitudes and "
            "separation rather than absolute top-vs.-bottom polarity."
        ),
        papers=("2602.03794",),
        validation_check=(
            "Verify that when factions converge onto a shared silhouette in Panel A, Panel B shows rising O_bar(t) "
            "paired with contracting K*(t)."
        ),
    ),
    RepresentationJustification(
        id="evolution",
        kind="lens",
        title="Compact Spectral & Centroid Evolution",
        category="Koopman Spectral & Certification",
        invariant="Multi-round trajectory overview combining centroid drift, disagreement norm D(t), and sub-dominant spectral trajectory |lambda_2(t)|",
        why_representation=(
            "Provides a compact longitudinal summary for slide decks and quick triage when full 4-panel spectral "
            "or conformal breakdowns are unnecessary."
        ),
        visual_channels=(
            "Synchronized round axis aligning centroid trajectory, spread norm, and |lambda_2(t)| stability zone."
        ),
        blind_spots=(
            "Omits non-normal transient growth, conformal prefactors, and per-speaker Triad roles; drill into "
            "Spectrum, Conformal, or Triad before citing operational verdicts."
        ),
        papers=("2608.05956",),
        validation_check=(
            "Confirm terminal |lambda_2| and round count match the Session Run Tray and Telemetry plate."
        ),
    ),
    RepresentationJustification(
        id="telemetry",
        kind="lens",
        title="Spectral Telemetry Dashboard (Unit Disk & Envelope)",
        category="Koopman Spectral & Certification",
        invariant="Complex Koopman eigenvalues {mu_j} on unit disk, disagreement norm ||Delta(t)|| vs. C|lambda_2|^t, 2D manifold drift, and k-step lifted forecast",
        why_representation=(
            "Maps abstract operator eigenvalues directly onto physical intuition: distance from the unit circle "
            "equals contraction speed, while pairing the decay curve against forward projections immediately "
            "exposes divergence or optimistic envelope overshoot."
        ),
        visual_channels=(
            "Panel A = complex unit disk (Sienna sub-dominant lambda_2); Panel B = ink observed ||Delta(t)|| vs. "
            "Indigo dashed envelope and Ochre T_cert deadline; Panel C = (PC1, PC2) drift; Panel D = forward forecast."
        ),
        blind_spots=(
            "Panel B's uncalibrated C=1 envelope under-covers real transcripts (0-24%); always audit calibrated "
            "finite-sample bounds in the Conformal plate (2610.28285)."
        ),
        papers=("2608.05956", "2610.28285"),
        validation_check=(
            "Verify |lambda_2| plotted on Panel A's unit disk equals final_lambda2 in the receipt and that T_cert "
            "matches the intersection with epsilon = 0.05."
        ),
    ),
    RepresentationJustification(
        id="diagnostic",
        kind="lens",
        title="Operational Diagnostic & Semantic Synthesis",
        category="Dissent & Leverage",
        invariant="PCA landmark centroid map, per-agent disagreement ||z_i(t) - z_bar(t)|| vs. orthogonal threshold, pairwise cosine matrix, and semantic topic synthesis",
        why_representation=(
            "Answers the operational question 'who diverged, when did they diverge, and what are they actually "
            "arguing about?' in one balanced 4-panel triage sheet linking geometry directly to synthesized topic labels."
        ),
        visual_channels=(
            "Panel A = landmark paths + Sienna orthogonal ellipse; Panel B = per-speaker norm curves vs. dotted "
            "isolation threshold; Panel C = pairwise cosine heatmap; Panel D = verbatim synthesis & spectral summary."
        ),
        blind_spots=(
            "Panel B measures distance from the global centroid (susceptible to Phantom Center on bipolar splits); "
            "confirm orthogonal vs. contrarian classification in Triad."
        ),
        papers=("2608.05956", "2603.20324"),
        validation_check=(
            "Confirm the highlighted orthogonal speaker crosses the dotted isolation threshold on the exact round "
            "where ORTHOGONAL_PERSISTENCE fires."
        ),
    ),
    RepresentationJustification(
        id="applicability",
        kind="lens",
        title="C1 · 3-Way Descriptor Applicability & Conservation Bedrock",
        category="Epistemic Bedrock (C1–C5)",
        invariant="Strict 3-way partition computed_active + not_applicable + sparse_zero == M with zero singleton-pole leakage",
        why_representation=(
            "Standard dashboards plot structurally undefined metrics (e.g., bridge_score with only 1 faction) as "
            "0.0, silently corrupting corpus averages and correlations. Rendering structural non-applicability as "
            "explicit hatched 'n/a' cells enforces conservation and prevents false-zero conclusions."
        ),
        visual_channels=(
            "Solid filled cells = computed_active; muted zero cells = genuine sparse_zero; diagonal-hatched cells = "
            "structurally not_applicable (excluded from correlation denominators)."
        ),
        blind_spots=(
            "Single-trace view inspects one deliberation's applicability gates; run Tab 04 Calibrate for corpus-wide "
            "applicability rates across backbones."
        ),
        papers=("2603.20324", "2410.19685"),
        validation_check=(
            "Verify bridge_status is hatched 'n/a' (never leaking a positive bridge_score) whenever fewer than "
            "two multi-member factions exist."
        ),
    ),
    RepresentationJustification(
        id="placebos",
        kind="lens",
        title="C2 · Two-Axis Echo & Causal Placebo Bedrock",
        category="Epistemic Bedrock (C1–C5)",
        invariant="LOTO global cone-centered innovation echo: Cohesion (fwd - cross_placebo) vs. Directionality (fwd - rev), origin-round stratification (t=1..4), and Q7 MDE alpha_95% bound",
        why_representation=(
            "Pooled lag-echo curves suffer from right-censoring Simpson's Paradox and conflate reversible local "
            "topic walks with unidirectional peer influence. Separating Cohesion from Directionality on a 2D "
            "phase plane paired with origin stratification makes causal peer-uptake claims strictly falsifiable."
        ),
        visual_channels=(
            "X-axis = Cohesion (fwd - cross_placebo); Y-axis = Directionality (fwd - rev); shaded quadrant = "
            "licensed causal uptake regime vs. reversible Markov topic walk; stratified curves = fixed origin round t."
        ),
        blind_spots=(
            "Single-trace placebo tests have limited cross-trace donor pools; high-power MDE bounds (alpha_95% <= 0.5%) "
            "require multi-trace corpus evaluation via Tab 04 Calibrate."
        ),
        papers=("guo2015_echo", "1112.3670", "2410.19685"),
        validation_check=(
            "Confirm causal_language_licensed is False whenever fwd - rev is non-significant, even if Cohesion "
            "(fwd - cross_placebo) is strongly positive."
        ),
    ),
    RepresentationJustification(
        id="congruence",
        kind="lens",
        title="C3 · Multi-Backbone Congruence & Mask-Null Ceiling Bedrock",
        category="Epistemic Bedrock (C1–C5)",
        invariant="11-point Segmentation Congruence Contract: mask-immune RDM Mantel, centered step cosine, 3-seed RANDOM_NULL mask floor, and P1–P4 perturbation resilience",
        why_representation=(
            "On sparse participation grids, even random Gaussian vectors produce high raw descriptor agreement "
            "(RANDOM_NULL Tier-1 up to +0.83) purely from the shared spoken_mask. Plotting mask-immune RDM Mantel "
            "beside the explicit RANDOM_NULL red ceiling prevents mistaking participation-grid artifacts for semantic invariance."
        ),
        visual_channels=(
            "Matrix cells = cross-backbone / cross-version mask-immune RDM Mantel & step cosine; Sienna dashed "
            "ceiling = 3-seed RANDOM_NULL floor; perturbation bars = P1–P4 stability."
        ),
        blind_spots=(
            "High raw Tier-1 score with zero or negative excess over RANDOM_NULL does NOT prove semantic agreement; "
            "always read mask-immune RDM Mantel first."
        ),
        papers=("2602.03794",),
        validation_check=(
            "Confirm every cross-backbone or cross-translation claim reports excess above the RANDOM_NULL ceiling "
            "alongside mask-immune RDM Mantel."
        ),
    ),
    RepresentationJustification(
        id="encoder",
        kind="lens",
        title="C4 · Encoder Trade-Offs & Calibration Diagnostics Bedrock",
        category="Epistemic Bedrock (C1–C5)",
        invariant="Tier-1 (4 pure-dense + 3 hybrid) vs. Tier-2/3 invariance, per-trace RMS NLI scaling (r=0.266), adaptive vs. fixed threshold strip, and warmup phases I–IV",
        why_representation=(
            "Embedding choice silently alters cone anisotropy, faction collapse rate, and NLI stance leverage. "
            "C4 surfaces the active encoder's calibration posture, adaptive vs. fixed threshold divergence, and "
            "cross-backbone Tier-1 pass counts in one epistemic audit plate."
        ),
        visual_channels=(
            "Top strip = adaptive (null-Z) vs. fixed cutoff alignment; bottom panels = active encoder/precision/RMS "
            "ratio stamp, warmup phases I–IV, and backbone trade-off comparison."
        ),
        blind_spots=(
            "Lexical TF-IDF measures surface vocabulary overlap only (negation-blind); dense/hybrid ONNX int8 vs. "
            "fp32 precision trade-offs are explicit in Tab 04 Calibrate."
        ),
        papers=("2605.15343", "2410.19685"),
        validation_check=(
            "Verify per-trace RMS stance ratio sits at r=0.266 under hybrid encoding and inspect whether Tier-1 "
            "descriptors remain invariant across selected backbones."
        ),
    ),
    RepresentationJustification(
        id="provenance",
        kind="lens",
        title="C5 · Research Provenance & 14-Paper Canon Bedrock",
        category="Epistemic Bedrock (C1–C5)",
        invariant="Complete 14-paper + 4-lineage attribution map bound to active session dataset SHA-256, encoder stamp, and module-to-lens coverage",
        why_representation=(
            "Separating inherited scientific theory from novel system engineering requires an auditable ledger, "
            "not buried footnotes. C5 binds every active run's exact dataset hash and encoder parameters directly "
            "to the 14-paper canon and 4 foundational lineages."
        ),
        visual_channels=(
            "Structured canon ledger = 14 primary papers mapped to lenses/modules; lineage footer = 4 classical "
            "traditions; provenance receipt box = active session SHA-256 & configuration."
        ),
        blind_spots=(
            "Attribution map summarizes scope boundaries; click individual paper cards in Tab 05 to execute live "
            "per-paper assertion receipts."
        ),
        papers=("2610.28285", "2612.03780", "2606.00820"),
        validation_check=(
            "Verify the session provenance box stamps exact dataset path, encoder/backbone, and threshold mode "
            "matching the Workbench Run Configuration bar."
        ),
    ),
    RepresentationJustification(
        id="replication_evidence",
        kind="lens",
        title="Replication Evidence & Credit Boundary Plate",
        category="Replication Evidence",
        invariant="Per-cohort empirical replication ledger (PASS / PARTIAL / FAIL) paired with explicit Source Paper Scope vs. KLens Extension credit boundary",
        why_representation=(
            "Reporting only successes misleads original authors and peer reviewers. This plate puts confirmed "
            "replications (Pillar 1 EDMD, Pillar 2 Split CP) directly beside honest falsifications (BoW negation "
            "blindness, unsupervised FCR AUROC, translator variance) and explicit credit attribution."
        ),
        visual_channels=(
            "Scorecard badges = Sage PASS / Ochre PARTIAL / Sienna FAIL; ledger table = real-corpus sample sizes "
            "and headline deltas; split column = Source Paper Scope vs. KLens Original Extension."
        ),
        blind_spots=(
            "Summarizes canonical benchmark cohorts; run Tab 05 'active_source' mode to test any paper's checks "
            "against a newly uploaded custom transcript."
        ),
        papers=("2608.05956", "2610.28285", "2603.20324", "2612.03780", "2605.15343", "2606.00820"),
        validation_check=(
            "Verify every PASS/PARTIAL/FAIL verdict and Credit Boundary distinguishes what the original paper "
            "proved from what KLens added or falsified on real corpora."
        ),
    ),
)

SURFACES_BY_ID: Dict[str, RepresentationJustification] = {
    item.id: item for item in SURFACE_JUSTIFICATIONS
}
LENSES_BY_ID: Dict[str, RepresentationJustification] = {
    item.id: item for item in LENS_JUSTIFICATIONS
}

_MISSING_STYLES = tuple(s for s in ALL_SVG_STYLES if s not in LENSES_BY_ID)
if _MISSING_STYLES:
    raise RuntimeError(
        f"representation_catalog.py missing justifications for styles: {_MISSING_STYLES}"
    )


def build_representation_catalog() -> Dict[str, Any]:
    return {
        "schema_version": "klens.representation_catalog.v1",
        "surfaces": [s.to_dict() for s in SURFACE_JUSTIFICATIONS],
        "lenses": [LENSES_BY_ID[style].to_dict() for style in ALL_SVG_STYLES],
        "counts": {
            "surfaces": len(SURFACE_JUSTIFICATIONS),
            "lenses": len(ALL_SVG_STYLES),
        },
    }
