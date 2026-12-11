"""Tests of the new audit utility, not the historical Project N experiments."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "witness_audit.py"
MODULE = runpy.run_path(str(TOOL))
analyze = MODULE["analyze"]
demo_input = MODULE["demo_input"]
InputError = MODULE["InputError"]
load_input = MODULE["load_input"]

W = "eligible-unsigned-relay-unreviewed"
N = "eligible-unsigned-direct-unreviewed"
P = "eligible-unsigned-express-unreviewed"
R = "eligible-unsigned-relay-reviewed"
A = "implementation_one"
B = "implementation_two"


def row(d, cid):
    return next(x for x in d["cases"] if x["id"] == cid)


def verdict(d, cid, pred, value):
    row(d, cid)["verdicts"][pred] = value


def result(d, cid):
    return analyze(d)["diagnostic_cases_results"][cid]


class WitnessAuditTests(unittest.TestCase):
    def setUp(self):
        self.d = demo_input()

    def test_generated_input_matches_packaged_example(self):
        expected = json.loads((ROOT / "examples" / "synthetic_verdicts.json").read_text())
        self.assertEqual(self.d, expected)
        self.assertEqual(len(self.d["cases"]), 24)

    def test_finite_agreement(self):
        r = analyze(self.d)
        self.assertEqual((r["agreement_cases"], r["diagnostic_cases"]), (19, 5))
        self.assertEqual(r["finite_agreement"]["status"], "PASS")
        self.assertEqual(r["finite_agreement"]["per_artifact"][A]["known_comparisons"], 19)

    def test_proxy_witness_does_not_transfer(self):
        r = result(self.d, P)
        self.assertEqual(r["diagnostic_separation"], "PASS")
        self.assertEqual(r["all_artifacts_separated"], "FAIL")
        self.assertEqual(r["non_transfer_to_every_artifact"], "PASS")

    def test_family_certificate_and_actual_separation(self):
        r = analyze(self.d)
        self.assertEqual(r["family_certified_and_artifact_separating"], [W])
        self.assertEqual(r["diagnostic_cases_results"][W]["direction_if_separated"], "false_acceptance")
        self.assertEqual(r["pairs"][0]["qualified_family_pair"], "PASS")

    def test_certificate_not_necessary_for_observed_separation(self):
        r = result(self.d, R)
        self.assertEqual(r["family_certificate"], "FAIL")
        self.assertEqual(r["all_artifacts_separated"], "PASS")

    def test_certificate_does_not_imply_artifact_separation(self):
        verdict(self.d, W, A, "reject")
        r = result(self.d, W)
        self.assertEqual(r["family_certificate"], "PASS")
        self.assertEqual(r["all_artifacts_separated"], "FAIL")
        self.assertEqual(analyze(self.d)["pairs"][0]["qualified_family_pair"], "FAIL")

    def test_missing_artifact_never_certifies_transfer(self):
        for status in ("missing", "error", "timeout", "indeterminate"):
            with self.subTest(status=status):
                d = copy.deepcopy(self.d)
                verdict(d, W, A, status)
                r = result(d, W)
                self.assertEqual(r["family_certificate"], "PASS")
                self.assertEqual(r["all_artifacts_separated"], "UNRESOLVED")
                self.assertEqual(r["unresolved_verdicts"][A], status)
                self.assertEqual(analyze(d)["pairs"][0]["qualified_family_pair"], "UNRESOLVED")

    def test_missing_family_member_never_certifies(self):
        verdict(self.d, W, "review_reading", "timeout")
        self.assertEqual(result(self.d, W)["family_certificate"], "UNRESOLVED")
        self.assertEqual(result(self.d, W)["all_artifacts_separated"], "PASS")

    def test_missing_reference_never_certifies(self):
        verdict(self.d, W, "reference", "missing")
        r = result(self.d, W)
        self.assertEqual(r["direction_if_separated"], "unknown")
        self.assertEqual(r["family_certificate"], "UNRESOLVED")
        self.assertEqual(r["all_artifacts_separated"], "UNRESOLVED")

    def test_known_failure_dominates_unknown(self):
        verdict(self.d, W, A, "missing")
        verdict(self.d, W, B, "reject")
        self.assertEqual(result(self.d, W)["all_artifacts_separated"], "FAIL")

    def test_missing_baseline_is_not_equivalence(self):
        cid = self.d["agreement_domain"][0]
        verdict(self.d, cid, A, "missing")
        r = analyze(self.d)["finite_agreement"]
        self.assertEqual(r["status"], "UNRESOLVED")
        self.assertEqual(r["per_artifact"][A]["unresolved"], [cid])
        self.assertEqual(r["per_artifact"][A]["known_comparisons"], 18)

    def test_baseline_disagreement_is_detected(self):
        cid = self.d["agreement_domain"][0]
        verdict(self.d, cid, A, "accept")
        r = analyze(self.d)["finite_agreement"]
        self.assertEqual(r["status"], "FAIL")
        self.assertEqual(r["per_artifact"][A]["mismatches"], [cid])

    def test_reconstruction_is_family_and_roster_relative(self):
        r = analyze(self.d)["reconstruction_consistency_on_diagnostic_domain"][A]
        self.assertEqual(r["relay_reading"]["status"], "PASS")
        self.assertEqual(r["review_reading"]["mismatches"], [R])
        self.assertEqual(r["express_reading"]["mismatches"], ["eligible-unsigned-express-reviewed"])
        verdict(self.d, R, A, "missing")
        self.assertEqual(analyze(self.d)["reconstruction_consistency_on_diagnostic_domain"][A]["relay_reading"]["status"], "UNRESOLVED")

    def test_preserved_feature_mismatch_rejects_pair(self):
        row(self.d, N)["features"]["signed"] = True
        p = analyze(self.d)["pairs"][0]
        self.assertEqual(p["violated_preserve"], ["signed"])
        self.assertEqual(p["declared_controls"], "FAIL")
        self.assertEqual(p["qualified_family_pair"], "FAIL")

    def test_type_mismatch_is_not_feature_equality(self):
        row(self.d, N)["features"]["eligible"] = 1
        self.assertEqual(analyze(self.d)["pairs"][0]["violated_preserve"], ["eligible"])

    def test_vary_field_must_actually_change(self):
        row(self.d, N)["features"]["channel"] = "relay"
        self.assertEqual(analyze(self.d)["pairs"][0]["violated_vary"], ["channel"])

    def test_numeric_or_boolean_representation_is_not_variation(self):
        for old, new in ((1, 1.0), (True, 1)):
            with self.subTest(old=old, new=new):
                d = copy.deepcopy(self.d)
                row(d, W)["features"]["channel"] = old
                row(d, N)["features"]["channel"] = new
                p = analyze(d)["pairs"][0]
                self.assertEqual(p["violated_vary"], ["channel"])
                self.assertEqual(p["qualified_family_pair"], "FAIL")

    def test_target_and_faulty_verdict_controls(self):
        for pred in ("reference", "faulty"):
            d = copy.deepcopy(self.d)
            old = row(d, N)["verdicts"][pred]
            verdict(d, N, pred, "reject" if old == "accept" else "accept")
            self.assertEqual(analyze(d)["pairs"][0]["declared_controls"], "FAIL")

    def test_unknown_faulty_verdict_is_unresolved_pair(self):
        verdict(self.d, N, "faulty", "error")
        p = analyze(self.d)["pairs"][0]
        self.assertEqual(p["declared_controls"], "UNRESOLVED")
        self.assertEqual(p["qualified_family_pair"], "UNRESOLVED")

    def test_counterpart_without_flip_rejects_pair(self):
        verdict(self.d, N, A, "accept")
        p = analyze(self.d)["pairs"][0]
        self.assertEqual(p["declared_controls"], "PASS")
        self.assertEqual(p["all_artifacts_flip_to_target"], "FAIL")
        self.assertEqual(p["qualified_family_pair"], "FAIL")

    def test_false_rejection_direction(self):
        # Complement all known verdicts: the logical comparison stays valid,
        # but a target-relative disagreement is now a false rejection.
        for r in self.d["cases"]:
            r["verdicts"] = {k: "reject" if v == "accept" else "accept" for k, v in r["verdicts"].items()}
        r = result(self.d, W)
        self.assertEqual(r["direction_if_separated"], "false_rejection")
        self.assertEqual(r["family_certificate"], "PASS")
        self.assertEqual(analyze(self.d)["pairs"][0]["qualified_family_pair"], "PASS")

    def test_invalid_inputs(self):
        mutations = [
            ("duplicate case", lambda d: d["cases"].append(copy.deepcopy(d["cases"][0]))),
            ("overlap", lambda d: d["agreement_domain"].append(W)),
            ("unassigned case", lambda d: d["diagnostic_domain"].remove(R)),
            ("empty baseline", lambda d: d.update(agreement_domain=[])),
            ("empty family", lambda d: d.update(family=[])),
            ("diagnostic absent", lambda d: d["family"].remove("proxy")),
            ("duplicate role", lambda d: d["artifacts"].append("proxy")),
            ("invalid verdict", lambda d: verdict(d, W, A, "pass")),
            ("missing verdict column", lambda d: row(d, W)["verdicts"].pop(A)),
            ("unrecognized verdict column", lambda d: verdict(d, W, "invented", "accept")),
            ("unknown pair case", lambda d: d["pairs"][0].update(counterpart="unknown")),
            ("same pair case", lambda d: d["pairs"][0].update(counterpart=W)),
            ("unaccounted feature", lambda d: d["pairs"][0]["preserve"].remove("signed")),
            ("overlap controls", lambda d: d["pairs"][0]["preserve"].append("channel")),
            ("non-scalar feature", lambda d: row(d, W)["features"].update(signed=[])),
            ("non-finite feature", lambda d: row(d, W)["features"].update(signed=float("inf"))),
            ("unsupported schema", lambda d: d.update(schema_version=True)),
        ]
        for label, mutate in mutations:
            with self.subTest(label=label):
                d = copy.deepcopy(self.d)
                mutate(d)
                with self.assertRaises(InputError):
                    analyze(d)

    def test_strict_json_rejects_duplicate_and_nonfinite(self):
        for raw in ('{"a": 1, "a": 2}', '{"a": NaN}', '{"a": Infinity}'):
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "bad.json"
                p.write_text(raw)
                with self.assertRaises(InputError):
                    load_input(p)

    def test_user_input_cli_is_unattested(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", str(TOOL), "analyze", str(ROOT / "examples" / "synthetic_verdicts.json"), "--json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual(r["evidence_kind"], "USER_SUPPLIED_VERDICTS_UNATTESTED")
        self.assertEqual(r["family_certified_and_artifact_separating"], [W])
        self.assertEqual(r["input_sha256_canonical_json"], analyze(self.d)["input_sha256_canonical_json"])

    def test_demo_cli_executes_with_explicit_scope(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", str(TOOL), "demo", "--json"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual(r["evidence_kind"], "SYNTHETIC_EXECUTABLE_EXAMPLE")
        self.assertEqual(r["pairs"][0]["qualified_family_pair"], "PASS")

    def test_invalid_cli_returns_nonzero(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text('{}')
            r = subprocess.run([sys.executable, "-I", "-S", "-B", str(TOOL), "analyze", str(p)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("Invalid input", r.stderr)


if __name__ == "__main__":
    unittest.main()
