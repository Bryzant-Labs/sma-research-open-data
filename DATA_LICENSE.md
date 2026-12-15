# Data Licensing & Track-A / Track-B Boundary (`CC BY 4.0` + `MIT`)

This repository is a strictly segregated **Track A (Open-Science)** public release of the SMA Research Platform (`https://sma-research.info`). It uses a clean dual-license split between code and derived public scientific data:

1. **Software & Verification Scripts (`scripts/`) — MIT License**
   All Python verification and export-firewall scripts under `scripts/` are licensed under the **MIT License** (see `LICENSE`).
2. **Derived Public Scientific Data & Documentation (`data/`, `README.md`, `CITATION.cff`, `GITHUB_AND_ZENODO_RELEASE_GUIDE.md`) — CC BY 4.0**
   All derived JSON research syntheses, structured axis indices, evidence graphs, counter-evidence ledgers, and documentation in this repository are licensed under the **Creative Commons Attribution 4.0 International License (CC BY 4.0)**:
   - Legal code: <https://creativecommons.org/licenses/by/4.0/legalcode>
   - Summary: <https://creativecommons.org/licenses/by/4.0/>

Under **CC BY 4.0**, you are free to share (copy and redistribute the material in any medium or format) and adapt (remix, transform, and build upon the material for any purpose, including commercial use), provided you give appropriate attribution (see `CITATION.cff`), link to the license, and indicate if changes were made.

## Upstream Public Data Sources & Attribution

The derived public JSON files under `data/` synthesize and cross-reference openly accessible biomedical resources, each subject to its original upstream terms:

- **Open Targets Platform (Release 26.12):** Target-disease association scores, drug mechanism-of-action rows, target safety events, chemical probes, and tractability metadata (<https://platform.opentargets.org>, CC0 / public domain / upstream source terms).
- **UniProtKB / Swiss-Prot:** Reviewed human protein accessions, HGNC mappings, and curated protein descriptions (<https://www.uniprot.org>, CC BY 4.0).
- **ClinicalTrials.gov, PubMed / PMC, PRIDE / ProteomeXchange, GEO, and HGNC / Ensembl:** Publicly indexed clinical registry records, primary literature identifiers (PMIDs/DOIs), and genomic/proteomic accessions.

## Strict Track B Exclusions (What Is Intentionally Excluded from This Release)

To keep this GitHub repository and its Zenodo archive 100% compatible with **MIT** (code) and **CC BY 4.0** (derived data), all **Track B** restricted or non-commercial upstream artifacts are **explicitly excluded** from this repository and enforced by `scripts/web02_public_export_firewall.py`:

1. **AlphaFold 3 Raw Outputs & Model Weights (Excluded):**
   - No raw AlphaFold 3 atomic coordinate files (`*.cif`, `*.mmcif`), raw confidence or PAE dumps (`summary_confidences*.json`, `full_data*.json`, `confidences*.json`, `ranking_scores*.csv`), input definitions, or model weights (`*.ckpt`, `*.safetensors`, `*.pt`, `*.bin`) are included in this release.
   - Derived interactive WebGL structural visualizations and derived PAE heatmaps on `https://sma-research.info/structures/af3/` are served strictly under Track B non-commercial academic viewing terms and are excluded from this CC BY 4.0 / MIT bundle.
2. **AlphaFold Kinome (`CC BY-NC 4.0` Non-Commercial Research Only — Excluded):**
   - Raw AlphaFold Kinome structure files, pair tables, and scoring dumps are governed by **Track B** `CC BY-NC 4.0` non-commercial restrictions and are **excluded** from this repository.
   - Where `data/SMA-Axis-Index.json` or `data/platform-57axes-summary.json` records provenance metadata, it carries derived notice metadata only and contains zero raw Track B non-commercial files or tables.
3. **Other Track B Non-Commercial Models (Excluded):**
   - Raw artifacts from non-commercial model ecosystems (e.g., AlphaGenome 2 non-commercial predictions, SimpleFold2 non-commercial weights/outputs) are excluded from this Track A release.
4. **Private Backend Infrastructure & Internal Operational Artifacts (Excluded):**
   - No backend server code, database credentials, `.env` files, personal email addresses, patient-identifiable records, or internal workstation paths are included in this release.

## Epistemic & Non-Medical Disclaimer

All datasets and syntheses in this repository are hypothesis-generating biomedical research resources for **5q spinal muscular atrophy (5q-SMA; MONDO:0019079, ORPHA:70, MeSH:D009134)**. Computational scores, literature syntheses, and evidence-graph edges are **not** wet-lab-validated clinical proofs and **do not** constitute medical advice or clinical treatment recommendations.
