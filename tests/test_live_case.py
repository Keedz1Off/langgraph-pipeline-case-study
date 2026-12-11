"""False-green regressions for the executable-case runner, no product mocks."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "security"))
spec = importlib.util.spec_from_file_location("live_case", ROOT / "security/run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class LiveCaseGateTests(unittest.TestCase):
    def test_collection_cannot_lose_a_parametrized_variant(self):
        cases = {"x": {"name": "probe[allowed]"}}
        self.assertIn("Reviewed tests missing", runner.collection_issues(cases, ["probe[allowed]", "probe[denied]"])[0])

    def test_new_collection_requires_review(self):
        self.assertTrue(runner.collection_issues({"x": {"name": "new"}}, ["old"]))
        self.assertTrue(runner.collection_issues({}, []))

    def test_reviewed_collection_is_order_independent(self):
        self.assertEqual([], runner.collection_issues({"x": {"name": "b"}, "y": {"name": "a"}}, ["a", "b"]))

    def test_skip_is_review_and_changed_failure_is_not_accepted(self):
        catalog = [{"id": "M", "obligation": "rule", "scope": "fixture", "scenarios": [
            {"id": "P", "kind": "positive", "tests": ["allow"]},
            {"id": "R", "kind": "negative", "tests": ["deny"]}]}]
        for status in ("REVIEW", "FAIL"):
            cases = {"allow": {"name": "allow", "status": "PASS"}, "deny": {"name": "deny", "status": status}}
            rows, issues = runner.verdicts(catalog, cases, [])
            self.assertTrue(issues)
            self.assertEqual(status, rows[0]["status"])

    def test_known_failure_that_starts_passing_is_stale(self):
        _, issues = runner.verdicts([], {"k": {"name": "deny", "status": "PASS"}}, [{"test": "deny"}])
        self.assertTrue(any("Stale known failure" in issue for issue in issues))

    def test_intermittent_observation_needs_explicit_review_and_witness_policy(self):
        case = {"k": {"name": "deny", "status": "PASS"}}
        policy = {"test": "deny", "passing_requires_review": False}
        _, issues = runner.verdicts([], case, [policy])
        self.assertTrue(any("Stale known failure" in issue for issue in issues))
        policy.update(review_reason="Same pinned model produced exact and prefix-only answers; no implementation fix.",
                      observation={"glob": "answer.json", "fields": {"format_prefix_only": True}})
        _, issues = runner.verdicts([], case, [policy])
        self.assertFalse(any("Stale known failure" in issue for issue in issues))

    def test_witness_must_be_in_this_run_and_match_independent_state(self):
        policy = {"observation": {"glob": "effect.json", "fields": {"sink.called": True}}}
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "fresh"
            (run / "observations").mkdir(parents=True)
            (Path(tmp) / "effect.json").write_text(json.dumps({"sink": {"called": True}}))
            self.assertFalse(runner.accepts_observation(policy, run))
            witness = run / "observations/effect.json"
            witness.write_text(json.dumps({"sink": {"called": False}}))
            self.assertFalse(runner.accepts_observation(policy, run))
            witness.write_text(json.dumps({"sink": {"called": True}}))
            self.assertTrue(runner.accepts_observation(policy, run))

    def test_unavailable_git_base_has_no_mutable_pin_fallback(self):
        import subprocess
        error = subprocess.CalledProcessError(128, ["git"])
        with patch.object(runner, "git", side_effect=error):
            with self.assertRaises(subprocess.CalledProcessError):
                runner.base_config("missing", {"subjects": []})

    def test_existing_base_manifest_is_the_source_baseline(self):
        historical = {"subjects": [{"id": "genai", "commit": "old"}], "matrices": []}
        with patch.object(runner, "git", return_value=json.dumps(historical)):
            actual, revision, _ = runner.base_config("immutable", {"subjects": [{"id": "genai", "commit": "new"}]})
        self.assertEqual("old", actual["subjects"][0]["commit"])
        self.assertEqual("immutable", revision)
