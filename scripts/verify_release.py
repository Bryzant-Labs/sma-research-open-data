#!/usr/bin/env python3
"""Reproducible Open-Science Release Verifier for SMA Research Platform v2026.12.16.

Zero external dependencies (Python 3.10+ stdlib only). Run from the repository root:
    python -B scripts/verify_release.py

Verifies:
  1. Required release files (19 files), UTF-8 without BOM, and strict LF line endings.
  2. CITATION.cff structural conformance with CFF 1.2.0 (version 2026.12.16, ready for Zenodo DOI minting).
  3. Schema & scientific invariants across all 10 bundled public datasets under data/:
     - platform-57axes-summary.json (57 canonical axes, 201/201 OT 26.12 profiles, SMN1!=SMN2, A57 Non-5q segregated)
     - adult-sma3-spur-a.json (3-bucket framework empirically open, 41 deduplicated CSF adults, 6 add-on benchmarks)
     - counterevidence-sma-null.json (14 December 2026 entries across 5 categories)
     - core-sma-targets-enrichment.json (26 reviewed human UniProtKB proteins + 2 pathway axes)
     - SMA-Axis-Index.json & SMA-Evidence-Graph.json (v159 cross-file consistency, 1,403 nodes, 2,569 edges, 100% edge integrity)
     - a51-a57-public-dossiers.json (7 axes A51-A57, 7 source reports, 67/67 live-verified PMIDs, A57 Non-5q segregated)
     - nerve_muscle_triangulated_hypotheses_v2026.12.16.tsv (12 triangulated findings H01-H12, H05 C1S/C1R null closure)
     - nerve_muscle_32target_matrix_v2026.12.16.tsv (32 targets, strict SMN1!=SMN2 Ensembl IDs, C1S/C1R SMA-Null)
     - qmri_11muscle_sparing_summary_v2026.12.16.tsv (71 rows: 17 5q-SMA direct IPD vs 54 Non-SMA LGMD R9 / DM1 rows)
  4. WEB-02 F484/F485 firewall unit test suite (17/17 PASS).
  5. WEB-02 F484/F485 export firewall scan across the entire release tree (0 violations in track_b_aware, cc-by-4.0, and mit modes).

Track B non-commercial assets are excluded from this Track A MIT / CC BY 4.0 release bundle.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import pathlib
import re
import sys
import unittest
from datetime import datetime, timezone

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import test_web02_firewall as fw_tests
import web02_public_export_firewall as fw

REQUIRED_FILES = (
    ".gitignore",
    "README.md",
    "CITATION.cff",
    "LICENSE",
    "DATA_LICENSE.md",
    "GITHUB_AND_ZENODO_RELEASE_GUIDE.md",
    "data/platform-57axes-summary.json",
    "data/adult-sma3-spur-a.json",
    "data/counterevidence-sma-null.json",
    "data/core-sma-targets-enrichment.json",
    "data/SMA-Axis-Index.json",
    "data/SMA-Evidence-Graph.json",
    "data/a51-a57-public-dossiers.json",
    "data/nerve_muscle_triangulated_hypotheses_v2026.12.16.tsv",
    "data/nerve_muscle_32target_matrix_v2026.12.16.tsv",
    "data/qmri_11muscle_sparing_summary_v2026.12.16.tsv",
    "scripts/web02_public_export_firewall.py",
    "scripts/test_web02_firewall.py",
    "scripts/verify_release.py",
)


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_tsv(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def _check_text_hygiene(root: pathlib.Path) -> tuple[list[str], int]:
    errors: list[str] = []
    checked = 0
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(root).parts
        if ".git" in rel_parts:
            continue
        if "__pycache__" in rel_parts or p.suffix.lower() == ".pyc":
            errors.append(f"Bytecode artifact found: {p.relative_to(root).as_posix()}")
            continue
        raw = p.read_bytes()
        checked += 1
        rel = p.relative_to(root).as_posix()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"UTF-8 BOM detected in {rel}")
        if b"\r" in raw:
            errors.append(f"CRLF/CR line ending detected in {rel}")
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"Non-UTF-8 file {rel}: {exc}")
    return errors, checked


def _check_citation_cff(path: pathlib.Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    required_patterns = (
        ("cff-version", r"^cff-version:\s*1\.2\.0\s*$"),
        ("title", r'^title:\s*".+"\s*$'),
        ("message", r'^message:\s*".+"\s*$'),
        ("type", r"^type:\s*(?:dataset|software)\s*$"),
        ("version", r'^version:\s*"2026\.12\.16"\s*$'),
        ("date-released", r'^date-released:\s*"\d{4}-\d{2}-\d{2}"\s*$'),
        ("authors", r"^authors:\s*$"),
        ("family-names", r'^\s*-\s*family-names:\s*".+"\s*$'),
        ("given-names", r'^\s+given-names:\s*".+"\s*$'),
        ("license", r"^license:\s*CC-BY-4\.0\s*$"),
        ("repository-code", r'^repository-code:\s*"https://github\.com/Bryzant-Labs/sma-research-open-data"\s*$'),
        ("url", r'^url:\s*"https://sma-research\.info"\s*$'),
        ("abstract", r"^abstract:\s*>-?\s*$"),
        ("keywords", r"^keywords:\s*$"),
    )
    for field, pat in required_patterns:
        if not re.search(pat, text, re.MULTILINE):
            errors.append(f"CITATION.cff missing or invalid CFF 1.2.0 field: {field}")
    return errors


def _check_datasets(data_dir: pathlib.Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    stats: dict = {}

    # 1. platform-57axes-summary.json
    p57 = json.loads((data_dir / "platform-57axes-summary.json").read_text(encoding="utf-8"))
    counts = p57.get("counts", {})
    axes = p57.get("axes", [])
    ot = p57.get("openTargets2612", {})
    tiers = counts.get("humanEvidenceTiers", {})
    if len(axes) != 57 or counts.get("canonicalAxesTotal") != 57:
        errors.append(f"platform-57axes-summary.json expected 57 axes, got len={len(axes)} count={counts.get('canonicalAxesTotal')}")
    if counts.get("livePublicDossierPages") != 57 or counts.get("newlySynthesizedAxesPendingPublicDossier") != 0:
        errors.append(f"Expected 57/57 live public dossier pages (0 pending), got live={counts.get('livePublicDossierPages')} pending={counts.get('newlySynthesizedAxesPendingPublicDossier')}")
    live_url_count = sum(1 for a in axes if a.get("liveUrl"))
    if live_url_count != 57:
        errors.append(f"Expected 57/57 axes with non-empty liveUrl, got {live_url_count}")
    if sum(tiers.values()) != 57:
        errors.append(f"Human evidence tier sum mismatch: {tiers}")
    if ot.get("release") != "26.12" or ot.get("fullProfileTargets") != 201 or ot.get("missingProfileTargets") != 0:
        errors.append(f"Open Targets 26.12 coverage mismatch: {ot}")
    detail_sum = sum(ot.get("detailRowsBreakdown", {}).values())
    if detail_sum != ot.get("detailRowsTotal") or detail_sum != 860:
        errors.append(f"Open Targets detail rows mismatch: sum={detail_sum} total={ot.get('detailRowsTotal')}")
    smn_map = ot.get("smn1DistinctFromSmn2", {})
    if smn_map.get("SMN1") != fw.SMN1_ENSG or smn_map.get("SMN2") != fw.SMN2_ENSG:
        errors.append(f"SMN1/SMN2 Ensembl invariant broken: {smn_map}")
    a57_list = [a for a in axes if a.get("id") == "A57"]
    if len(a57_list) != 1 or not a57_list[0].get("isNon5qSegregated") or a57_list[0].get("cohortTrack") != "A57_NON_5Q_SEGREGATED":
        errors.append("A57 Non-5q segregation invariant failed in platform-57axes-summary.json")
    non_a57_flagged = [a.get("id") for a in axes if a.get("id") != "A57" and a.get("isNon5qSegregated")]
    if non_a57_flagged:
        errors.append(f"Unexpected Non-5q segregation flag on non-A57 axes: {non_a57_flagged}")
    stats["platform_57axes"] = {
        "axes_total": len(axes),
        "live_dossiers": counts.get("livePublicDossierPages"),
        "ot2612_full_profiles": ot.get("fullProfileTargets"),
        "human_evidence_tiers": tiers,
    }

    # 2. adult-sma3-spur-a.json
    sp = json.loads((data_dir / "adult-sma3-spur-a.json").read_text(encoding="utf-8"))
    tb = sp.get("threeBucketDecomposition", {})
    buckets = tb.get("buckets", [])
    csf = sp.get("deduplicatedAdultCsfProteomics", {})
    benches = sp.get("empiricalAddOnBenchmarks", [])
    if tb.get("empiricalStatus") != "CONCEPTUAL_FRAMEWORK_EXACT_SHARE_EMPIRICALLY_OPEN":
        errors.append(f"Unexpected 3-bucket empiricalStatus: {tb.get('empiricalStatus')}")
    if [b.get("id") for b in buckets] != ["BUCKET_A", "BUCKET_B", "BUCKET_C"]:
        errors.append(f"Unexpected 3-bucket IDs: {[b.get('id') for b in buckets]}")
    if csf.get("independentAdultCohorts") != 3 or csf.get("uniqueStudyLevelAdults") != 41 or csf.get("replicatedIndividualProteinsAdultOnly") != 0:
        errors.append(f"Deduplicated adult CSF proteomics invariant mismatch: {csf}")
    if len(benches) != 6 or any(not str(b.get("nct", "")).startswith("NCT") for b in benches):
        errors.append(f"Expected 6 clinical add-on benchmarks with NCT IDs, got {len(benches)}")
    stats["adult_sma3_spur_a"] = {
        "buckets": len(buckets),
        "unique_csf_adults": csf.get("uniqueStudyLevelAdults"),
        "addon_benchmarks": len(benches),
    }

    # 3. counterevidence-sma-null.json
    sn = json.loads((data_dir / "counterevidence-sma-null.json").read_text(encoding="utf-8"))
    sn_totals = sn.get("totals", {})
    sn_entries = sn.get("entries", [])
    expected_sn = (
        sn_totals.get("clinicalFailuresAndCeilings", 0)
        + sn_totals.get("safetyKillSwitches", 0)
        + sn_totals.get("primarySourceRecalculations", 0)
        + sn_totals.get("structuralPreWetLabKills", 0)
    )
    if len(sn_entries) != 14 or sn_totals.get("entriesInDec2026Addendum") != 14 or expected_sn != 14:
        errors.append(f"counterevidence-sma-null.json count mismatch: len={len(sn_entries)} totals={sn_totals}")
    stats["counterevidence_sma_null"] = {
        "entries": len(sn_entries),
        "categories": sorted({e.get("category") for e in sn_entries}),
    }

    # 4. core-sma-targets-enrichment.json
    ct = json.loads((data_dir / "core-sma-targets-enrichment.json").read_text(encoding="utf-8"))
    targets = ct.get("targets", {})
    protein_entries = [v for v in targets.values() if v.get("entityKind") == "protein"]
    pathway_entries = [v for v in targets.values() if v.get("entityKind") != "protein"]
    if ct.get("proteinCount") != 26 or len(protein_entries) != 26 or ct.get("pathwayAxisCount") != 2 or len(pathway_entries) != 2:
        errors.append(f"core-sma-targets-enrichment.json count mismatch: proteins={len(protein_entries)} pathways={len(pathway_entries)}")
    if any(not p.get("uniprot_id") for p in protein_entries):
        errors.append("core-sma-targets-enrichment.json contains a protein record without uniprot_id")
    stats["core_sma_targets"] = {
        "proteins": len(protein_entries),
        "pathway_axes": len(pathway_entries),
    }

    # 5. SMA-Axis-Index.json & SMA-Evidence-Graph.json
    ai = json.loads((data_dir / "SMA-Axis-Index.json").read_text(encoding="utf-8"))
    eg = json.loads((data_dir / "SMA-Evidence-Graph.json").read_text(encoding="utf-8"))
    if ai.get("version") != eg.get("indexVersion"):
        errors.append(f"Version mismatch between SMA-Axis-Index ({ai.get('version')}) and SMA-Evidence-Graph ({eg.get('indexVersion')})")
    if len(ai.get("axes", [])) != 46 or ai.get("totals", {}).get("findings") != 727:
        errors.append(f"SMA-Axis-Index.json v159 totals mismatch: axes={len(ai.get('axes', []))} totals={ai.get('totals')}")
    nodes = eg.get("nodes", [])
    edges = eg.get("edges", [])
    if len(nodes) != 1403 or len(edges) != 2569:
        errors.append(f"SMA-Evidence-Graph.json counts mismatch: nodes={len(nodes)} edges={len(edges)}")
    node_ids = {n.get("id") for n in nodes}
    dangling = [e for e in edges if e.get("from") not in node_ids or e.get("to") not in node_ids]
    if dangling:
        errors.append(f"SMA-Evidence-Graph.json has {len(dangling)} dangling edges")
    if eg.get("totals", {}).get("directionConflicts") != 0:
        errors.append(f"SMA-Evidence-Graph.json reports direction conflicts: {eg.get('totals', {}).get('directionConflicts')}")
    stats["axis_index_and_graph_v159"] = {
        "version": ai.get("version"),
        "axes": len(ai.get("axes", [])),
        "findings": ai.get("totals", {}).get("findings"),
        "nodes": len(nodes),
        "edges": len(edges),
        "dangling_edges": len(dangling),
    }

    # 6. a51-a57-public-dossiers.json (required 7-axis A51-A57 bundle)
    a51_path = data_dir / "a51-a57-public-dossiers.json"
    a51_obj = json.loads(a51_path.read_text(encoding="utf-8"))
    a51_axes = a51_obj.get("axes", [])
    a51_sources = a51_obj.get("sources", [])
    pmid_v = a51_obj.get("livePmidVerification", {})
    expected_ids = ["A51", "A52", "A53", "A54", "A55", "A56", "A57"]
    if a51_obj.get("axisCount") != 7 or a51_obj.get("axisIds") != expected_ids or len(a51_axes) != 7 or len(a51_sources) != 7:
        errors.append(f"a51-a57-public-dossiers.json expected 7 axes/sources {expected_ids}, got axes={len(a51_axes)} sources={len(a51_sources)}")
    a57_dossier = [a for a in a51_axes if (a.get("id") or a.get("axis")) == "A57"]
    if len(a57_dossier) != 1 or not a57_dossier[0].get("isNon5qSegregated"):
        errors.append("A57 Non-5q segregation invariant failed in a51-a57-public-dossiers.json")
    non_a57_dossier_flag = [a.get("id") for a in a51_axes if (a.get("id") or a.get("axis")) != "A57" and a.get("isNon5qSegregated")]
    if non_a57_dossier_flag:
        errors.append(f"Unexpected Non-5q flag in a51-a57-public-dossiers.json: {non_a57_dossier_flag}")
    if pmid_v.get("checkedCount") != 67 or pmid_v.get("verifiedCount") != 67 or pmid_v.get("missingCount") != 0:
        errors.append(f"a51-a57-public-dossiers.json livePmidVerification mismatch: {pmid_v}")
    stats["a51_a57_public_dossiers"] = {
        "version": a51_obj.get("version"),
        "axes": len(a51_axes),
        "sources": len(a51_sources),
        "live_pmids_verified": f"{pmid_v.get('verifiedCount')}/{pmid_v.get('checkedCount')}",
    }

    # 7. nerve_muscle_triangulated_hypotheses_v2026.12.16.tsv
    hyp_rows = _read_tsv(data_dir / "nerve_muscle_triangulated_hypotheses_v2026.12.16.tsv")
    expected_h = [f"H{i:02d}" for i in range(1, 13)]
    got_h = [r.get("hypothesis_id") for r in hyp_rows]
    if len(hyp_rows) != 12 or got_h != expected_h:
        errors.append(f"nerve_muscle_triangulated_hypotheses expected 12 rows H01-H12, got {got_h}")
    h05 = [r for r in hyp_rows if r.get("hypothesis_id") == "H05"]
    if len(h05) != 1 or "PARK_PERMANENTLY_IN_SMA_NULL" not in h05[0].get("pre_wetlab_decision_and_action", ""):
        errors.append("H05 C1S/C1R SMA-Null closure invariant failed in triangulated hypotheses TSV")
    if any(not (r.get("epistemic_limits_and_caveats") or "").strip() for r in hyp_rows):
        errors.append("Empty epistemic_limits_and_caveats in triangulated hypotheses TSV")
    stats["nerve_muscle_hypotheses_v2026_12_16"] = {
        "rows": len(hyp_rows),
        "ids": got_h,
    }

    # 8. nerve_muscle_32target_matrix_v2026.12.16.tsv
    mat_rows = _read_tsv(data_dir / "nerve_muscle_32target_matrix_v2026.12.16.tsv")
    if len(mat_rows) != 32:
        errors.append(f"nerve_muscle_32target_matrix expected 32 rows, got {len(mat_rows)}")
    by_sym = {r.get("gene_symbol"): r for r in mat_rows}
    if by_sym.get("SMN1", {}).get("ensembl_id") != fw.SMN1_ENSG or by_sym.get("SMN2", {}).get("ensembl_id") != fw.SMN2_ENSG:
        errors.append("SMN1/SMN2 Ensembl invariant broken in nerve_muscle_32target_matrix TSV")
    for null_sym in ("C1S", "C1R"):
        if by_sym.get(null_sym, {}).get("pre_wetlab_verdict") != "PARK_PERMANENTLY_IN_SMA_NULL":
            errors.append(f"{null_sym} expected PARK_PERMANENTLY_IN_SMA_NULL in 32-target matrix TSV")
    verdict_counts: dict[str, int] = {}
    for r in mat_rows:
        v = r.get("pre_wetlab_verdict", "")
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
    stats["nerve_muscle_32target_matrix_v2026_12_16"] = {
        "rows": len(mat_rows),
        "verdict_counts": verdict_counts,
    }

    # 9. qmri_11muscle_sparing_summary_v2026.12.16.tsv
    qmri_rows = _read_tsv(data_dir / "qmri_11muscle_sparing_summary_v2026.12.16.tsv")
    direct_q = [r for r in qmri_rows if (r.get("is_5q_sma_direct") or "").lower() == "true"]
    non_sma_q = [r for r in qmri_rows if (r.get("is_5q_sma_direct") or "").lower() == "false"]
    if len(qmri_rows) != 71 or len(direct_q) != 17 or len(non_sma_q) != 54:
        errors.append(f"qmri_11muscle_sparing_summary expected 71 rows (17 direct, 54 Non-SMA), got total={len(qmri_rows)} direct={len(direct_q)} non_sma={len(non_sma_q)}")
    if any(r.get("evidence_domain") != "5Q_SMA_DIRECT_IPD" for r in direct_q):
        errors.append("qMRI direct/non-direct epistemic domain mismatch")
    if any(r.get("evidence_domain") == "5Q_SMA_DIRECT_IPD" for r in non_sma_q):
        errors.append("qMRI Non-SMA row mislabeled as 5Q_SMA_DIRECT_IPD")
    stats["qmri_11muscle_sparing_v2026_12_16"] = {
        "rows": len(qmri_rows),
        "direct_5q_sma_rows": len(direct_q),
        "non_sma_comparator_rows": len(non_sma_q),
    }

    return errors, stats


def _run_firewall_unit_tests() -> tuple[list[str], dict]:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(fw_tests)
    buf = io.StringIO()
    runner = unittest.TextTestRunner(stream=buf, verbosity=1)
    result = runner.run(suite)
    errors: list[str] = []
    if not result.wasSuccessful() or result.testsRun != 17:
        errors.append(f"Firewall unit tests failed: run={result.testsRun} failures={len(result.failures)} errors={len(result.errors)}")
    return errors, {
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "passed": result.wasSuccessful(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify SMA Research Platform Open-Science Release v2026.12.16")
    parser.add_argument("--root", type=pathlib.Path, default=SCRIPT_DIR.parent, help="Release tree root directory")
    parser.add_argument("--json-out", type=pathlib.Path, help="Optional path to write verification report JSON")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    errors: list[str] = []

    missing = [rel for rel in REQUIRED_FILES if not (root / rel).is_file()]
    if missing:
        errors.extend(f"Missing required release file: {m}" for m in missing)

    hygiene_errors, files_checked = _check_text_hygiene(root)
    errors.extend(hygiene_errors)

    if (root / "CITATION.cff").is_file():
        errors.extend(_check_citation_cff(root / "CITATION.cff"))

    dataset_errors, dataset_stats = _check_datasets(root / "data")
    errors.extend(dataset_errors)

    unit_errors, unit_stats = _run_firewall_unit_tests()
    errors.extend(unit_errors)

    fw_track_b = fw.scan_paths([root], bundle_license="track_b_aware")
    fw_cc_by = fw.scan_paths([root], bundle_license="cc-by-4.0")
    fw_mit = fw.scan_paths(
        [
            root / "scripts",
            root / "README.md",
            root / "LICENSE",
            root / "DATA_LICENSE.md",
            root / "CITATION.cff",
            root / "GITHUB_AND_ZENODO_RELEASE_GUIDE.md",
        ],
        bundle_license="mit",
    )
    for label, rep in (("track_b_aware", fw_track_b), ("cc-by-4.0", fw_cc_by), ("mit", fw_mit)):
        if rep["total_violations"] != 0 or rep["verdict"] != "PASS":
            errors.append(f"Firewall mode {label} failed: violations={rep['total_violations']} by_rule={rep['by_rule']}")

    digests = {
        rel: _sha256(root / rel)
        for rel in REQUIRED_FILES
        if (root / rel).is_file()
    }

    report = {
        "schema": "sma_open_science_release_verification_v1",
        "release_tag": "v2026.12.16",
        "verified_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": "PASS" if not errors else "FAIL",
        "files_checked": files_checked,
        "error_count": len(errors),
        "errors": errors,
        "datasets": dataset_stats,
        "firewall_unit_tests": unit_stats,
        "firewall_scans": {
            "track_b_aware": {"verdict": fw_track_b["verdict"], "files_scanned": fw_track_b["files_scanned"], "total_violations": fw_track_b["total_violations"]},
            "cc_by_4_0": {"verdict": fw_cc_by["verdict"], "files_scanned": fw_cc_by["files_scanned"], "total_violations": fw_cc_by["total_violations"]},
            "mit_code_and_docs": {"verdict": fw_mit["verdict"], "files_scanned": fw_mit["files_scanned"], "total_violations": fw_mit["total_violations"]},
        },
        "sha256": digests,
    }

    payload = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(payload, encoding="utf-8", newline="\n")
    print(payload, end="")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
