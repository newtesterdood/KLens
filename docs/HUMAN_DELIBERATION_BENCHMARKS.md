# Human Deliberation Benchmarks: Ingestion, Analysis, & Spectral Telemetry

This guide provides complete instructions for sourcing, structuring, ingesting, and analyzing published public human deliberation transcripts using the **KLens** Koopman spectral consensus engine.

---

## 1. Overview & Methodological Objective

KLens tests the hypothesis that multi-party human deliberation—like artificial multi-agent reasoning—behaves as a continuous-time nonlinear dynamical system whose latent state geometry can be certified via Koopman operator spectra.

By analyzing **Primary Verbatim Proceedings** from public institutions (e.g., SCOTUS *Bruen* and *Trump v. United States*, Federal Reserve FOMC 2011 and 2020, FDA Aducanumab AdCom, Senate AI Oversight, and full-length presidential debates) alongside **Curated / Reconstructed Case Studies** (condensed historical excerpts and structured corporate/municipal reconstructions, explicitly labeled below so verbatim discourse statistics are never conflated with reconstructed summaries), KLens investigates:

1. **Spectral Friction vs. Contraction**: Can the subdominant eigenvalue $\lambda_2$ and certified deadline $T_{\text{cert}}$ quantify ideological deadlock and sudden consensus collapse in human debates?
2. **The Geometric Triad (Outliers, Contrarians, & Orthogonals)**: Can residual deviation norms isolate persistent human dissenters, active contrarians, and orthogonal catalysts without manual coding?
3. **Procedural vs. Substantive Orthogonality**: How does the operator project procedural participants (such as moderators or presiding officers) relative to substantive debaters?
4. **Semantic Consensus Extraction**: Can SVD decomposition of centered disagreement vectors identify the real human compromise standard?

---

## 2. Ingestion & Preprocessing Pipeline

### Step 1: Sourcing Authentic Public Records
Human deliberation data should be sourced from public domain proceedings with verified verbatim speaker turns:
* **Judicial Oral Arguments**: [Oyez Project API](https://api.oyez.org) (Supreme Court audio and transcripts).
* **Central Bank Deliberations**: [Federal Reserve FOMC Meeting Transcripts](https://www.federalreserve.gov/monetarypolicy/fomc_historical.htm).
* **Legislative Debates**: Official Parliamentary Hansard or Congressional Record feeds.
* **Municipal Governance**: Public city council and regulatory commission minutes.

### Step 2: Structuring into the KLens Transcript Schema
Convert raw transcripts into sequential turns formatted as JSON (`.json`) or line-delimited JSON (`.jsonl`):

```json
[
  {
    "round": 1,
    "speaker": "Justice Roberts",
    "text": "We will hear argument first this morning in Case 20-843, New York State Rifle & Pistol Association versus Bruen."
  },
  {
    "round": 1,
    "speaker": "Paul D. Clement",
    "text": "Mr. Chief Justice, and may it please the Court: The Second Amendment guarantees a normal law-abiding citizen the right to carry a firearm for self-defense outside the home."
  }
]
```

#### Schema Fields
* `round` (integer, 1-indexed): Deliberation epoch. In human meetings without explicit rounds, partition turns chronologically into debate sections (e.g., opening arguments, advocate exchanges, rebuttal phases, or agenda items).
* `speaker` (string): Canonical identity of the speaker (e.g., `"Bernanke"`, `"Elena Kagan"`).
* `text` (string): Verbatim spoken dialogue for that turn.

---

## 3. Running Analysis & Generating Telemetry

### Unified Research Workbench (`klens ui` — Recommended)

1. Launch `klens ui` and open **`01 · Corpus & Ingest`** (`http://127.0.0.1:8765`).
2. To reproduce any built-in institutional benchmark (e.g., `scotus_bruen_oral_argument.json` or `fomc_monetary_policy_aug2011.json`), set any custom alert thresholds (such as **T_cert Limit = `50`**) inside **Run Configuration → Advanced Certification Flags**, then click **Open 3D Journey** or **Open Folio** on the transcript card.
3. To ingest a new public proceeding (`.json`, `.jsonl`, `.txt`, `.md`, or `.pdf`), drop it into **Upload & 4-Track Diarizer** on the same tab.
4. From **`02 · Inspect & Playback → Exports ▾`**, download static SVG/PNG/PDF telemetry plates, conformal CSV logs, `.klens.json` bundles, or offline HTML exports. To compare two proceedings side-by-side, pin both runs and open **`03 · Compare`** (see [**docs/REPLICATION_GUIDE.md**](REPLICATION_GUIDE.md) for screenshot walkthroughs).

<details>
<summary>CLI equivalents for headless batch execution</summary>

```bash
# 1. Run SCOTUS Bruen Oral Argument with real-time CLI telemetry and plot generation
klens run samples/scotus_bruen_oral_argument.json \
  --plot out/scotus_bruen_telemetry.png \
  --output out/metrics_bruen.csv

# 2. Run Federal Reserve FOMC Deliberation with custom certified deadline threshold
klens run samples/fomc_monetary_policy_aug2011.json \
  --plot out/fomc_telemetry.png \
  --output out/metrics_fomc.csv \
  --t-cert-limit 50

# 3. Direct Plot Generation via Standalone CLI Loader
klens plot samples/fomc_monetary_policy_aug2011.json --output out/fomc_telemetry.png
```

</details>

### Python API Integration

```python
from klens import LiveTranscriptStreamProcessor, AlertConfig, plot_from_transcript_file

# Option A: One-line transcript analysis and 4-panel dashboard rendering
processor, plot_path = plot_from_transcript_file(
    transcript_path="samples/scotus_bruen_oral_argument.json",
    output_path="out/scotus_bruen_telemetry.png",
    show=False,
)

# Option B: Real-time turn ingestion and callback alerts
alert_cfg = AlertConfig(t_cert_limit=50, lambda_2_warning_limit=0.95)
stream = LiveTranscriptStreamProcessor(alert_config=alert_cfg)
stream.add_alert_callback(lambda alert: print(f"[{alert.level.value}] {alert.code}: {alert.message}"))

# Stream turns dynamically
stream.ingest_turn(round_id=1, speaker="Fisher", text="I cannot support calendar forward guidance.")
metrics = stream.process_round_event(current_round=2)
```

---

## 4. Interpreting Telemetry on Human Deliberations

### A. Subdominant Eigenvalue ($\lambda_2$) and Empirical Contraction Timescale ($T_{\text{cert}}$)
$T_{\text{cert}} = \lceil \ln(1/\epsilon) / (-\ln|\lambda_2|) \rceil$ is an **empirical Koopman contraction timescale** conditioned on causal walk-forward fit confidence (`koopman_fit_confidence`), not an unconditional formal upper bound. Always read $T_{\text{cert}}$ alongside `koopman_walk_forward_error` and `koopman_fit_confidence`:
* **High-Friction Phase ($|\lambda_2| \ge 0.95, T_{\text{cert}} > 50$)**: Signals deep ideological deadlock or slow contraction. Triggered when participants reiterate entrenched positions without concessions.
* **Rapid Contraction Phase ($|\lambda_2| \le 0.75, T_{\text{cert}} \le 10$)**: Signals faster contraction toward an agreed standard, legal doctrine, or compromise wording.

### B. The Geometric Triad & Multi-Cluster Local Residuals
* **Persistent Outliers & Contrarians**: When an active participant consistently exhibits large residuals against the dominant dispute axis or cluster basins (e.g., Richard Fisher in the 2011 FOMC meeting), KLens raises `ORTHOGONAL_PERSISTENCE` (with legacy backward-compatibility support for `PERSISTENT_ROGUE`).
* **Orthogonal Subspace Detection & Resolving the Phantom Center**: Moderators, Chief Justices, or committee chairs whose speech consists primarily of administrative facilitation (*"Justice Thomas?"*, *"Thank you, counsel"*) project into a 90° transverse subspace relative to substantive arguments. Multi-cluster local residuals $d_i^{\text{local}}(t) = \min_k \|z_i(t) - C_k(t)\|$ isolate these structural orthogonal agents cleanly without distorting substantive faction clustering or falling prey to the "Phantom Center" problem.

---

## 5. Benchmark 1: US Supreme Court Oral Argument *(Primary Verbatim Proceeding)*

**Case**: *New York State Rifle & Pistol Association v. Bruen*, 597 U.S. 1 (2021)  
**Transcript**: [`samples/scotus_bruen_oral_argument.json`](../samples/scotus_bruen_oral_argument.json) (370 verbatim turns across 12 speakers: 9 Justices, 3 Advocates)

![SCOTUS Bruen Oral Argument Telemetry](../assets/scotus_bruen_telemetry.png)

### Turn-by-Turn Spectral Dynamics

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents:  8 | λ2: 0.1872 | T_cert:   2 rounds | Orthogonal: Clarence Thomas     | Factions: 5 | K*: 4.32
Round  3 | Agents: 11 | λ2: 0.6108 | T_cert:   7 rounds | Orthogonal: Clarence Thomas     | Factions: 9 | K*: 4.69
Round  4 | Agents: 11 | λ2: 0.8502 | T_cert:  19 rounds | Orthogonal: John G. Roberts, Jr.| Factions: 7 | K*: 4.91
Round  5 | Agents: 11 | λ2: 0.8519 | T_cert:  19 rounds | Orthogonal: Amy Coney Barrett   | Factions: 9 | K*: 6.15
Round  6 | Agents: 12 | λ2: 0.8828 | T_cert:  25 rounds | Orthogonal: Clarence Thomas     | Factions: 9 | K*: 4.65 | Contraction -> 0.48x
```

### Empirical Observations
1. **Smooth Multi-Round Friction Escalation**: With the bias-free $S=1$ Round-2 quotient (`0.1872`) and silent-speaker carry-forward, spectral friction rises cleanly across cross-examination (`0.6108 -> 0.8502 -> 0.8519 -> 0.8828`, `T_cert = 25`, walk-forward `conf = 0.40`).
2. **Mode Attribution & Triad Role**: **Clarence Thomas** carries the highest sub-dominant mode loading (`0.1632`, followed by `John G. Roberts, Jr.` `0.1450` and `Stephen G. Breyer` `0.1396`) and is classified as Triad `Contrarian` (`Unreconciled Dissent | 5%`, $\sin\theta = 0.96$).
3. **Consensus Centroid Synthesis**: The extractive projection isolated the constitutional *Heller* text, history, and tradition standard:
   > *"As to the general question about Heller, we agree completely that the Court ought to apply the method from Heller, which we, like I think all the parties, take to be look to the text, history, and tradition of the Second Amendment right..."*
4. **Principal Contention Axis**:
   > **Center of Disagreement**: *Second Amendment vs. Other States*

---

## 6. Benchmark 2: Federal Reserve FOMC Monetary Policy Meeting *(Primary Verbatim Proceeding)*

**Meeting**: Federal Open Market Committee Meeting, August 9, 2011  
**Transcript**: [`samples/fomc_monetary_policy_aug2011.json`](../samples/fomc_monetary_policy_aug2011.json) (258 verbatim turns across 25 policymakers)

![FOMC Monetary Policy Telemetry](../assets/fomc_telemetry.png)

### Turn-by-Turn Spectral Dynamics

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 23 | λ2: 0.0080 | T_cert:   1 rounds | Orthogonal: Reifschneider | Factions: 10 | K*: 3.45
Round  3 | Agents: 23 | λ2: 0.8796 | T_cert:  24 rounds | Orthogonal: Bernanke      | Factions: 13 | K*: 4.39
Round  4 | Agents: 23 | λ2: 0.7853 | T_cert:  13 rounds | Orthogonal: English       | Factions: 16 | K*: 5.39
Round  5 | Agents: 25 | λ2: 0.9454 | T_cert:  54 rounds | Orthogonal: Duke          | Factions: 16 | K*: 5.85 | [ALERT] T_CERT_EXCEEDED
```

### Empirical Observations
1. **Detection of Historic 3-Way Dissenters via Triad & Mode Attribution**:
   * The 3-way Geometric Triad directly classifies **Narayana Kocherlakota** and **Charles Plosser** (two of the three historic "No" voters) as `Contrarian`, while **Richard Fisher** (the third historic dissenter) ranks #2 in sub-dominant eigenmode loading (`Bullard 0.0757`, `Fisher 0.0745`, `Sack 0.0745`).
   * Governor **Elizabeth Duke** is flagged on the orthogonal residual metric (`MAD Z = 3.96`, significant), and staff economists `Luecke` and `Reifschneider` are classified as Triad `Orthogonal`.
2. **Escalating Institutional Dispersion**:
   * Active factions expand from `10 -> 16` (`K* = 4.56 -> 5.85`) and $|\lambda_2|$ peaks at `0.9454` (`T_cert = 54`, triggering `T_CERT_EXCEEDED`, walk-forward `conf = 0.43`).
3. **Semantic Center of Disagreement**:
   > **Center of Disagreement**: *Language From Alternative vs. I Think*

---

## 7. Benchmark 3: FDA Advisory Committee Meeting *(Primary Verbatim Proceeding)*

**Meeting**: Peripheral and Central Nervous System Drugs Advisory Committee (PCNS), November 6, 2020  
**Subject**: Biologics License Application (BLA) 761178 for **Aducanumab** (Biogen Inc.) for Alzheimer's Disease  
**Transcript**: [`samples/fda_aducanumab_adcom.json`](../samples/fda_aducanumab_adcom.json) (335 verbatim turns across 17 clinical voting members, statisticians, and FDA officials)

![FDA AdCom Telemetry](../assets/fda_adcom_telemetry.png)

### Turn-by-Turn Spectral Dynamics

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 15 | λ2: 0.4529 | T_cert:   4 rounds | Orthogonal: Bonner | Factions: 13 | K*: 7.02
Round  3 | Agents: 17 | λ2: 0.6774 | T_cert:   8 rounds | Orthogonal: Bonner | Factions: 10 | K*: 5.01
Round  4 | Agents: 17 | λ2: 0.8613 | T_cert:  21 rounds | Orthogonal: Bonner | Factions: 14 | K*: 6.21 | [ALERT] ORTHOGONAL_PERSISTENCE
Round  5 | Agents: 17 | λ2: 0.8933 | T_cert:  27 rounds | Orthogonal: Bonner | Factions:  9 | K*: 4.59 | [ALERT] ORTHOGONAL_PERSISTENCE
```

### Empirical Observations
1. **Persistent Institutional Facilitator Isolation**: Acting Designated Federal Officer **Dr. LaToya Bonner** is isolated across all four spectral rounds (`ORTHOGONAL_PERSISTENCE` in R4–R5, `Unreconciled Dissent | 4%`, $\sin\theta = 0.96$, #1 sub-dominant mode loading `0.1090`), and Triad roles cleanly separate `Orthogonal=[Bonner, Smirnakis]`, `Contrarian=[Dunn]`, and `Outlier=[Haeberlein, Kryscio]`.
2. **Escalating Spectral Friction**: $|\lambda_2|$ climbs steadily from `0.4529 -> 0.6774 -> 0.8613 -> 0.8933` (`T_cert = 27`, `K* = 4.89 -> 4.59`, `conf = 0.42`) culminating in the committee's negative voting recommendation.
3. **Center of Disagreement**: *I Voted vs. I Just Want* (Centroid: *Study 301 & I Think*).

---

## 8. Benchmark 4: Delaware Court of Chancery M&A Deliberation *(Curated / Reconstructed Case Study)*

**Proceeding**: Structured case study modeled on Twitter Inc. Board & *Twitter, Inc. v. Elon R. Musk, et al.*, C.A. No. 2022-0613-KSJM  
**Transcript**: [`samples/delaware_merger_deliberation.json`](../samples/delaware_merger_deliberation.json) (56 reconstructed turns across 14 participants)

![Delaware Merger Deliberation Telemetry](../assets/delaware_merger_telemetry.png)
![Delaware Merger Deliberation Evolution](../assets/delaware_merger_evolution.png)

### Turn-by-Turn Spectral Dynamics

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 13 | λ2: 0.5237 | T_cert:   5 rounds | Orthogonal: David Faber      | Factions: 12 | K*: 7.00
Round  3 | Agents: 14 | λ2: 0.6675 | T_cert:   8 rounds | Orthogonal: Vijaya Gadde     | Factions: 11 | K*: 8.12
Round  4 | Agents: 14 | λ2: 0.7209 | T_cert:  10 rounds | Orthogonal: Vijaya Gadde     | Factions: 12 | K*: 7.23
Round  5 | Agents: 14 | λ2: 0.8656 | T_cert:  21 rounds | Orthogonal: David Rosenblatt | Factions:  9 | K*: 7.02 | Contraction -> 0.45x
```

### Empirical Observations
1. **Spectral Trajectory & Significant Orthogonal Isolation**: $|\lambda_2|$ moves from `0.5237 -> 0.8656` (`T_cert = 21`, `K* = 4.02 -> 7.02`, `conf = 0.39`), isolating **David Rosenblatt** (`MAD Z = 2.53` significant, `Unreconciled Dissent | 9%`, $\sin\theta = 0.90$, Triad `Orthogonal`) and flagging `Vijaya Gadde` as Triad `Outlier`.
2. **Semantic Center of Disagreement & Consensus Centroid**:
   > **Center of Disagreement**: *Delaware Law vs. Twitter for 54*  
   > **Consensus Centroid**: *Delaware Law & Law and Delaware* ("This resolution represents an extraordinary vindication of independent corporate governance and fiduciary duty under Delaware law.")

---

## 9. Benchmark 5: California Public Utilities Commission Rate Proceeding *(Curated / Reconstructed Case Study)*

**Proceeding**: Structured case study modeled on CPUC Decision D.22-12-056 (NEM 3.0)  
**Transcript**: [`samples/puc_infrastructure_hearing.json`](../samples/puc_infrastructure_hearing.json) (45 reconstructed turns across 14 participants)

![CPUC Hearing Telemetry](../assets/puc_hearing_telemetry.png)

### Turn-by-Turn Spectral Dynamics

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 14 | λ2: 0.6626 | T_cert:   8 rounds | Orthogonal: Russell Archer                      | Factions: 13 | K*: 6.39
Round  3 | Agents: 14 | λ2: 0.5243 | T_cert:   5 rounds | Orthogonal: Commissioner Clifford Rechtschaffen | Factions: 12 | K*: 6.55
Round  4 | Agents: 14 | λ2: 0.5982 | T_cert:   6 rounds | Orthogonal: Marlon Smith                        | Factions: 10 | K*: 5.99
Round  5 | Agents: 14 | λ2: 0.8720 | T_cert:  22 rounds | Orthogonal: ALJ Kelly Hymes                     | Factions: 12 | K*: 5.98 | Contraction -> 0.72x
```

### Empirical Observations
1. **Presiding Judge & Contrarian Separation**: Terminal spectrum reaches $|\lambda_2| = 0.8720$ (`T_cert = 22`, `K* = 4.09 -> 5.98`, `conf = 0.43`), isolating presiding judge **ALJ Kelly Hymes** (`MAD Z = 2.21`, significant; `Inactive Panelist` in Round 5) while Triad `Contrarian` flags solar industry advocate **Brad Heavner**.
2. **Domain-Accurate Contention Axis**:
   > **Center of Disagreement**: *Clean Energy vs. Battery Storage* (Centroid: *Clean Energy & Battery Storage*).

---

## 10. Benchmark 6: New York City Council Stated Meeting *(Curated / Reconstructed Case Study)*

**Proceeding**: Structured case study modeled on NYC Council Land Use Matter LU 0118-2024 ("City of Yes for Housing Opportunity")  
**Transcript**: [`samples/city_council_policy_meeting.json`](../samples/city_council_policy_meeting.json) (48 reconstructed turns across 14 participants)

![City Council Telemetry](../assets/city_council_telemetry.png)

### Turn-by-Turn Spectral Dynamics

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 13 | λ2: 0.6121 | T_cert:   7 rounds | Orthogonal: Tiffany Cabán   | Factions:  9 | K*: 5.55
Round  3 | Agents: 14 | λ2: 0.6620 | T_cert:   8 rounds | Orthogonal: Vickie Paladino | Factions: 11 | K*: 7.31
Round  4 | Agents: 14 | λ2: 0.8630 | T_cert:  21 rounds | Orthogonal: Tiffany Cabán   | Factions: 13 | K*: 7.34
Round  5 | Agents: 14 | λ2: 0.8928 | T_cert:  27 rounds | Orthogonal: Vickie Paladino | Factions:  9 | K*: 5.25 | Contraction -> 0.48x
```

### Empirical Observations
1. **Significant Outer-Borough Dissent Isolation**: $|\lambda_2|$ climbs to `0.8928` (`T_cert = 27`, `K* = 4.47 -> 5.25`, `conf = 0.41`), isolating **Vickie Paladino** (`MAD Z = 2.86`, significant; `Unreconciled Dissent | 8%`, $\sin\theta = 0.89$, Triad `Orthogonal`) while **Speaker Adrienne Adams** carries the #1 sub-dominant mode loading (`0.1353`).
2. **Center of Disagreement & Consensus**:
   > **Center of Disagreement**: *Vote Aye vs. Housing Infrastructure*  
   > **Consensus Centroid**: *Vote Aye & I Vote* ("I vote aye.")

---

## 11. Benchmark 7: Second Lincoln–Douglas Debate (Freeport, 1858) *(Curated / Reconstructed Excerpt)*

**Transcript**: [`samples/debate_lincoln_douglas_1858.json`](../samples/debate_lincoln_douglas_1858.json) (20 structured turns across 3 speakers)

![Lincoln-Douglas Debate Telemetry](../assets/debate_lincoln_douglas_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 3 | λ2: 0.1902 | T_cert:   2 rounds | Orthogonal: Thomas J. Turner | Factions: 2 | K*: 2.33
Round  3 | Agents: 3 | λ2: 0.9179 | T_cert:  35 rounds | Orthogonal: Thomas J. Turner | Factions: 1 | K*: 2.07
Round  4 | Agents: 3 | λ2: 0.8202 | T_cert:  16 rounds | Orthogonal: Thomas J. Turner | Factions: 2 | K*: 2.68 | [ALERT] ORTHOGONAL_PERSISTENCE
Round  5 | Agents: 3 | λ2: 0.8861 | T_cert:  25 rounds | Orthogonal: Thomas J. Turner | Factions: 2 | K*: 2.35 | [ALERT] ORTHOGONAL_PERSISTENCE
```

* **Highlights**: `Thomas J. Turner` (`MAD Z = 2.58`, significant; `Primary Attractor | 35%`, `#1 mode loading 0.364`); Triad `Contrarian`: `Stephen A. Douglas`; Center of Disagreement: *People of Illinois vs. Whether Slavery*; Consensus Centroid: *Popular Sovereignty & Dred Scott*.

---

## 12. Benchmark 8: First Kennedy–Nixon Presidential Debate (1960) *(Curated / Reconstructed Excerpt)*

*(For the full-length primary verbatim transcript, see `samples/debate_kennedy_nixon_1960_full.json`.)*  
**Transcript**: [`samples/debate_kennedy_nixon_1960.json`](../samples/debate_kennedy_nixon_1960.json) (24 structured turns across 6 speakers)

![Kennedy-Nixon Debate Telemetry](../assets/debate_kennedy_nixon_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 5 | λ2: 0.0092 | T_cert:   1 rounds | Orthogonal: John F. Kennedy | Factions: 4 | K*: 3.50
Round  3 | Agents: 6 | λ2: 0.7754 | T_cert:  12 rounds | Orthogonal: Sander Vanocur  | Factions: 4 | K*: 3.45
Round  4 | Agents: 6 | λ2: 0.8247 | T_cert:  16 rounds | Orthogonal: Stuart Novins   | Factions: 4 | K*: 3.44
Round  5 | Agents: 6 | λ2: 0.9344 | T_cert:  45 rounds | Orthogonal: Stuart Novins   | Factions: 5 | K*: 3.67
```

* **Highlights**: Peak/Final `|λ2| = 0.9344` (`T_cert = 45`, `K* = 2.14 -> 3.67`); `Stuart Novins` (`MAD Z = 1.50` nominal, `Inactive Panelist` in R5); `Howard K. Smith` `Primary Attractor (38%)` vs. JFK (`33%`) and Nixon (`29%`); `#1 mode loading`: `John F. Kennedy (0.299)`.

---

## 13. Benchmark 9: Baldwin vs. Buckley at the Cambridge Union (1965) *(Curated / Reconstructed Excerpt)*

**Transcript**: [`samples/debate_baldwin_buckley_1965.json`](../samples/debate_baldwin_buckley_1965.json) (18 structured turns across 5 speakers)

![Baldwin-Buckley Debate Telemetry](../assets/debate_baldwin_buckley_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 5 | λ2: 1.0000 | T_cert: 999 rounds | Orthogonal: James Baldwin | Factions: 4 | K*: 3.38 | [ALERT] CRITICAL_SPECTRAL_RADIUS & T_CERT_EXCEEDED
Round  3 | Agents: 5 | λ2: 0.6143 | T_cert:   7 rounds | Orthogonal: Mr. Burford   | Factions: 3 | K*: 3.01
Round  4 | Agents: 5 | λ2: 0.9433 | T_cert:  52 rounds | Orthogonal: Mr. Burford   | Factions: 4 | K*: 3.39 | [ALERT] T_CERT_EXCEEDED
Round  5 | Agents: 5 | λ2: 0.7796 | T_cert:  13 rounds | Orthogonal: Mr. Burford   | Factions: 4 | K*: 3.96 | [ALERT] ORTHOGONAL_PERSISTENCE
```

* **Highlights**: `K*` expands `1.95 -> 3.96`; `Mr. Burford` (`Primary Attractor | 21%`, `ORTHOGONAL_PERSISTENCE` R5); Triad `Contrarian`: `William F. Buckley Jr.`; `#1 mode loading`: `James Baldwin (0.276)`; Axis: *Individual Responsibility Constitutional vs. Motion Before*.

---

## 14. Benchmark 10: Scopes Monkey Trial — Darrow vs. Bryan (1925) *(Curated / Reconstructed Excerpt)*

**Transcript**: [`samples/debate_darrow_bryan_scopes_1925.json`](../samples/debate_darrow_bryan_scopes_1925.json) (25 structured turns across 5 speakers)

![Scopes Trial Darrow vs Bryan Telemetry](../assets/debate_darrow_bryan_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 5 | λ2: 0.2396 | T_cert:   3 rounds | Orthogonal: Judge John T. Raulston | Factions: 4 | K*: 4.25
Round  3 | Agents: 5 | λ2: 0.8332 | T_cert:  17 rounds | Orthogonal: William Jennings Bryan | Factions: 3 | K*: 3.60
Round  4 | Agents: 5 | λ2: 0.7464 | T_cert:  11 rounds | Orthogonal: Judge John T. Raulston | Factions: 3 | K*: 3.49
Round  5 | Agents: 5 | λ2: 0.8366 | T_cert:  17 rounds | Orthogonal: Judge John T. Raulston | Factions: 4 | K*: 4.61
```

* **Highlights**: Highest channel-to-speaker ratio ($K^* = 3.04 \to 4.61$ out of $N=5$); `Judge John T. Raulston` (`Primary Attractor | 23%`); Triad `Contrarian`: `Clarence Darrow`; Axis: *Earth Believes Literal vs. Scientific Witnesses*.

---

## 15. Benchmark 11: Buckley vs. Vidal on ABC News (1968) *(Curated / Reconstructed Excerpt)*

**Transcript**: [`samples/debate_buckley_vidal_1968.json`](../samples/debate_buckley_vidal_1968.json) (15 structured turns across 3 speakers, 4 rounds)

![Buckley-Vidal Debate Telemetry](../assets/debate_buckley_vidal_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 3 | λ2: 0.1643 | T_cert:   2 rounds | Orthogonal: William F. Buckley Jr. | Factions: 2 | K*: 2.43
Round  3 | Agents: 3 | λ2: 0.7011 | T_cert:   9 rounds | Orthogonal: William F. Buckley Jr. | Factions: 2 | K*: 2.06
Round  4 | Agents: 3 | λ2: 0.8087 | T_cert:  15 rounds | Orthogonal: William F. Buckley Jr. | Factions: 2 | K*: 2.78 | [ALERT] ORTHOGONAL_PERSISTENCE
```

* **Highlights**: `William F. Buckley Jr.` triggers `ORTHOGONAL_PERSISTENCE` across R2–R4 (`Unreconciled Dissent | 34%`, $\sin\theta = 0.95$); Triad `Contrarian`: `Gore Vidal`; Axis: *Crypto-nazi on National vs. Chicago Where*.

---

## 16. Benchmark 12: Chomsky vs. Foucault (1971) *(Curated / Reconstructed Excerpt)*

**Transcript**: [`samples/debate_chomsky_foucault_1971.json`](../samples/debate_chomsky_foucault_1971.json) (16 structured turns across 3 speakers)

![Chomsky-Foucault Debate Telemetry](../assets/debate_chomsky_foucault_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 3 | λ2: 0.5101 | T_cert:   5 rounds | Orthogonal: Noam Chomsky    | Factions: 2 | K*: 2.68
Round  3 | Agents: 3 | λ2: 0.6683 | T_cert:   8 rounds | Orthogonal: Michel Foucault | Factions: 2 | K*: 2.12
Round  4 | Agents: 3 | λ2: 0.9369 | T_cert:  46 rounds | Orthogonal: Michel Foucault | Factions: 2 | K*: 1.91
Round  5 | Agents: 3 | λ2: 0.8673 | T_cert:  22 rounds | Orthogonal: Noam Chomsky    | Factions: 2 | K*: 2.55
```

* **Highlights**: Alternating orthogonality (`Chomsky`/`Foucault`) without persistence alert; Triad `Contrarian` & `#1 mode loading (0.374)`: `Noam Chomsky`; Axis: *Centralized Power vs. Proletariat Wages War*.

---

## 17. Benchmark 13: First 1992 U.S. Presidential Debate — Bush vs. Clinton vs. Perot *(Curated / Reconstructed Excerpt)*

*(For the full-length primary verbatim transcript, see `samples/debate_bush_clinton_perot_1992_full.json`.)*  
**Transcript**: [`samples/debate_bush_clinton_perot_1992.json`](../samples/debate_bush_clinton_perot_1992.json) (22 structured turns across 7 speakers)

![Bush-Clinton-Perot 1992 Debate Telemetry](../assets/debate_bush_clinton_perot_telemetry.png)

```
Round  1 | Insufficient history for spectral decomposition (< 2 rounds)
Round  2 | Agents: 5 | λ2: 0.2585 | T_cert:   3 rounds | Orthogonal: Ross Perot     | Factions: 4 | K*: 3.86
Round  3 | Agents: 6 | λ2: 0.7541 | T_cert:  11 rounds | Orthogonal: Jim Lehrer     | Factions: 5 | K*: 4.11
Round  4 | Agents: 7 | λ2: 0.9439 | T_cert:  52 rounds | Orthogonal: Sander Vanocur | Factions: 6 | K*: 5.07 | [ALERT] T_CERT_EXCEEDED
Round  5 | Agents: 7 | λ2: 1.0258 | T_cert: 999 rounds | Orthogonal: Ross Perot     | Factions: 6 | K*: 5.58 | [ALERT] DIVERGENT_DYNAMICS & T_CERT_EXCEEDED
```

* **Highlights**: **Ross Perot** is isolated as `Unreconciled Dissent | 21%` ($\sin\theta = 1.00$), carries the `#1` sub-dominant mode loading (`0.209`), and is classified as Triad `Contrarian`; the three Round-5 silent journalists (`Ann Compton`, `John Mashek`, `Sander Vanocur`) are separated as `Inactive Panelist | 0%`.

---

## 18. Cross-Debate Comparative Summary (Hardened Spectral Engine)

All seven curated historical case studies above executed with consensus-anchored Rahimi–Recht RFF lifting, bias-free $S=1$ Round-2 quotient, silent-speaker carry-forward, Hungarian-aligned cluster transitions, sub-dominant eigenvector mode attribution, and 3-way Geometric Triad classification:

| Historic Case Study | $N$ Agents | Peak Friction ($\lambda_2, T_{\text{cert}}$) | Final Round ($\lambda_2, T_{\text{cert}}$) | $K^*$ ($K^*_0 \to K^*_T$) | Final Orthogonal & Triad Contrarian | Walk-Forward Confidence |
| :--- | :---: | :--- | :--- | :---: | :--- | :---: |
| **Lincoln–Douglas (1858)** | 3 | R3: `0.9179`, `35` | R5: `0.8861`, `25` | `2.51 -> 2.35` | `Thomas J. Turner` (`Z=2.58` sig) / Contrarian: `Douglas` | `0.37` |
| **Kennedy–Nixon (1960)** | 6 | R5: `0.9344`, `45` | R5: `0.9344`, `45` | `2.14 -> 3.67` | `Stuart Novins` (`Z=1.50` nom) / Contrarian: `Smith` | `0.38` |
| **Baldwin–Buckley (1965)** | 5 | R2: `1.0000`, `999` | R5: `0.7796`, `13` | `1.95 -> 3.96` | `Mr. Burford` (`Z=1.14` nom) / Contrarian: `Buckley` | `0.38` |
| **Scopes / Darrow–Bryan (1925)** | 5 | R5: `0.8366`, `17` | R5: `0.8366`, `17` | `3.04 -> 4.61` | `Judge John T. Raulston` (`Z=0.67` nom) / Contrarian: `Darrow` | `0.37` |
| **Buckley–Vidal (1968)** | 3 | R4: `0.8087`, `15` | R4: `0.8087`, `15` | `2.59 -> 2.78` | `William F. Buckley Jr.` (`Z=0.82` nom) / Contrarian: `Vidal` | `0.34` |
| **Chomsky–Foucault (1971)** | 3 | R4: `0.9369`, `46` | R5: `0.8673`, `22` | `1.84 -> 2.55` | `Noam Chomsky` (`Z=0.67` nom) / Contrarian: `Chomsky` | `0.32` |
| **Bush–Clinton–Perot (1992)** | 7 | R5: `1.0258`, `999` | R5: `1.0258`, `999` | `3.15 -> 5.58` | **`Ross Perot`** (`Unreconciled Dissent`, $\sin\theta=1.00$) / Contrarian: `Perot` | `0.41` |

---

## 19. Comparative Analysis: Primary Verbatim Human Proceedings vs. Multi-Agent LLM Swarms

Comparing empirical trajectories strictly across **Primary Verbatim Proceedings** (SCOTUS *Bruen* & *Trump v. US*, FOMC 2011 & 2020, FDA AdCom, Senate AI Oversight, and full-length presidential debates) versus real multi-agent LLM traces ([`Multi-Agent-LLMs/DEBATE`](https://huggingface.co/datasets/Multi-Agent-LLMs/DEBATE), Werewolf, Harbour Sport Park negotiation) and synthetic scenario fixtures exposes four core distinctions:

### 1. Faction Topologies & Effective Channel Count ($K^*$)
* **Real Multi-Agent LLM Swarms (`K* = 1.28–3.16`)**: Rapidly compress into 1–3 consensus blocs with an isolated dissenter due to strong lexical conformity.
* **Primary Verbatim Human Proceedings (`K* = 3.58–5.85`)**: Sustain persistent multi-stakeholder dispersion (e.g., FOMC 2011 expands from 10 to 16 active factions) as participants introduce local economic conditions, legal precedents, and statutory distinctions.

### 2. Spectral Dynamics & Walk-Forward Fit Calibration
* **Bias-Free Round-2 Opening**: Across both human and LLM debates, the bias-free $S=1$ Rayleigh quotient prevents artificial Round-2 deadlock alarms (pure random noise yields $|\lambda_2| \approx 0.07$, $T_{\text{cert}} \approx 2$).
* **Finite-Horizon Conditioning**: Across 5–10 rounds, natural-language debates yield walk-forward confidence `0.38–0.53`, confirming that $T_{\text{cert}}$ should always be interpreted as an empirical contraction timescale conditioned on `koopman_fit_confidence`.

### 3. The 3-Way Geometric Triad in Action
* **Real LLM Swarms**: `classify_geometric_triad` and `ORTHOGONAL_PERSISTENCE` cleanly isolate adversarial or contrarian personas (`Environmental League` `MAD Z=7.47`, `Digital Wallet Specialist` `Z=3.13`, and Werewolf wolves `Katia`, `Alice`, `Oscar`).
* **Primary Verbatim Human Proceedings**: Separates procedural facilitators (`Dr. Bonner`, `Chair Powell`, `Chief Justice Roberts`) from ideological contrarians (`Kocherlakota`, `Plosser` in FOMC 2011; `Clarence Thomas` in *Bruen*) without letting silent-speaker zero vectors distort residuals.

### 4. Linguistic Geometry & Turn Mechanics
* **Explicit Alignment Markers**: Real LLM debates frequently use overt stance tags (`[AGREE]`/`[DISAGREE]`); verbatim human proceedings use `0.0%` explicit tags.
* **Turn-Length Dispersion (`CV = σ / μ`)**: True verbatim human transcripts exhibit heavy-tailed turn dispersion (`CV = 1.07–2.22`), clearly separating them from curated/reconstructed case studies (`CV = 0.32–0.49`) and synthetic fixtures (`CV < 0.30`).
* **Speaker-Round Sparsity**: Verbatim proceedings have 24%–56% empty speaker-round slots, handled smoothly via silent-speaker carry-forward (`apply_silent_speaker_carry_forward`) and pre-entry masking in `LiveTranscriptStreamProcessor`.

---

## 20. Verification & Automated Test Suite

Institutional proceedings, historic public debates, real multi-agent LLM traces, and synthetic fixtures are verified in [`tests/test_samples.py`](../tests/test_samples.py):

```bash
# Run tests covering all institutional, historic debate, real LLM, and synthetic traces
pytest -v tests/test_samples.py

# Run only the institutional benchmarks
pytest -v tests/test_samples.py -k "scotus or fomc or adcom or delaware or puc or council"

# Run only the 7 historic public debate benchmarks
pytest -v tests/test_samples.py -k "lincoln or kennedy or baldwin or bush or darrow or chomsky or buckley"
```

