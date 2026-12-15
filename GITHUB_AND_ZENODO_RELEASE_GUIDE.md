# GitHub & Zenodo DOI Release Guide (`v2026.12.15`)

This guide documents the repository-visibility audit across `Bryzant-Labs`, the safe publication target recommendation, and the exact reproducible steps to publish release `v2026.12.15` on GitHub and mint an archival **Zenodo DOI**.

---

## 1. `Bryzant-Labs` Repository Visibility Audit & Safety Recommendation

A read-only GitHub audit conducted on `2026-12-15` confirmed why this open-science release must **not** be pushed to the private backend repository or mixed into legacy repositories:

| Repository (`Bryzant-Labs`) | Visibility | Default Branch | Last Push (UTC) | License | Release Suitability |
|---|---|---|---|---|---|
| `Bryzant-Labs/sma-platform` | **PRIVATE** | `master` | `2026-05-24` | `GNU AGPLv3` | **DO NOT USE / KEEP PRIVATE.** Full backend/infrastructure tree (`db/`, `fleet-supervisor/`, `gpu/`, `command-center/`, `frontend/`, `mcp_server/`, `.env.example`, `COMMERCIAL-LICENSE.md`). Never push public data releases here and never toggle visibility to public. |
| `Bryzant-Labs/sma-platform-v2`, `sma-quantum`, `sma-command-center` | **PRIVATE** | `master`/`main` | `2026-03` – `2026-11` | Mixed / None | **KEEP PRIVATE.** Internal engineering and compute repositories. |
| `Bryzant-Labs/sma-research` | **PUBLIC** | `main` | `2026-11-18` | `Other` | **NOT RECOMMENDED FOR ZENODO TAG.** Contains `0` releases and a cluttered root with legacy Apr–May 2026 simulation logs (`md_*.log`), `fleet-reports/`, `infrastructure/`, `qms/`, `structures/`, and `task_queue.json`. Because Zenodo archives the full repository tree at release tag time, tagging this repository would bundle legacy operational files into the DOI archive. |
| `Bryzant-Labs/sma-open-data` | **PUBLIC** | `main` | `2026-04-11` | `Other` | **DO NOT USE.** Historical multi-disease repository mixing 5q-SMA with an unrelated isolated disease project, violating strict 5q-SMA scope segregation. |
| **`Bryzant-Labs/sma-research-open-data`** *(recommended new repo)* | **PUBLIC** *(to be created)* | `main` | *New* | **MIT** (code) + **CC BY 4.0** (data) | **RECOMMENDED CANONICAL TARGET.** Clean git history from commit 1, 100% 5q-SMA-only, zero private backend files, zero Track B non-commercial raw archives, zero legacy logs, instant clean Zenodo DOI snapshot on tag `v2026.12.15`. |

*(Optional follow-up after publishing `Bryzant-Labs/sma-research-open-data`: add a concise top-of-page notice in `Bryzant-Labs/sma-research/README.md` directing researchers to `Bryzant-Labs/sma-research-open-data` as the canonical citable Open-Science Data & Verification Release.)*

---

## 2. Pre-Push Verification Gates (Mandatory Before Any `git push`)

Run all three verification gates inside this release tree and confirm exit code `0` and `0` violations:

```bash
# Gate 1: Full reproducible verifier (CFF 1.2.0, all 7 JSON feeds including A51-A57 dossiers, scientific invariants, 17/17 unit tests, firewall)
python -B scripts/verify_release.py

# Gate 2: Explicit Track-A CC BY 4.0 firewall scan across the entire release tree
python -B scripts/web02_public_export_firewall.py --bundle-license cc-by-4.0 .

# Gate 3: Explicit Track-A MIT firewall scan across scripts and docs
python -B scripts/web02_public_export_firewall.py --bundle-license mit scripts README.md LICENSE DATA_LICENSE.md CITATION.cff GITHUB_AND_ZENODO_RELEASE_GUIDE.md
```

Confirm that:
- Zero untracked temporary files, `.env` files, `__pycache__/`, raw AlphaFold 3 files (`*.cif`, `*.mmcif`, `*summary_confidences*.json`, `*full_data*.json`, model weights), or Track B `CC BY-NC 4.0` raw AlphaFold Kinome datasets are present.
- Every file in `release_tree/` uses UTF-8 without BOM and strict LF (`\n`) line endings.

---

## 3. Step-by-Step GitHub Repository Creation & Release Publication

Execute only after formal QA sign-off and maintainer approval:

```bash
# 1. Initialize a clean standalone git repository inside the staged release tree
git init -b main
git add .
git status   # Inspect every single staged file before committing

# 2. Verify clean commit
git commit -m "Release v2026.12.15: 57-axis 5q-SMA open-science data and verification suite"

# 3. Create the new public repository under Bryzant-Labs (verify org permissions first)
gh repo create Bryzant-Labs/sma-research-open-data \
  --public \
  --description "Open-science 5q-SMA derived datasets (57 axes, Open Targets 26.12, Adult SMA III, SMA-Null, Evidence Graph) and reproducible F484/F485 verification suite (CC BY 4.0 / MIT)" \
  --homepage "https://sma-research.info" \
  --source . \
  --remote origin \
  --push
```

---

## 4. Zenodo GitHub Integration & DOI Minting (Do This BEFORE Publishing the GitHub Release)

Zenodo mints DOIs automatically only for GitHub Releases published **after** the Zenodo webhook is enabled on the repository:

1. Sign in to **Zenodo** (<https://zenodo.org>) using GitHub OAuth (with `Bryzant-Labs` organization visibility enabled).
2. Navigate to **Account -> GitHub** (<https://zenodo.org/account/settings/github/>) and click **Sync now** if `Bryzant-Labs/sma-research-open-data` is not yet listed.
3. Toggle the switch **ON** exclusively for **`Bryzant-Labs/sma-research-open-data`** (leave all other repositories off). Confirm on GitHub (`Settings -> Webhooks`) that the Zenodo webhook is active.
4. Create and publish the GitHub Release **`v2026.12.15`**:

```bash
gh release create v2026.12.15 \
  --repo Bryzant-Labs/sma-research-open-data \
  --title "v2026.12.15 — 57-Axis 5q-SMA Open-Science Data & Verification Release" \
  --notes "Track-A CC BY 4.0 / MIT open-science release of the SMA Research Platform (https://sma-research.info): 57 canonical 5q-SMA axes with complete Open Targets 26.12 coverage (201/201 full profiles), Adult SMA Type III (Spur A) synthesis, SMA-Null counter-evidence addendum, UniProtKB reviewed core target enrichment, v159 structured axis index & 1,403-node / 2,569-edge evidence graph, and zero-dependency F484/F485 verification suite (17/17 tests, 0 violations). Track B non-commercial raw AlphaFold 3 and AlphaFold Kinome archives are strictly excluded."
```

5. Wait 1–3 minutes for Zenodo to ingest the release webhook and parse `CITATION.cff` automatically.
6. Verify the minted Zenodo landing page:
   - Confirm title, authors (`Christian Fischer`, `Bryzant Labs`), version `2026.12.15`, `CC-BY-4.0` license, and dataset type match `CITATION.cff`.
   - Record both the **Version DOI** (specific to `v2026.12.15`) and the **Concept DOI** ("Cite all versions").
7. Add the Zenodo DOI badge to `README.md` and `identifiers:` block in `CITATION.cff` for the subsequent minor metadata release (`v2026.12.15.1` or next data release), and link the Zenodo DOI on `https://sma-research.info/about/`.
