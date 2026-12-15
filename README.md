# SMA Research Platform — Open-Science Data & Verification Release (`v2026.12.16`)

> **Live Platform:** <https://sma-research.info>  
> **Disease Scope:** 5q Spinal Muscular Atrophy (`MONDO:0019079`, `ORPHA:70`, `MeSH:D009134`, locus `5q13.2`, `SMN1` `ENSG00000172062` / `HGNC:11117`, `SMN2` `ENSG00000205571` / `HGNC:11118`)  
> **Disambiguation:** "SMA" throughout this release strictly denotes **5q spinal muscular atrophy** — never alpha smooth muscle actin (`ACTA2` / alpha-SMA).  
> **Licensing:** Code & verification scripts (`scripts/`) under **MIT** (`LICENSE`); derived scientific datasets & documentation (`data/`, `*.md`, `CITATION.cff`) under **CC BY 4.0** (`DATA_LICENSE.md`). All Track B non-commercial raw assets (raw AlphaFold 3 outputs/weights and `CC BY-NC 4.0` AlphaFold Kinome raw archives) are explicitly excluded.

---

## 1. Purpose of This Release

This repository is the clean, reproducible, Zenodo-archivable **Track A Open-Science Release (`v2026.12.16`)** of the SMA Research Platform curated by Christian Fischer / Bryzant Labs. It bundles the public machine-readable JSON and TSV research feeds deployed on `sma-research.info` together with zero-dependency Python verification scripts (`scripts/verify_release.py` and `scripts/web02_public_export_firewall.py` with `17/17` unit tests) so external scientists, computational biologists, and automated research agents can inspect, cite, and independently audit every scientific invariant and export-hygiene rule.

### What's New in `v2026.12.16` (Human Nerve–NMJ–Muscle Triangulation Release)

- **Live Researcher Explorer (`https://sma-research.info/nerve-muscle/` & `/research/human-nerve-muscle-network.json`):** Interactive 5-layer human triangulation explorer built on a zero-leak knowledge graph (`539` nodes, `1,002` edges, `16` typed source tables, `10/10` SQL epistemic invariants passing) that strictly separates direct 5q-SMA human datasets from Non-SMA human mechanistic context datasets.
- **Twelve Cross-Dataset Triangulated Hypotheses (`data/nerve_muscle_triangulated_hypotheses_v2026.12.16.tsv`, `H01–H12`):** Resolves single-dataset blindspots across spinal cord snRNA (`CELLxGENE 0986e4cd` / `GSE190442`), Yu 2024 deep single-soma DRG (`GSE249746`), adult 5q-SMA CSF proteomics (`PXD054900`, `PXD065345`, `PXD047529`), adult 5q-SMA muscle multiome (`E-MTAB-16249`), 4-cohort human muscle disuse/denervation RNA-seq (`GSE310344`, `GSE224900`, `GSE211204`, `GSE314430`), longitudinal qMRI, epidural SCS (`Zenodo 14201209`, `n=3` open-label proof-of-concept with full clinical/safety/washout caveats), `PhysioNet gaitndd`, `Zenodo 5189275`, and Open Targets `26.12` — including explicit permanent negative closure of `C1S` & `C1R` (`H05`, `PARK_PERMANENTLY_IN_SMA_NULL`).
- **32-Target 5-Layer Pre-Wet-Lab Decision Matrix (`data/nerve_muscle_32target_matrix_v2026.12.16.tsv`):** Evaluates `32` priority targets (`WL-01..WL-05`, `NEXT-01..NEXT-21`, and canonical reference anchors `SMN1` `ENSG00000172062` / `HGNC:11117`, strictly distinct from paralog `SMN2` `ENSG00000205571` / `HGNC:11118`) across all five human evidence layers with explicit verdicts (`GO_WETLAB_NOW`: `KEAP1`, `PGK1`; gated Go: `TFRC` compartment caveat, `CSNK1E` `>=10x` `CSNK1D` selectivity counter-screen; `PRIORITIZE_NEXT_CANDIDATE`: `PKM`, `MUSK`, `SQSTM1`, `MSTN`, `HTR2C`, `HTR2A`, `B4GAT1`, `LINGO1`, `SEMA6A`, `HDAC4`; `PARK_PERMANENTLY_IN_SMA_NULL`: `C1S`, `C1R`).
- **11-Muscle Quantitative MRI (`qMRI`) Anatomical Reserve Curve (`data/qmri_11muscle_sparing_summary_v2026.12.16.tsv`, `71` rows):** Contrasts direct adult 5q-SMA bilateral 11-muscle IPD (`Zenodo 7685405`, `n=6`: spared `AL 61.6%`, `SM 65.4%`, `AM 66.0%`, `BF 67.1%` vs severely replaced quadriceps `76.9%–84.0%`, sustaining ambulation at `64.8%–76.7%` whole-thigh mFF) against strictly segregated Non-SMA comparators: `LGMD R9` (`Zenodo 4964558`, `r = -0.8956` pooled `n=42`, exact anatomical mirror sparing `RF/VL` over hamstrings) and `DM1` (`Dryad 4nb96c1`, `8/8` lower-leg muscles `p <= 0.001` vs spared `RF`/`AL`).

### Core Platform Highlights Carried Forward from `v2026.12.15`

- **57 Canonical Research Axes (`data/platform-57axes-summary.json`):** Full structured inventory spanning all **`57/57` live public dossier pages** on `https://sma-research.info/axes/` (`axis-dossiers-en-2026-12-15-musk-receptor-arrangement-v189` + `A51–A57` live public dossiers, `0` pending), graded across human evidence tiers `H1=14`, `H2=26`, `H3=10`, `H4=7`.
- **Complete Open Targets `26.12` Integration (`201/201` Full Profiles):** `57/57` axes covered with `201` full target profiles (`0` partial, `0` missing), `860` detail rows (`606` drug mechanism-of-action rows, `137` target safety events, `117` chemical probes), `670` direct SMA associations (`MONDO:0001516`), `2,464` separate related-NMD associations, `779` curated corpus evidence links, `90` drug targets, `46` probe targets, `15` safety-warning targets, and `197` tractability targets. `A11` (`MCU/MICU1/MICU2/SMDT1`) is transparently flagged as the sole `0.000` association axis, and `NPHS1` retains `no_sma_association=true`.
- **Adult SMA Type III — Spur A (`data/adult-sma3-spur-a.json`, live at `/adult-sma3/`):** Evaluates persistent functional impairment in chronic, already SMN-treated adult SMA Type II/III using a 3-bucket conceptual decomposition (`BUCKET_A`, `BUCKET_B`, `BUCKET_C`; explicitly marked `CONCEPTUAL_FRAMEWORK_EXACT_SHARE_EMPIRICALLY_OPEN` — no fabricated population-wide recoverable percentage), quantitative muscle MRI (qMRI) reserve evidence, deduplicated adult CSF proteomics (`3` independent adult cohorts, `41` unique study-level adults correcting Heidelberg `PXD016757` `n=10` subset overlap inside `PXD054900` `n=24`; `0` replicated individual proteins across matched adult-only contrasts; `SEMA7A` cross-age concordant down-regulation across `PXD054900` and mixed-age Italy `PXD047529`), and `6` empirical add-on clinical benchmarks (`SAPPHIRE` `NCT05156320`, `RESILIENT` `NCT05337553`, `MANATEE` `NCT05115110`, `SPACE` `NCT02941328`, `SYNAPSE-SMA` `NCT05794139`, `ARGX-119` `NCT07287982`).
- **Counter-Evidence & `SMA-Null` Ledger (`data/counterevidence-sma-null.json`, live at `/falsifications/`):** Documents `14` December 2026 counter-evidence entries (`5` clinical failures and ceilings, `2` safety kill-switches, `5` primary-source recalculations, `2` structural pre-wet-lab kills) complementing the full searchable `74`-entry live falsification ledger.
- **Reviewed Human Core Targets (`data/core-sma-targets-enrichment.json`):** `26` curated UniProtKB Swiss-Prot human proteins (`organism_id:9606 AND reviewed:true`) plus `2` pathway-level axes (`28` total records).
- **Structured Axis Index & Evidence Graph (`data/SMA-Axis-Index.json` & `data/SMA-Evidence-Graph.json`):** Frozen `v159` (`2026-12-14`) cross-referenced dossier graph spanning `46` dossier axes, `21` root biological areas, `260` target labels, `113` research questions, `727` findings, `70` reports, `185` unique targets, `228` literature/database references, `1,403` nodes, and `2,569` directed edges (`0` unflagged direction conflicts; canonical index SHA-256 verified inside the graph file). *(Note: `v159` is the frozen structured graph snapshot for the 46 core axes; `platform-57axes-summary.json` records the expanded 57-axis December 15, 2026 platform inventory including `A51–A57`.)*
- **Public `A51–A57` Research Dossiers (`data/a51-a57-public-dossiers.json`):** Full public dossier payload (`axis-dossiers-en-2026-12-15-a51-a57-v1`, `7` axes + `7` full structured source reports, `67/67` live-verified PubMed PMIDs, `0` missing) covering systemic bone/renal organs (`A51`), R-loops/SETX RNA processing (`A52`), AAV9 gene therapy safety (`A53`), longitudinal biomarkers and qMRI (`A54`), bulbar/swallowing/respiratory function (`A55`), human neuromuscular organoids (`A56`), and strictly segregated Non-5q SMA convergences (`A57`, `isNon5qSegregated: true`).
- **Live Web Platform Companions (Not Bundled Here Due to Size or Track B Terms):** Interactive derived WebGL 3D structure catalog (`2,165` interactive 3D jobs and `197` derived `64x64` PAE heatmaps at <https://sma-research.info/structures/af3/>, Track B non-commercial views), `1,668` OpenMM molecular dynamics trajectories (<https://sma-research.info/md-sim/>), `294` P2Rank binding pockets (<https://sma-research.info/structures/pockets/>), and Open-SMA-Atlas v2.1 (<https://sma-research.info/atlas/>).

---

## 2. Dataset Inventory (`data/`)

| File | Schema / Version | Verified Size | Primary Scope | License |
|---|---|---:|---|---|
| `data/platform-57axes-summary.json` | `sma_platform_57axes_summary_v1` (`2026-12-15`) | `59,532 B` | `57/57` live canonical axes (`0` pending), `H1–H4` tiers, Open Targets `26.12` (`201/201` full target profiles) | CC BY 4.0 |
| `data/adult-sma3-spur-a.json` | `sma_adult_sma3_spur_a_v1` (`2026-12-15`) | `14,912 B` | Chronic treated adult SMA II/III 3-bucket framework, qMRI reserve, deduplicated CSF proteomics (`41` adults), `6` add-on benchmarks | CC BY 4.0 |
| `data/counterevidence-sma-null.json` | `sma_counterevidence_sma_null_v1` (`2026-12-15`) | `15,323 B` | `14` December 2026 clinical ceilings/failures, safety kill-switches, recalculations, structural kills | CC BY 4.0 |
| `data/core-sma-targets-enrichment.json` | `sma_core_targets_uniprot_enrichment_v1` (`2026-12-15`) | `11,821 B` | `26` UniProtKB reviewed human Swiss-Prot targets + `2` pathway axes (`28` entries) | CC BY 4.0 |
| `data/SMA-Axis-Index.json` | `axis-dossiers-en-2026-12-14-mw150-endplate-comparison-v159` | `263,735 B` | Structured dossier index (`46` axes, `113` questions, `727` findings, `70` reports, `228` references) | CC BY 4.0 |
| `data/SMA-Evidence-Graph.json` | `schemaVersion: 1` (`v159`, `2026-12-14`) | `665,220 B` | Directed evidence graph (`1,403` nodes, `2,569` edges, `0` direction conflicts, linked to `SMA-Axis-Index.json`) | CC BY 4.0 |
| `data/a51-a57-public-dossiers.json` | `sma_public_a51_a57_dossiers_v1` (`2026-12-15`) | `159,056 B` | Full public dossiers for `A51–A57` (`7` axes, `7` full source reports, `67/67` live-verified PMIDs, `A57` Non-5q segregated) | CC BY 4.0 |
| `data/nerve_muscle_triangulated_hypotheses_v2026.12.16.tsv` | `v2026.12.16` (`12` rows, `H01–H12`) | `14,704 B` | Twelve cross-dataset triangulated nerve–NMJ–muscle findings (`5q-SMA Direct` vs `Non-SMA Context` segregated, `H05` `C1S`/`C1R` null closure) | CC BY 4.0 |
| `data/nerve_muscle_32target_matrix_v2026.12.16.tsv` | `v2026.12.16` (`32` rows) | `19,014 B` | 32-target 5-layer pre-wet-lab decision matrix (`WL-01..WL-05`, `NEXT-01..NEXT-21`, `SMN1 != SMN2` anchors, OT `26.12` safety) | CC BY 4.0 |
| `data/qmri_11muscle_sparing_summary_v2026.12.16.tsv` | `v2026.12.16` (`71` rows) | `36,007 B` | 11-muscle `qMRI` reserve curve: `5q-SMA` IPD (`17` direct rows) vs `LGMD R9` (`r=-0.8956`) & `DM1` (`54` Non-SMA comparator rows) | CC BY 4.0 |

All `10` bundled datasets under `data/` (`7` JSON + `3` TSV) are verified for schema integrity, scientific invariants, and zero export-firewall violations by `scripts/verify_release.py`.

---

## 3. Live Machine-Readable Endpoints, MCP & REST API

All public programmatic endpoints on `sma-research.info` are free, unauthenticated, read-only, and rate-limited (`60 requests/min/IP`):

- **LLM Discovery Index:** <https://sma-research.info/llms.txt> and <https://sma-research.info/llms-full.txt>
- **Remote Read-Only MCP Server (Streamable HTTP):** <https://sma-research.info/api/v2/mcp>
- **MCP Discovery Descriptor:** <https://sma-research.info/.well-known/mcp.json> (`9` read-only tools: `search_sma`, `list_axes`, `get_axis`, `get_target`, `list_af3_structures`, `get_falsifications`, `query_atlas_gene`, `list_clinical_trials`, `get_combination_matrix`)
- **OpenAPI 3 Specification & Guide:** <https://sma-research.info/api/v2/openapi.json> · <https://sma-research.info/api-guide/>
- **Live Static JSON Feeds:**
  - <https://sma-research.info/research/platform-57axes-summary.json>
  - <https://sma-research.info/research/adult-sma3-spur-a.json>
  - <https://sma-research.info/research/human-nerve-muscle-network.json>
  - <https://sma-research.info/research/counterevidence-sma-null.json>
  - <https://sma-research.info/research/core-sma-targets-enrichment.json>
  - <https://sma-research.info/research/a51-a57-public-dossiers.json>
  - <https://sma-research.info/research/axes/SMA-Axis-Index.json>
  - <https://sma-research.info/research/axes/SMA-Evidence-Graph.json>
- **Key Web Views:** `/axes/`, `/adult-sma3/`, `/nerve-muscle/`, `/falsifications/`, `/combinations/`, `/atlas/`, `/structures/af3/`, `/targets/`, `/trials/`, `/datasets/`

---

## 4. Scientific Epistemic Standards

Every dataset and verification script in this release enforces five non-negotiable scientific guardrails:

1. **Strict Paralog Identity:** Causal gene `SMN1` (`ENSG00000172062`, `HGNC:11117`) is strictly kept distinct from modifier paralog `SMN2` (`ENSG00000205571`, `HGNC:11118`). They are never merged, aliased, or swapped.
2. **Strict 5q-SMA vs. Non-5q & Non-SMA Segregation:** Non-5q monogenic disorders (`IGHMBP2`/SMARD1, `BICD2`, `DYNC1H1`, `TRPV4`, `ASAH1`, `LRP12`, SBMA `NCT00004771`) are quarantined in segregated axis `A57` (`isNon5qSegregated: true`, `cohortTrack: A57_NON_5Q_SEGREGATED`), and Non-SMA mechanistic comparators (ALS spinal cord, Yu 2024 DRG, healthy/denervation muscle RNA-seq, LGMD R9, DM1, PhysioNet gaitndd, sEMG) are tagged `is_5q_sma_direct = false` and never pooled into 5q-SMA efficacy denominators.
3. **Human Evidence Tier Transparency (`H1–H4`):** Animal, cellular, and in-silico hypotheses (`H4`) are explicitly tagged and separated from human clinical trials (`H1`), human observational/biomarker cohorts (`H2`), and human genetics/post-mortem tissue evidence (`H3`).
4. **No Fabricated Cohort Percentages or Uncorrected Cohort Overlap:** Unmeasured parameters (such as exact population-wide recoverable functional fractions in chronic adult SMA III) are labeled empirically open; overlapping proteomics cohorts (e.g., `PXD016757` subset within `PXD054900`) are explicitly deduplicated; open-label `n=3` SCS findings carry full washout, fall, and proprioceptive caveats.
5. **Negative Results & Kill-Switches Are First-Class Outputs:** Clinical trial failures, ceilings, safety kill-switches, structural kills, and closed null axes (`C1S`/`C1R` `H05`) are published prominently alongside candidate mechanisms. Computational predictions are hypothesis-generating only — never clinical proof or medical advice.

---

## 5. Reproducible Local Verification (Zero External Dependencies)

Requires **Python 3.10+** standard library only (no `pip install` needed). Run from the repository root:

```bash
# 1. Run the full release integrity, schema, scientific-invariant, unit-test, and firewall suite:
python -B scripts/verify_release.py

# 2. Run the 17-test WEB-02 F484/F485 public export firewall unit suite directly:
python -B -m unittest discover -s scripts -p "test_*.py" -v

# 3. Run the public export firewall directly across the entire repository (Track-A CC BY 4.0 mode):
python -B scripts/web02_public_export_firewall.py --bundle-license cc-by-4.0 .
```

All three commands must exit with code `0` (`verdict: PASS`, `total_violations: 0`, `17/17` unit tests passing).

---

## 6. Citation

Please cite this release using `CITATION.cff` (supported directly by GitHub's **"Cite this repository"** button and Zenodo DOI archiving). Once the `v2026.12.16` GitHub Release is archived on Zenodo, the minted Zenodo Concept and Version DOIs will be recorded in the release notes and `CITATION.cff`.

For scientific questions, corrections, or counter-evidence submissions, please open a public issue on the GitHub repository or visit <https://sma-research.info>.
