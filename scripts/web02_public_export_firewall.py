#!/usr/bin/env python3
"""WEB-02 — Automated F484/F485 Public Export Firewall for SMA Open-Science & Web Bundles.

Scans any candidate public website, static asset directory, ZIP archive, or GitHub release
staging tree and HARD-FAILS (non-zero exit code) on any of 8 policy violation classes:

  1. Private AF3 raw files and sealed-key guard
     Raw AlphaFold 3 files (*.cif, *.mmcif, *.ckpt, *.safetensors, *.pt, *.bin,
     summary_confidences.json, full_data.json, ranking_scores.csv), raw mmCIF atom_site blocks,
     or sealed private-key markers.
  2. CC_BY_NC_KINOME_COMMERCIAL_LEAK
     Raw AlphaFold Kinome assets/paths or non-commercial Track B payloads packaged inside a
     commercial/MIT or Track A CC BY 4.0 bundle without explicit Track B excluded notice metadata.
  3. INTERNAL_LOCAL_PATH_OR_HOST
     Windows/Linux/macOS local workstation paths, internal data/archive mount paths, file URI
     references, cloud-sync user directory paths, or SMB UNC share paths.
  4. INTERNAL_AGENT_OR_WORKFLOW_LEAK
     Internal orchestration files, handshakes, audit ledgers, owner/agent markers, or
     internal-only classification tags in a public staging candidate.
  5. EMAIL_PII_OR_CREDENTIAL_SECRET
     Personal email addresses, database connection DSNs, private key blocks, API tokens, or
     inline passwords.
  6. FORBIDDEN_LEGACY_TOKENS
     Hex-decoded legacy/excluded editorial tokens (zero literal forbidden tokens in source).
  7. ONCOLOGY_CROSS_PROJECT_LEAK
     Hex-decoded isolated non-SMA oncology identifiers (strict disease firewall).
  8. SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q
     Paralog conflation of SMN1 with SMN2 or swapped Ensembl IDs (canonical
     ENSG00000172062 vs paralog ENSG00000205571), or unsegregated A57 Non-5q
     motor-neuronopathy / non-5q SBMA (NCT00004771 / IGHMBP2 / SMARD1) conflation as 5q-SMA.

Zero external dependencies (Python 3.10+ stdlib only). Run with `python -B`.
Track B non-commercial assets are excluded from MIT and CC BY 4.0 Track A release bundles.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Iterable


def _decode_hex(items: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(bytes.fromhex(h).decode("ascii") for h in items)


# ---------------------------------------------------------------------------
# Hex-encoded blocklists (decoded at runtime; zero literal hits in source)
# ---------------------------------------------------------------------------
_LEGACY_HEX_TOKENS = (
    "73635f70617373",              # legacy filter flag 1
    "7765746c61625f7265616479",    # legacy filter flag 2
    "6661737564696c",              # excluded editorial compound
    "70726573746167696e67",        # excluded unrelated host
)

_ONCOLOGY_HEX_TOKENS = (
    "69646831",                                  # isolated oncology gene 1
    "69646832",                                  # isolated oncology gene 2
    "74657432",                                  # isolated oncology gene 3
    "6b646d3661",                                # isolated oncology gene 4
    "69766f736964656e6962",                      # isolated oncology inhibitor
    "63686f6c616e67696f63617263696e6f6d61",      # isolated oncology indication
    "696468312d706c6174666f726d",                # isolated oncology repo
    "696468312d72657365617263682e696e666f",      # isolated oncology domain
)

_INTERNAL_WORKFLOW_HEX_TOKENS = (
    "4147454e545f4c4f4f505f53544154452e6a736f6e",          # internal agent loop state
    "30305f48414e445348414b455f",                          # internal handshake prefix
    "30305f534d415f415242454954534c4544474552",            # internal master ledger
    "534d415f4d617374657261756469745f416b7475656c6c2e68746d6c",  # internal audit html
    "4e4143485441554449545f",                              # internal night audit prefix
    "737761726d5f77616974",                                # internal orchestration directive
    "696e766f6b655f7375626167656e74",                      # internal subagent directive
    "30305f414b5455454c4c5f465545525f53494d4f4e2e6d64",    # internal draft memo
)

LEGACY_TOKENS = _decode_hex(_LEGACY_HEX_TOKENS)
ONCOLOGY_TOKENS = _decode_hex(_ONCOLOGY_HEX_TOKENS)
INTERNAL_WORKFLOW_TOKENS = _decode_hex(_INTERNAL_WORKFLOW_HEX_TOKENS)

LEGACY_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in LEGACY_TOKENS) + r")\b", re.IGNORECASE)
ONCOLOGY_RE = re.compile(r"\b(" + "|".join(re.escape(t) for t in ONCOLOGY_TOKENS) + r")\b", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Rule 1: AF3 raw outputs, weights, and sealed-key tokens
# ---------------------------------------------------------------------------
FORBIDDEN_AF3_EXTENSIONS = frozenset({
    ".cif", ".mmcif", ".ckpt", ".safetensors", ".pt", ".pth", ".bin", ".h5", ".npz", ".pkl",
})
FORBIDDEN_AF3_FILENAMES = frozenset({
    "summary_confidences.json",
    "full_data.json",
    "confidences.json",
    "ranking_scores.csv",
    "af3_input.json",
    "terms_of_use.md",
})
FORBIDDEN_AF3_FILENAME_RE = re.compile(
    r"(?:^|[_-])(?:summary_confidences(?:_\d+)?\.json|full_data(?:_\d+)?\.json"
    r"|confidences(?:_\d+)?\.json|ranking_scores\.csv|af3_input\.json)$",
    re.IGNORECASE,
)
_SEALED_TOK = "SEALED" + "_KEY"
RULE_AF3 = "AF3_PRIVATE_RAW_OR_" + _SEALED_TOK
AF3_CONTENT_PATTERNS = (
    (_SEALED_TOK + "_TOKEN", re.compile(re.escape(_SEALED_TOK))),
    ("RAW_MMCIF_ATOM_SITE", re.compile(r"^\s*_atom_" + r"site\.(?:group_PDB|Cartn_x|label_atom_id)", re.MULTILINE)),
    ("AF3_RAW_PAE_MATRIX", re.compile(r'"(?:contact_' + r'probs|token_chain_ids|atom_plddts)"\s*:\s*\[')),
)

# ---------------------------------------------------------------------------
# Rule 2: Track B CC BY-NC 4.0 AlphaFold Kinome commercial/MIT leak
# ---------------------------------------------------------------------------
KINOME_PATH_RE = re.compile(
    r"(?:06_alphafold" + r"_kinome|alphafold[_-]?kinome[_-]?raw|kinome[_-]?(?:raw|dump|scores|structures))",
    re.IGNORECASE,
)
KINOME_DATA_CONTENT_RE = re.compile(
    r"(?:02_Daten[\\/]+06_AlphaFold" + r"_Kinome|alphafold_kinome_all" + r"_pairs|kinome_pair" + r"_scores)",
    re.IGNORECASE,
)
CC_BY_NC_RE = re.compile(r"\bCC[\s_-]*BY[\s_-]*NC\b", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Rule 3: Internal local workstation / server / mount paths
# ---------------------------------------------------------------------------
INTERNAL_PATH_PATTERNS = (
    ("WIN_USERS_PATH", re.compile(r"[A-Za-z]:\\" + r"Users\\|[A-Za-z]:/" + r"Users/", re.IGNORECASE)),
    ("POSIX_HOME_PATH", re.compile(r"(?<![A-Za-z0-9._-])(?:/ho" + r"me/|/Us" + r"ers/)[A-Za-z0-9._-]+/")),
    ("LOCAL_MOUNT_PATH", re.compile(r"(?<![A-Za-z0-9._-])(?:/mn" + r"t/[A-Za-z0-9._-]+/|/da" + r"ta/research-data(?:/|\b))")),
    ("DROPBOX_USER_PATH", re.compile(r"Drop" + r"box[\\/]+[A-Za-z0-9._ -]+[\\/]SMA", re.IGNORECASE)),
    ("FILE_URI", re.compile(r"fi" + r"le:///", re.IGNORECASE)),
    ("SMB_UNC_PATH", re.compile(r"(?<!\\)\\\\[A-Za-z0-9_-]{3,}\\[A-Za-z0-9_$-]+\\")),
)

# ---------------------------------------------------------------------------
# Rule 4: Internal agent / orchestration / owner / draft workflow notes
# ---------------------------------------------------------------------------
INTERNAL_WORKFLOW_PATTERNS = (
    ("INTERNAL_WORKFLOW_MARKER", re.compile("|".join(re.escape(t) for t in INTERNAL_WORKFLOW_TOKENS))),
    ("INTERNAL_CLASSIFICATION", re.compile(r'"classifi' + r'cation"\s*:\s*"INTERNAL' + r'_ONLY"')),
)

# ---------------------------------------------------------------------------
# Rule 5: Personal emails / PII & credentials / secrets
# ---------------------------------------------------------------------------
EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-/])([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
ALLOWED_NON_PII_EMAIL_DOMAINS = frozenset({
    "example.org", "example.com", "example.net", "localhost.invalid",
})
SECRET_PATTERNS = (
    ("POSTGRES_DSN", re.compile(r"post" + r"gres(?:ql)?://[^\s\"'<>]+", re.IGNORECASE)),
    ("PGPASSWORD_ENV", re.compile(r"\bPGPASS" + r"WORD\s*=", re.IGNORECASE)),
    ("PRIVATE_KEY_PEM", re.compile(r"-----BEG" + r"IN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAK" + r"IA[0-9A-Z]{16}\b")),
    ("GITHUB_PAT", re.compile(r"\b(?:gh" + r"p|gh" + r"o|gh" + r"s|github_" + r"pat)_[A-Za-z0-9_]{20,}\b")),
    ("INLINE_PASSWORD", re.compile(r"(?i)\b(?:db_pass" + r"word|api_sec" + r"ret|client_sec" + r"ret)\s*[:=]\s*['\"]?[^\s'\",;}]{6,}")),
)

# ---------------------------------------------------------------------------
# Rule 8: Scientific conflation (SMN1 vs SMN2 and unsegregated A57 Non-5q)
# ---------------------------------------------------------------------------
SMN1_ENSG = "ENSG00000172062"
SMN2_ENSG = "ENSG00000205571"
SMN_CONFLATION_PATTERNS = (
    ("LITERAL_SMN1_EQ_SMN2", re.compile(r"\bSMN1\s*(?:==|===|=)\s*SMN2\b", re.IGNORECASE)),
    ("SMN1_SWAPPED_TO_SMN2_ENSG", re.compile(rf"\bSMN1\b[^.\n]{{0,40}}\b{SMN2_ENSG}\b")),
    ("SMN2_SWAPPED_TO_SMN1_ENSG", re.compile(rf"\bSMN2\b[^.\n]{{0,40}}\b{SMN1_ENSG}\b")),
)
NON5Q_MARKERS = re.compile(r"\b(?:NCT00004771|SMARD1|IGHMBP2|SBMA)\b", re.IGNORECASE)
FIVEQ_DIRECT_CLAIM = re.compile(r"\b(?:5q[\s-]?SMA|MONDO_0001516)\b", re.IGNORECASE)
NON5Q_SEGREGATION_CONTEXT = re.compile(
    r"\b(?:non[\s-]?5q|segregat\w*|comparator|A57|mimic|distinct|excluded|not\s+5q|cross[\s-]?nmd|related\s+nmd)\b",
    re.IGNORECASE,
)

TEXT_EXTENSIONS = frozenset({
    ".json", ".jsonld", ".md", ".txt", ".csv", ".tsv", ".bib", ".xml", ".html", ".htm",
    ".js", ".cjs", ".mjs", ".ts", ".tsx", ".css", ".py", ".yml", ".yaml", ".cff", ".patch", ".svg",
})


@dataclass
class Violation:
    rule: str
    code: str
    path: str
    line: int
    excerpt: str


def _line_of_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _excerpt(text: str, start: int, end: int, radius: int = 45) -> str:
    lo = max(0, start - radius)
    hi = min(len(text), end + radius)
    return text[lo:hi].replace("\r", " ").replace("\n", " ").strip()[:160]


def _check_json_scientific_invariants(rel_path: str, text: str, bundle_license: str) -> list[Violation]:
    """Structural JSON checks for SMN1!=SMN2, A57 Non-5q segregation, and Track B CC BY-NC isolation."""
    violations: list[Violation] = []
    try:
        obj = json.loads(text)
    except Exception:
        return violations

    def walk(node: object, pointer: str) -> None:
        if isinstance(node, dict):
            sym = str(node.get("symbol") or node.get("gene") or node.get("targetSymbol") or "").upper()
            ensg = str(node.get("ensemblId") or node.get("ensembl_id") or node.get("targetId") or "").upper()
            if sym == "SMN1" and ensg == SMN2_ENSG:
                violations.append(Violation(
                    "SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q",
                    "JSON_SMN1_SWAPPED_ENSEMBL",
                    rel_path,
                    1,
                    f"{pointer}: symbol=SMN1 paired with {SMN2_ENSG}",
                ))
            elif sym == "SMN2" and ensg == SMN1_ENSG:
                violations.append(Violation(
                    "SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q",
                    "JSON_SMN2_SWAPPED_ENSEMBL",
                    rel_path,
                    1,
                    f"{pointer}: symbol=SMN2 paired with {SMN1_ENSG}",
                ))

            disease = str(node.get("disease") or node.get("cohort") or node.get("indication") or "")
            rec_id = str(node.get("nctId") or node.get("id") or node.get("symbol") or node.get("gene") or "")
            seg = node.get("segregated") or node.get("isNon5q") or node.get("non5qSegregated")
            if NON5Q_MARKERS.search(rec_id) and FIVEQ_DIRECT_CLAIM.search(disease) and not seg:
                blob = json.dumps(node, ensure_ascii=False)
                if not NON5Q_SEGREGATION_CONTEXT.search(blob):
                    violations.append(Violation(
                        "SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q",
                        "JSON_UNSEGREGATED_NON5Q_AS_5Q",
                        rel_path,
                        1,
                        f"{pointer}: Non-5q entity {rec_id!r} labeled {disease!r} without segregation",
                    ))

            lic = str(node.get("license") or "")
            if bundle_license in ("mit", "cc-by-4.0") and CC_BY_NC_RE.search(lic):
                is_notice_only = bool(node.get("licenseTrack") == "track_b_mixed_non_commercial" or node.get("derivedNoticeOnly"))
                if not is_notice_only:
                    violations.append(Violation(
                        "CC_BY_NC_KINOME_COMMERCIAL_LEAK",
                        "JSON_CC_BY_NC_IN_COMMERCIAL_BUNDLE",
                        rel_path,
                        1,
                        f"{pointer}: license={lic!r} packaged inside {bundle_license} bundle",
                    ))

            for k, v in node.items():
                walk(v, f"{pointer}.{k}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                walk(item, f"{pointer}[{idx}]")

    walk(obj, "$")
    return violations


def scan_text_content(
    rel_path: str,
    text: str,
    *,
    bundle_license: str = "track_b_aware",
) -> list[Violation]:
    violations: list[Violation] = []

    # Rule 1: AF3 raw content & sealed-key tokens
    for code, rx in AF3_CONTENT_PATTERNS:
        for m in rx.finditer(text):
            violations.append(Violation(RULE_AF3, code, rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))

    # Rule 2: Raw AlphaFold Kinome data leaks & Track B CC BY-NC check
    for m in KINOME_DATA_CONTENT_RE.finditer(text):
        violations.append(Violation("CC_BY_NC_KINOME_COMMERCIAL_LEAK", "KINOME_RAW_PATH_OR_DATASET", rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))
    if bundle_license in ("mit", "cc-by-4.0") and CC_BY_NC_RE.search(text):
        is_explicit_notice = ("Track B" in text and "excluded" in text.lower()) or ("licenseNotices" in text)
        if not is_explicit_notice:
            m = CC_BY_NC_RE.search(text)
            assert m is not None
            violations.append(Violation("CC_BY_NC_KINOME_COMMERCIAL_LEAK", "CC_BY_NC_IN_COMMERCIAL_BUNDLE", rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))

    # Rule 3: Internal local paths
    for code, rx in INTERNAL_PATH_PATTERNS:
        for m in rx.finditer(text):
            violations.append(Violation("INTERNAL_LOCAL_PATH_OR_HOST", code, rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))

    # Rule 4: Internal agent / workflow / ledger leaks
    for code, rx in INTERNAL_WORKFLOW_PATTERNS:
        for m in rx.finditer(text):
            violations.append(Violation("INTERNAL_AGENT_OR_WORKFLOW_LEAK", code, rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))

    # Rule 5: Personal emails & secrets/DSNs
    for m in EMAIL_RE.finditer(text):
        addr = m.group(1)
        domain = addr.rsplit("@", 1)[-1].lower()
        if domain in ALLOWED_NON_PII_EMAIL_DOMAINS:
            continue
        violations.append(Violation("EMAIL_PII_OR_CREDENTIAL_SECRET", "PERSONAL_EMAIL_PII", rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))
    for code, rx in SECRET_PATTERNS:
        for m in rx.finditer(text):
            violations.append(Violation("EMAIL_PII_OR_CREDENTIAL_SECRET", code, rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))

    # Rule 6: Forbidden legacy tokens (hex-decoded)
    for m in LEGACY_RE.finditer(text):
        violations.append(Violation("FORBIDDEN_LEGACY_TOKENS", "FORBIDDEN_LEGACY_TOKEN", rel_path, _line_of_offset(text, m.start()), f"redacted_match_len={len(m.group(0))}"))

    # Rule 7: Oncology cross-project leak (hex-decoded)
    for m in ONCOLOGY_RE.finditer(text):
        violations.append(Violation("ONCOLOGY_CROSS_PROJECT_LEAK", "ONCOLOGY_TOKEN_LEAK", rel_path, _line_of_offset(text, m.start()), f"redacted_match_len={len(m.group(0))}"))

    # Rule 8: SMN1/SMN2 paralog conflation & unsegregated Non-5q conflation
    for code, rx in SMN_CONFLATION_PATTERNS:
        for m in rx.finditer(text):
            violations.append(Violation("SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q", code, rel_path, _line_of_offset(text, m.start()), _excerpt(text, m.start(), m.end())))

    if not rel_path.lower().endswith(".json"):
        for lineno, line in enumerate(text.splitlines(), start=1):
            if NON5Q_MARKERS.search(line) and FIVEQ_DIRECT_CLAIM.search(line):
                if not NON5Q_SEGREGATION_CONTEXT.search(line):
                    violations.append(Violation(
                        "SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q",
                        "UNSEGREGATED_NON5Q_AS_5Q_TEXT",
                        rel_path,
                        lineno,
                        line.strip()[:160],
                    ))
    else:
        violations.extend(_check_json_scientific_invariants(rel_path, text, bundle_license))

    return violations


def scan_filename_rules(rel_path: str) -> list[Violation]:
    violations: list[Violation] = []
    lower = rel_path.replace("\\", "/").lower()
    name = lower.rsplit("/", 1)[-1]
    ext = pathlib.PurePosixPath(name).suffix.lower()

    if (
        ext in FORBIDDEN_AF3_EXTENSIONS
        or name in FORBIDDEN_AF3_FILENAMES
        or FORBIDDEN_AF3_FILENAME_RE.search(name)
        or "/af3_raw/" in f"/{lower}"
    ):
        violations.append(Violation(RULE_AF3, "FORBIDDEN_AF3_FILE_ARTIFACT", rel_path, 0, f"Forbidden private AF3/weight artifact: {name}"))

    if KINOME_PATH_RE.search(lower):
        violations.append(Violation("CC_BY_NC_KINOME_COMMERCIAL_LEAK", "FORBIDDEN_KINOME_FILE_PATH", rel_path, 0, f"Raw AlphaFold Kinome path/file in public bundle: {rel_path}"))

    if _SEALED_TOK.lower() in lower:
        violations.append(Violation(RULE_AF3, _SEALED_TOK + "_FILENAME", rel_path, 0, f"Sealed key file artifact: {rel_path}"))

    if any(name == tok.lower() or (tok.endswith("_") and name.startswith(tok.lower())) for tok in INTERNAL_WORKFLOW_TOKENS):
        violations.append(Violation("INTERNAL_AGENT_OR_WORKFLOW_LEAK", "INTERNAL_WORKFLOW_FILENAME", rel_path, 0, f"Internal workflow file in public staging tree: {rel_path}"))

    return violations


def scan_paths(
    targets: Iterable[pathlib.Path],
    *,
    bundle_license: str = "track_b_aware",
) -> dict:
    files_scanned = 0
    zip_entries_scanned = 0
    violations: list[Violation] = []
    target_summaries: list[dict] = []

    for raw_target in targets:
        target = raw_target.resolve()
        if not target.exists():
            violations.append(Violation("INPUT_ERROR", "TARGET_NOT_FOUND", str(target), 0, "Target path does not exist"))
            continue

        t_files = 0
        t_zip = 0
        t_start_v = len(violations)

        if target.is_file():
            candidates = [target]
        else:
            candidates = sorted(
                p for p in target.rglob("*")
                if p.is_file() and ".git" not in p.relative_to(target).parts
            )

        for p in candidates:
            rel = p.name if target.is_file() else p.relative_to(target).as_posix()
            display_path = f"{target.name}/{rel}" if target.is_dir() else p.name
            t_files += 1
            files_scanned += 1

            violations.extend(scan_filename_rules(display_path))

            if p.suffix.lower() == ".zip":
                try:
                    with zipfile.ZipFile(p, "r") as zf:
                        for info in zf.infolist():
                            if info.is_dir():
                                continue
                            t_zip += 1
                            zip_entries_scanned += 1
                            zrel = f"{display_path}!{info.filename}"
                            violations.extend(scan_filename_rules(zrel))
                            zext = pathlib.PurePosixPath(info.filename).suffix.lower()
                            if zext in TEXT_EXTENSIONS:
                                ztext = zf.read(info.filename).decode("utf-8", errors="replace")
                                violations.extend(scan_text_content(zrel, ztext, bundle_license=bundle_license))
                except zipfile.BadZipFile as exc:
                    violations.append(Violation("INPUT_ERROR", "BAD_ZIP_ARCHIVE", display_path, 0, str(exc)))
                continue

            if p.suffix.lower() in TEXT_EXTENSIONS:
                text = p.read_text(encoding="utf-8", errors="replace")
                violations.extend(scan_text_content(display_path, text, bundle_license=bundle_license))

        t_viols = violations[t_start_v:]
        by_rule: dict[str, int] = {}
        for v in t_viols:
            by_rule[v.rule] = by_rule.get(v.rule, 0) + 1
        target_summaries.append({
            "target": target.name,
            "files_scanned": t_files,
            "zip_entries_scanned": t_zip,
            "violation_count": len(t_viols),
            "verdict": "PASS" if len(t_viols) == 0 else "BLOCKED",
            "by_rule": by_rule,
        })

    by_rule_total: dict[str, int] = {}
    for v in violations:
        by_rule_total[v.rule] = by_rule_total.get(v.rule, 0) + 1

    return {
        "schema": "sma_web02_public_export_firewall_report_v1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bundle_license_mode": bundle_license,
        "files_scanned": files_scanned,
        "zip_entries_scanned": zip_entries_scanned,
        "total_violations": len(violations),
        "verdict": "PASS" if len(violations) == 0 else "FAIL_BLOCKED",
        "by_rule": by_rule_total,
        "targets": target_summaries,
        "violations": [asdict(v) for v in violations],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="F484/F485 Public Export Firewall for SMA Web & GitHub Bundles")
    parser.add_argument("paths", nargs="+", type=pathlib.Path, help="Files or staging directories to scan")
    parser.add_argument(
        "--bundle-license",
        choices=("track_b_aware", "mit", "cc-by-4.0"),
        default="track_b_aware",
        help="Target bundle license mode (mit / cc-by-4.0 enforces strict zero Track B non-commercial payloads outside explicit excluded notices)",
    )
    parser.add_argument("--json-out", type=pathlib.Path, help="Optional path to write JSON report (LF-only)")
    args = parser.parse_args(argv)

    report = scan_paths(args.paths, bundle_license=args.bundle_license)
    payload = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(payload, encoding="utf-8", newline="\n")
    print(json.dumps({
        "verdict": report["verdict"],
        "files_scanned": report["files_scanned"],
        "zip_entries_scanned": report["zip_entries_scanned"],
        "total_violations": report["total_violations"],
        "by_rule": report["by_rule"],
        "targets": report["targets"],
    }, indent=2, ensure_ascii=False))
    return 0 if report["total_violations"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
