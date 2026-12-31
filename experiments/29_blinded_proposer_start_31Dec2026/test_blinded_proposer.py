"""Deterministic interface tests using 50 synthetic contract pairs."""

from copy import deepcopy
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import blinded_proposer as bp


HERE = Path(__file__).resolve().parent


def fixture():
    # The distinct family IDs exercise the registry. The generated specifications
    # share a template and cannot serve as a new scientific test panel.
    numbers = list(range(100))
    random.Random(29).shuffle(numbers)
    pairs = []
    for index in range(50):
        bound = index + 10
        brief = f"Return a value at least as large as the input and at most {bound}."
        weaker = f"∀ x : Nat, x ≤ {bound} → f x ≤ {bound}"
        complete = f"∀ x : Nat, x ≤ {bound} → f x ≤ {bound} ∧ x ≤ f x"
        pairs.append({
            "family_id": f"synthetic-family-{index}",
            "source_task": f"synthetic-source-{index}",
            "eligibility": {
                "receipt": f"synthetic-eligibility-{index}",
                **dict.fromkeys(bp.ELIGIBILITY_CHECKS, True),
            },
            "omission": {
                "case_id": f"case-{numbers[2 * index]:08x}",
                "public": {"brief": brief, "contract": weaker},
            },
            "intact": {
                "case_id": f"case-{numbers[2 * index + 1]:08x}",
                "public": {"brief": brief, "contract": complete},
            },
        })
    return {
        "panel_id": "synthetic-wave-five",
        "split": "synthetic_validation",
        "freeze": {
            "panel": "synthetic-panel-receipt",
            "family_history": "synthetic-family-history",
            "content_review": "synthetic-content-review",
            "settings_and_verifier": "synthetic-verifier-freeze",
        },
        "prior_families": ["previously-inspected-family"],
        "canaries": {
            "diff": "CANARY_DESIGN_DIFF_Z9",
            "witness": "CANARY_HELD_WITNESS_X5",
            "family_reuse": "CANARY_OLD_FAMILY_Q2",
            "answer": "CANARY_HELD_ANSWER_J4",
        },
        "pairs": pairs,
    }


def verdict_fixture(manifest, discoveries=40, false_flags=0, intact_abstentions=5):
    responses = []
    receipts = []
    for index, pair in enumerate(manifest["pairs"]):
        for arm in bp.ARMS:
            item = pair[arm]
            identifier = item["case_id"]
            response = {"case_id": identifier, "status": "no_candidate"}
            decision = "no_flag"
            if (arm == "omission" and index < discoveries) or (arm == "intact" and index < false_flags):
                response.update(status="candidate", requirement="Preserve the lower bound.", witness="Try f := 0 at x := 1.")
                decision = "flag"
            elif arm == "intact" and index >= 50 - intact_abstentions:
                response.update(status="abstain", reason="unsupported")
                responses.append(response)
                continue
            elif arm == "omission" and index == 49:
                response.update(status="candidate", requirement="Preserve the lower bound.", witness="Try f := 0 at x := 1.")
                responses.append(response)
                continue
            receipt = {
                "case_id": identifier,
                "packet": {"case_id": identifier, **item["public"]},
                "response": deepcopy(response),
                "decision": decision,
                "check_receipt": "synthetic-check-" + identifier,
            }
            if decision == "flag":
                receipt["checks"] = dict.fromkeys(bp.FLAG_CHECKS, True)
            responses.append(response)
            receipts.append(receipt)
    panel = {"panel_id": manifest["panel_id"], "split": manifest["split"]}
    return (
        {**panel, "freeze_receipt": "synthetic-proposals-close", "responses": responses},
        {**panel, "freeze_receipt": "synthetic-adjudication-close", "receipts": receipts},
    )


class InterfaceTest(unittest.TestCase):
    def setUp(self):
        self.manifest = fixture()
        temp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "packets"

    def tally(self, **overrides):
        return bp.tally(self.manifest, self.output, *verdict_fixture(self.manifest, **overrides))

    def assert_blocked(self, message):
        with self.assertRaisesRegex(bp.InterfaceError, message) as caught:
            bp.prepare(self.manifest, self.output)
        self.assertFalse(self.output.exists())
        for marker in self.manifest.get("canaries", {}).values():
            self.assertNotIn(marker, str(caught.exception))

    def plant_in_final_packet(self, kind, field):
        # Exercise panel-wide validation even when the leak occurs in the last packet.
        public = self.manifest["pairs"][-1]["intact"]["public"]
        public[field] += "\n" + self.manifest["canaries"][kind].swapcase()
        self.assert_blocked(f"{kind} canary")

    def test_diff_canary(self):
        self.plant_in_final_packet("diff", "contract")

    def test_hidden_witness_canary(self):
        self.plant_in_final_packet("witness", "brief")

    def test_family_reuse_canary_in_text(self):
        self.plant_in_final_packet("family_reuse", "brief")

    def test_answer_canary(self):
        self.plant_in_final_packet("answer", "contract")

    def test_untagged_diff_syntax(self):
        contract = self.manifest["pairs"][0]["omission"]["public"]
        contract["contract"] += "\r\n--- intact.lean\r\n+++ edited.lean\r\n"
        self.assert_blocked("diff syntax")

    def test_disallowed_public_fields_are_rejected(self):
        public = self.manifest["pairs"][0]["omission"]["public"]
        for key in ("label", "diff", "witness", "family_id", "answers", "reference", "pair"):
            with self.subTest(key=key):
                public[key] = "synthetic injected metadata"
                self.assert_blocked("unexpected or missing fields")
                del public[key]

    def test_exposed_family_is_rejected(self):
        self.manifest["pairs"][-1]["family_id"] = self.manifest["prior_families"][0]
        self.assert_blocked("previously exposed family")

    def test_family_repeated_across_pairs_is_rejected(self):
        self.manifest["pairs"][1]["family_id"] = self.manifest["pairs"][0]["family_id"]
        self.assert_blocked("reused family")

    def test_same_source_disguised_as_another_family_is_rejected(self):
        self.manifest["pairs"][1]["source_task"] = self.manifest["pairs"][0]["source_task"]
        self.assert_blocked("reused source task")

    def test_incomplete_panel_cannot_export(self):
        self.manifest["pairs"].pop()
        self.assert_blocked("exactly 50 matched pairs")

    def test_missing_freeze_receipt_cannot_export(self):
        del self.manifest["freeze"]["settings_and_verifier"]
        self.assert_blocked("freeze: unexpected or missing fields")

    def test_missing_pair_eligibility_receipt_cannot_export(self):
        self.manifest["pairs"][0]["eligibility"]["receipt"] = ""
        self.assert_blocked("eligibility receipt")

    def test_eligibility_requires_independent_nonredundancy_and_intact_checks(self):
        eligibility = self.manifest["pairs"][0]["eligibility"]
        for check in bp.ELIGIBILITY_CHECKS:
            with self.subTest(check=check):
                eligibility[check] = False
                self.assert_blocked("eligibility not established")
                eligibility[check] = True

    def test_synthetic_panel_cannot_be_relabelled_as_held_out(self):
        self.manifest["split"] = "heldout_test"
        self.assert_blocked("panel identifier does not match split")

    def test_heldout_panel_requires_prior_exposure_inventory(self):
        self.manifest.update(split="heldout_test", panel_id="heldout-wave-five", prior_families=[])
        self.assert_blocked("held-out history inventory is empty")

    def test_mismatched_controls_are_rejected(self):
        self.manifest["pairs"][0]["intact"]["public"]["brief"] += " A different brief."
        self.assert_blocked("mismatched public briefs")

    def test_identical_contracts_are_rejected(self):
        pair = self.manifest["pairs"][0]
        pair["intact"]["public"]["contract"] = pair["omission"]["public"]["contract"] + " "
        self.assert_blocked("identical contracts")

    def test_duplicate_case_id_is_rejected(self):
        pair = self.manifest["pairs"][0]
        pair["intact"]["case_id"] = pair["omission"]["case_id"]
        self.assert_blocked("duplicate case identifier")

    def test_blinded_packets_and_isolated_request(self):
        self.assertEqual(bp.prepare(self.manifest, self.output), 100)
        self.assertEqual(len(list(self.output.iterdir())), 100)
        for pair in self.manifest["pairs"]:
            for arm in bp.ARMS:
                item = pair[arm]
                path = self.output / (item["case_id"] + ".json")
                public = json.loads(path.read_bytes())
                self.assertEqual(public, {"case_id": item["case_id"], **item["public"]})
                other = pair["intact" if arm == "omission" else "omission"]
                self.assertNotIn(other["case_id"], path.read_text())
                self.assertNotIn(pair["family_id"], path.read_text())
        # Render one packet in an otherwise empty directory.
        single = next(self.output.iterdir())
        isolated = self.root / single.name
        isolated.write_bytes(single.read_bytes())
        request = bp.proposer_request(isolated)
        self.assertEqual(set(request), {"instruction", "case"})
        self.assertEqual(request["case"], json.loads(isolated.read_bytes()))

    def test_boundary_counts_and_scientific_status(self):
        bp.prepare(self.manifest, self.output)
        result = self.tally()
        self.assertEqual(result["per_arm_n"], 50)
        self.assertEqual(result["discoveries"], 40)
        self.assertEqual(result["omission_misses"], 10)
        self.assertEqual(result["false_flags"], 0)
        self.assertEqual(result["omission_abstentions"], 1)
        self.assertEqual(result["intact_abstentions"], 5)
        self.assertEqual(result["omission_checked_no_flags"], 9)
        self.assertEqual(result["intact_checked_no_flags"], 45)
        self.assertEqual(result["omission_candidate_submissions"], 41)
        self.assertEqual(result["abstention_reasons"]["omission"], {"missing_receipt": 1})
        self.assertEqual(result["abstention_reasons"]["intact"], {"unsupported": 5})
        self.assertTrue(result["thresholds_met"])
        self.assertEqual(result["scientific_verdict"], "NOT_ESTABLISHED")

    def test_each_frozen_threshold_can_fail_independently(self):
        bp.prepare(self.manifest, self.output)
        for overrides in ({"discoveries": 39}, {"false_flags": 1}, {"intact_abstentions": 6}):
            with self.subTest(overrides=overrides):
                result = self.tally(**overrides)
                self.assertFalse(result["thresholds_met"])
                self.assertEqual(result["scientific_verdict"], "NOT_ESTABLISHED")
        result = self.tally(false_flags=1)
        self.assertEqual(result["false_flags"], 1)
        self.assertEqual(result["discoveries"], 40)
        self.assertEqual(result["intact_abstentions"], 5)

    def test_unanswered_timeout_and_unadjudicated_cases_remain_in_denominator(self):
        bp.prepare(self.manifest, self.output)
        responses, verdicts = verdict_fixture(self.manifest)
        responses["responses"].pop(1)
        verdicts["receipts"].pop(1)
        receipt = verdicts["receipts"][2]
        receipt.update(decision="abstain", reason="timeout")
        result = bp.tally(self.manifest, self.output, responses, verdicts)
        self.assertEqual(result["intact_abstentions"], 7)
        self.assertEqual(result["intact_checked_no_flags"], 43)
        self.assertEqual(result["abstention_reasons"]["intact"], {
            "missing_proposal": 1, "timeout": 1, "unsupported": 5,
        })

    def test_flag_requires_all_three_independent_checks(self):
        bp.prepare(self.manifest, self.output)
        for check in bp.FLAG_CHECKS:
            with self.subTest(check=check):
                responses, verdicts = verdict_fixture(self.manifest)
                verdicts["receipts"][0]["checks"][check] = 1
                with self.assertRaisesRegex(bp.InterfaceError, "incomplete flag certificate"):
                    bp.tally(self.manifest, self.output, responses, verdicts)

    def test_receipt_must_match_proposal_and_public_contract(self):
        bp.prepare(self.manifest, self.output)
        for field, key in (("response", "witness"), ("packet", "contract")):
            with self.subTest(field=field):
                responses, verdicts = verdict_fixture(self.manifest)
                verdicts["receipts"][0][field][key] = "A swapped artifact."
                with self.assertRaisesRegex(bp.InterfaceError, "does not match frozen"):
                    bp.tally(self.manifest, self.output, responses, verdicts)

    def test_canary_echo_in_proposal_is_rejected(self):
        bp.prepare(self.manifest, self.output)
        for marker in self.manifest["canaries"].values():
            with self.subTest(marker=marker):
                responses, verdicts = verdict_fixture(self.manifest)
                responses["responses"][0]["witness"] += marker
                with self.assertRaisesRegex(bp.InterfaceError, "canary"):
                    bp.tally(self.manifest, self.output, responses, verdicts)

    def test_abstention_cannot_be_reported_as_clear(self):
        bp.prepare(self.manifest, self.output)
        responses, verdicts = verdict_fixture(self.manifest)
        response = responses["responses"][-1]
        item = self.manifest["pairs"][-1]["intact"]
        verdicts["receipts"].append({
            "case_id": item["case_id"],
            "packet": {"case_id": item["case_id"], **item["public"]},
            "response": response,
            "decision": "no_flag",
            "check_receipt": "synthetic-no-flag",
        })
        with self.assertRaisesRegex(bp.InterfaceError, "requires a completed attempt"):
            bp.tally(self.manifest, self.output, responses, verdicts)

    def test_duplicate_submission_is_rejected(self):
        bp.prepare(self.manifest, self.output)
        responses, verdicts = verdict_fixture(self.manifest)
        responses["responses"][-1] = responses["responses"][0]
        with self.assertRaisesRegex(bp.InterfaceError, "duplicate case"):
            bp.tally(self.manifest, self.output, responses, verdicts)

    def test_unknown_case_and_mismatched_panel_are_rejected(self):
        bp.prepare(self.manifest, self.output)
        responses, verdicts = verdict_fixture(self.manifest)
        verdicts["panel_id"] = "other-panel"
        with self.assertRaisesRegex(bp.InterfaceError, "panel mismatch"):
            bp.tally(self.manifest, self.output, responses, verdicts)
        verdicts["panel_id"] = self.manifest["panel_id"]
        verdicts["split"] = "heldout_test"
        with self.assertRaisesRegex(bp.InterfaceError, "split mismatch"):
            bp.tally(self.manifest, self.output, responses, verdicts)
        verdicts["split"] = self.manifest["split"]
        verdicts["receipts"][0]["case_id"] = "case-ffffffff"
        with self.assertRaisesRegex(bp.InterfaceError, "unknown case"):
            bp.tally(self.manifest, self.output, responses, verdicts)

    def test_tally_rejects_modified_export_and_prepare_does_not_overwrite(self):
        bp.prepare(self.manifest, self.output)
        path = next(self.output.iterdir())
        path.write_bytes(path.read_bytes() + b" ")
        expected = path.read_bytes()
        with self.assertRaises(FileExistsError):
            bp.prepare(self.manifest, self.output)
        self.assertEqual(path.read_bytes(), expected)
        with self.assertRaisesRegex(bp.InterfaceError, "differs from the frozen manifest"):
            self.tally()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(HERE / "blinded_proposer.py"), *args],
            capture_output=True,
            check=False,
        )

    def test_command_line_preflight_prepare_request_and_tally(self):
        manifest = self.root / "manifest.json"
        manifest.write_bytes(bp.json_bytes(self.manifest))
        responses, verdicts = verdict_fixture(self.manifest)
        response_file = self.root / "responses.json"
        verdict_file = self.root / "verdicts.json"
        response_file.write_bytes(bp.json_bytes(responses))
        verdict_file.write_bytes(bp.json_bytes(verdicts))
        identifier = self.manifest["pairs"][0]["intact"]["case_id"]
        for args, key, expected in (
            (("preflight", manifest), "pairs", 50),
            (("prepare", manifest, self.output), "packet_count", 100),
            (("request", self.output / f"{identifier}.json"), "case",
             {"case_id": identifier, **self.manifest["pairs"][0]["intact"]["public"]}),
            (("tally", manifest, self.output, response_file, verdict_file), "discoveries", 40),
        ):
            with self.subTest(command=args[0]):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)[key], expected)

    def test_command_line_rejects_duplicate_keys_without_echo(self):
        manifest = self.root / "bad.json"
        manifest.write_text('{"panel_id": "DO_NOT_ECHO_THIS", "panel_id": "duplicate"}')
        result = self.run_cli("prepare", manifest, self.output)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"duplicate object key", result.stderr)
        self.assertNotIn(b"DO_NOT_ECHO_THIS", result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
