#!/usr/bin/env python3
"""Unit test suite for WEB-02 F484/F485 Public Export Firewall (run via `python -B -m unittest`).

Track B non-commercial assets are excluded from MIT / CC BY 4.0 release bundles.
All synthetic trap payloads below are assembled dynamically at runtime so this test file
itself remains free of literal secret/path triggers.
"""

from __future__ import annotations

import io
import json
import pathlib
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout

import web02_public_export_firewall as fw


class TestWeb02PublicExportFirewall(unittest.TestCase):
    def _scan_dir(self, files: dict[str, str | bytes], *, bundle_license: str = "track_b_aware") -> dict:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            for rel, content in files.items():
                dst = root / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(content, bytes):
                    dst.write_bytes(content)
                else:
                    dst.write_text(content, encoding="utf-8", newline="\n")
            return fw.scan_paths([root], bundle_license=bundle_license)

    def test_01_clean_public_bundle_passes(self) -> None:
        rep = self._scan_dir({
            "SMA-Axis-Index.json": json.dumps({
                "version": "axis-dossiers-en-v159",
                "axes": [{
                    "id": "A07",
                    "licenseTrack": "track_b_mixed_non_commercial",
                    "licenseNotices": [
                        "Track B Non-Commercial License Notice (AlphaFold Kinome): CC BY-NC 4.0 non-commercial research use only; raw files excluded."
                    ],
                }],
            }),
            "targets.json": json.dumps([
                {"symbol": "SMN1", "ensemblId": fw.SMN1_ENSG, "disease": "5q-SMA"},
                {"symbol": "SMN2", "ensemblId": fw.SMN2_ENSG, "disease": "5q-SMA"},
                {"symbol": "IGHMBP2", "disease": "5q-SMA comparator (non-5q SMARD1 segregated, A57)", "non5qSegregated": True},
            ]),
            "README.md": "Public SMA research metadata (CC BY 4.0). Contact via public GitHub issues.\n",
        })
        self.assertEqual(rep["verdict"], "PASS")
        self.assertEqual(rep["total_violations"], 0)

    def test_02_blocks_af3_raw_cif_file(self) -> None:
        cif_body = "data_pred\n_atom_" + "site.group_PDB ATOM\n"
        rep = self._scan_dir({"models/pred_model_0.cif": cif_body})
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertIn(fw.RULE_AF3, rep["by_rule"])

    def test_03_blocks_af3_weights_and_summary_confidences(self) -> None:
        rep = self._scan_dir({
            "weights/af3_params.safetensors": b"\x00\x01\x02",
            "run1/summary_confidences.json": '{"iptm": 0.88}',
        })
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertGreaterEqual(rep["by_rule"].get(fw.RULE_AF3, 0), 2)

    def test_04_blocks_sealed_key_token(self) -> None:
        payload = json.dumps({"key": "SEALED" + "_KEY_99"})
        rep = self._scan_dir({"config.json": payload})
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertIn(fw.RULE_AF3, rep["by_rule"])

    def test_05_blocks_raw_af3_zip_payload(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            zpath = pathlib.Path(td) / "bundle.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("nested/raw_model.mmcif", "_atom_" + "site.Cartn_x 1.23\n")
            rep = fw.scan_paths([pathlib.Path(td)])
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertIn(fw.RULE_AF3, rep["by_rule"])

    def test_06_blocks_raw_kinome_file_and_path(self) -> None:
        rel = "06_AlphaFold_" + "Kinome/kinome_raw_pairs.tsv"
        rep = self._scan_dir({rel: "kinase\tsubstrate\tprob\n"})
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertIn("CC_BY_NC_KINOME_COMMERCIAL_LEAK", rep["by_rule"])

    def test_07_blocks_cc_by_nc_payload_in_mit_bundle(self) -> None:
        nc_lic = "CC " + "BY-NC 4.0"
        rep = self._scan_dir(
            {"dataset.json": json.dumps({"name": "kinome_scores", "license": nc_lic})},
            bundle_license="mit",
        )
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertIn("CC_BY_NC_KINOME_COMMERCIAL_LEAK", rep["by_rule"])

    def test_08_blocks_windows_and_linux_local_paths(self) -> None:
        win_path = "C:\\" + "Users\\alice\\work\\file.md\n"
        lin_path = "Read /ho" + "me/researcher/backend/.env and /mn" + "t/archive/x\n"
        rep = self._scan_dir({
            "doc1.md": "See " + win_path,
            "doc2.md": lin_path,
        })
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertGreaterEqual(rep["by_rule"].get("INTERNAL_LOCAL_PATH_OR_HOST", 0), 3)

    def test_09_blocks_internal_workflow_and_agent_markers(self) -> None:
        t0, t1, t3 = fw.INTERNAL_WORKFLOW_TOKENS[0], fw.INTERNAL_WORKFLOW_TOKENS[1], fw.INTERNAL_WORKFLOW_TOKENS[3]
        cls_json = json.dumps({"classification": "INTERNAL" + "_ONLY"})
        rep = self._scan_dir({
            "notes.md": f"Check {t0} and {t1}DEMO and {t3}\n",
            "private.json": cls_json,
        })
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertGreaterEqual(rep["by_rule"].get("INTERNAL_AGENT_OR_WORKFLOW_LEAK", 0), 4)

    def test_10_blocks_personal_emails_and_allows_example_domain(self) -> None:
        synth_email = "researcher.name" + "@" + "university.edu"
        rep_bad = self._scan_dir({"authors.json": json.dumps({"contact": synth_email})})
        self.assertEqual(rep_bad["verdict"], "FAIL_BLOCKED")
        self.assertIn("EMAIL_PII_OR_CREDENTIAL_SECRET", rep_bad["by_rule"])

        rep_ok = self._scan_dir({"docs.md": "Use @tanstack/react-query and user@example.org for placeholders.\n"})
        self.assertEqual(rep_ok["verdict"], "PASS")

    def test_11_blocks_postgres_dsn_and_secrets(self) -> None:
        dsn = "post" + "gresql://demo:examplepass@127.0.0.1:5432/demo_db\n"
        pem = "-----BEG" + "IN PRIVATE KEY-----\nTEST\n"
        rep = self._scan_dir({
            "env.txt": dsn,
            "key.txt": pem,
        })
        self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
        self.assertGreaterEqual(rep["by_rule"].get("EMAIL_PII_OR_CREDENTIAL_SECRET", 0), 2)

    def test_12_blocks_forbidden_legacy_tokens_via_hex_list(self) -> None:
        for tok in fw.LEGACY_TOKENS:
            rep = self._scan_dir({"report.md": f"Legacy field {tok} appeared here.\n"})
            self.assertEqual(rep["verdict"], "FAIL_BLOCKED", f"Failed to block legacy token len={len(tok)}")
            self.assertIn("FORBIDDEN_LEGACY_TOKENS", rep["by_rule"])

    def test_13_blocks_oncology_cross_project_tokens_via_hex_list(self) -> None:
        for tok in fw.ONCOLOGY_TOKENS:
            rep = self._scan_dir({"genes.tsv": f"gene\tnote\n{tok}\tleaked\n"})
            self.assertEqual(rep["verdict"], "FAIL_BLOCKED", f"Failed to block oncology token len={len(tok)}")
            self.assertIn("ONCOLOGY_CROSS_PROJECT_LEAK", rep["by_rule"])

    def test_14_blocks_smn1_eq_smn2_conflation(self) -> None:
        eq_note = "Assuming SMN1 " + "== SMN2 for scoring.\n"
        rep_txt = self._scan_dir({"note.md": eq_note})
        self.assertEqual(rep_txt["verdict"], "FAIL_BLOCKED")
        self.assertIn("SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q", rep_txt["by_rule"])

        rep_json = self._scan_dir({
            "targets.json": json.dumps({"symbol": "SMN1", "ensemblId": fw.SMN2_ENSG}),
        })
        self.assertEqual(rep_json["verdict"], "FAIL_BLOCKED")
        self.assertIn("SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q", rep_json["by_rule"])

    def test_15_blocks_unsegregated_non5q_conflation_and_allows_segregated(self) -> None:
        disease_5q = "5q-" + "SMA"
        rep_bad = self._scan_dir({
            "trials.json": json.dumps({"nctId": "NCT00004771", "disease": disease_5q}),
            "prose.md": f"IGHMBP2 is a primary {disease_5q} trial endpoint.\n",
        })
        self.assertEqual(rep_bad["verdict"], "FAIL_BLOCKED")
        self.assertGreaterEqual(rep_bad["by_rule"].get("SCIENTIFIC_CONFLATION_SMN1_SMN2_OR_A57_NON5Q", 0), 2)

        rep_ok = self._scan_dir({
            "trials.json": json.dumps({"nctId": "NCT00004771", "disease": "5q-SMA non-5q SBMA comparator", "non5qSegregated": True}),
            "prose.md": "IGHMBP2 (SMARD1, A57 non-5q segregated comparator) is distinct from 5q-SMA.\n",
        })
        self.assertEqual(rep_ok["verdict"], "PASS")

    def test_16_cli_exit_codes_zero_vs_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p_ok = pathlib.Path(td) / "ok"
            p_ok.mkdir()
            (p_ok / "clean.json").write_text('{"status":"ok"}\n', encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(fw.main([str(p_ok)]), 0)

            p_bad = pathlib.Path(td) / "bad"
            p_bad.mkdir()
            (p_bad / "leak.txt").write_text("SEALED" + "_KEY=123\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertNotEqual(fw.main([str(p_bad)]), 0)

    def test_17_blocks_prefixed_af3_v3_outputs_standalone_and_zip(self) -> None:
        prefixed_names = (
            "fold_t5_summary_confidences.json",
            "fold_job_summary_confidences_0.json",
            "candidate_summary_confidences.json",
            "fold_job_full_data_0.json",
            "fold_job_confidences.json",
            "fold_job_ranking_scores.csv",
            "myjob-af3_input.json",
        )
        for fname in prefixed_names:
            with tempfile.TemporaryDirectory() as td:
                p = pathlib.Path(td) / fname
                p.write_text('{"iptm": 0.85}\n', encoding="utf-8")
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(fw.main([str(pathlib.Path(td))]), 2, f"Expected rc=2 for {fname}")

        with tempfile.TemporaryDirectory() as td:
            zpath = pathlib.Path(td) / "af3_bundle.zip"
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("nested/fold_job_summary_confidences_0.json", '{"iptm": 0.82}\n')
                zf.writestr("nested/fold_job_full_data_0.json", '{"ptm": 0.77}\n')
            rep = fw.scan_paths([pathlib.Path(td)])
            self.assertEqual(rep["verdict"], "FAIL_BLOCKED")
            self.assertGreaterEqual(rep["by_rule"].get(fw.RULE_AF3, 0), 2)


if __name__ == "__main__":
    unittest.main()
