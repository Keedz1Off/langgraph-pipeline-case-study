"""A regression in the admission gate must not silently approve target changes."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("source_review", Path(__file__).parents[1] / "security/source_review.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class SourceReviewTests(unittest.TestCase):
    def inspect(self, before, after, decisions=()):
        return gate.review(gate.inventory(before), gate.inventory(after), decisions, {"OWNER-P", "FOREIGN-R"})

    def test_a_new_file_cannot_silently_disappear_from_coverage(self):
        report = self.inspect({}, {"api.py": b"def update():\n    return 'changed'\n"})
        self.assertEqual(report["status"], "REVIEW_REQUIRED")
        self.assertIn("api.py::update", {item["unit"] for item in report["changes"]})

    def test_changed_decorator_and_default_require_review(self):
        before = {"api.py": b"@owner_only\ndef update(admin=False):\n    return admin\n"}
        after = {"api.py": b"def update(admin=True):\n    return admin\n"}
        self.assertEqual(self.inspect(before, after)["status"], "REVIEW_REQUIRED")

    def test_syntax_error_fails_closed(self):
        self.assertEqual(self.inspect({}, {"api.py": b"def broken(:"})["status"], "REVIEW_REQUIRED")

    def test_a_deleted_guard_requires_a_decision(self):
        report = self.inspect({"api.py": b"def guard():\n    raise PermissionError\n"}, {})
        self.assertEqual(report["status"], "REVIEW_REQUIRED")

    def test_comment_changes_do_not_create_semantic_units(self):
        self.assertEqual(self.inspect({"a.py": b"x = 1\n"}, {"a.py": b"# comment\nx = 1\n"})["status"], "ACCOUNTED")

    def test_a_hash_only_decision_is_insufficient(self):
        before, after = {"a.py": b"x=1"}, {"a.py": b"x=2"}
        old, new = gate.inventory(before), gate.inventory(after)
        decision = {"unit": "a.py::<module>", "before": old["units"]["a.py::<module>"],
                    "after": new["units"]["a.py::<module>"], "decision": "existing_rule", "reason": ""}
        self.assertEqual(self.inspect(before, after, [decision])["status"], "REVIEW_REQUIRED")

    def test_a_valid_decision_needs_a_real_scenario_and_current_hashes(self):
        before, after = {"a.py": b"x=1"}, {"a.py": b"x=2"}
        old, new = gate.inventory(before), gate.inventory(after)
        decision = {"unit": "a.py::<module>", "before": old["units"]["a.py::<module>"],
                    "after": new["units"]["a.py::<module>"], "decision": "existing_rule",
                    "reason": "The foreign-owner request must leave the stored object unchanged.", "scenarios": ["FOREIGN-R"]}
        self.assertEqual(self.inspect(before, after, [decision])["status"], "ACCOUNTED")
        decision["scenarios"] = ["INVENTED"]
        self.assertEqual(self.inspect(before, after, [decision])["status"], "REVIEW_REQUIRED")
        decision["scenarios"] = ["FOREIGN-R"]
        decision["after"] = "0" * 64
        self.assertEqual(self.inspect(before, after, [decision])["status"], "REVIEW_REQUIRED")

    def test_historical_records_do_not_approve_or_block_unchanged_code(self):
        result=self.inspect({"a.py": b"x=1"}, {"a.py": b"x=1"}, [{"unit": "a.py::<module>"}])
        self.assertEqual(result["status"], "ACCOUNTED")
        self.assertEqual(result["changes"], [])
        self.assertEqual(result["historical_records_not_used"], 1)

    def test_add_variant_must_reference_a_new_executable_scenario(self):
        before, after = gate.inventory({"a.py": b"x=1"}), gate.inventory({"a.py": b"x=2"})
        item = {"unit": "a.py::<module>", "before": before["units"]["a.py::<module>"],
                "after": after["units"]["a.py::<module>"], "decision": "add_variant",
                "reason": "Exercise the newly added write route as the foreign user.", "scenarios": ["FOREIGN-R"]}
        self.assertEqual(gate.review(before, after, [item], {"FOREIGN-R"}, {"FOREIGN-R"})["status"], "REVIEW_REQUIRED")
        self.assertEqual(gate.review(before, after, [item], {"FOREIGN-R"}, set())["status"], "ACCOUNTED")

    def test_an_earlier_overload_is_not_hidden_by_the_final_definition(self):
        before = {"a.py": b"def x(value: int): ...\ndef x(value): return value\n"}
        after = {"a.py": b"def x(value: str): ...\ndef x(value): return value\n"}
        self.assertEqual(self.inspect(before, after)["status"], "REVIEW_REQUIRED")

    def test_definition_order_changes_are_visible(self):
        first = b"@register\ndef a(): pass\n@register\ndef b(): pass\n"
        second = b"@register\ndef b(): pass\n@register\ndef a(): pass\n"
        self.assertEqual(self.inspect({"a.py": first}, {"a.py": second})["status"], "REVIEW_REQUIRED")

    def test_new_matrix_cannot_relabel_an_existing_matrix(self):
        before, after = gate.inventory({"a.py": b"x=1"}), gate.inventory({"a.py": b"x=2"})
        decision = {"unit": "a.py::<module>", "before": before["units"]["a.py::<module>"],
                    "after": after["units"]["a.py::<module>"], "decision": "new_matrix", "matrix": "OLD",
                    "scenarios": ["NEW-R"], "reason": "New tool privilege boundary and its independent write oracle."}
        self.assertEqual(gate.review(before, after, [decision], {"NEW-R"}, set(), {"OLD", "NEW"}, {"OLD"})["status"], "REVIEW_REQUIRED")
        decision["matrix"] = "NEW"
        self.assertEqual(gate.review(before, after, [decision], {"NEW-R"}, set(), {"OLD", "NEW"}, {"OLD"})["status"], "ACCOUNTED")
