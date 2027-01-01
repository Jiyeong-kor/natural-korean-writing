import importlib.util
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "skills/natural-korean-writing/scripts/application_flow.py"
SPEC = importlib.util.spec_from_file_location("application_flow", PATH)
FLOW = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FLOW)
REQ = ["decision", "outcome"]
BODY = "The applicant changed the checklist and confirmed the result."


def stage(kind, covered=REQ):
    return {"kind": kind, "covered": covered}


def draft(text=BODY):
    return {"kind": "draft", "text": text, "writer": "writer"}


def review(kind, role, text=BODY, issues=(), reviewer=None):
    report = {"kind": kind, "role": role, "reviewer": reviewer or role,
              "revision": FLOW.answer_id(text), "finding": "The draft describes the requested action.",
              "quote": text.split(".")[0], "issues": list(issues)}
    if kind == "source_review":
        report["source_refs"] = ["official-prompt", "project-record"]
    return report


def pair(kind, text=BODY, issues=()):
    return [review(kind, "reader", text, issues), review(kind, "skeptic", text)]


def issue(i, route):
    return {"id": i, "route": route, "reason": "The final claim needs support."}


class ApplicationFlowTests(unittest.TestCase):
    def run_flow(self, events, max_drafts=3):
        return FLOW.run(REQ, max_drafts, events)

    def setUp(self):
        self.initial = [stage("evidence"), stage("outline"), draft()]
        self.blind = self.initial + pair("reader_review")

    def test_exact_quotes_and_stage_boundaries(self):
        event = review("reader_review", "reader")
        with self.assertRaisesRegex(ValueError, "exact quote"):
            self.run_flow(self.initial + [dict(event, quote="not in the text")])
        with self.assertRaisesRegex(ValueError, "blind reading"):
            self.run_flow(self.initial + [dict(event, source_refs=["private-packet"])])
        report = review("source_review", "reader")
        with self.assertRaisesRegex(ValueError, "sources consulted"):
            self.run_flow(self.blind + [dict(report, source_refs=[])])

    def test_final_reopen_and_no_submission(self):
        events = self.blind + pair("source_review")
        self.assertEqual(self.run_flow(events)["state"], "readback")
        reopen = {"kind": "readback", "text": BODY, "scope_confirmed": True}
        self.assertEqual(self.run_flow(events + [reopen])["state"], "ready_for_human")
        with self.assertRaisesRegex(ValueError, "terminal run"):
            self.run_flow(events + [reopen, {"kind": "submit"}])

    def test_only_complete_blind_pair_unlocks_sources(self):
        events = self.initial + [review("reader_review", "reader")]
        self.assertEqual(self.run_flow(events)["state"], "reader_review")
        with self.assertRaisesRegex(ValueError, "wrong review phase"):
            self.run_flow(events + [review("source_review", "reader")])

    def test_roles_and_writer_cannot_replace_each_other(self):
        events = self.initial + [review("reader_review", "reader")]
        with self.assertRaisesRegex(ValueError, "independent"):
            self.run_flow(events + [review("reader_review", "skeptic", reviewer="reader")])
        with self.assertRaisesRegex(ValueError, "independent"):
            self.run_flow(self.initial + [review("reader_review", "reader", reviewer="writer")])
        with self.assertRaisesRegex(ValueError, "blind reading"):
            self.run_flow(self.blind + [review("source_review", "reader", reviewer="other")])

    def test_earliest_repair_route_and_new_version(self):
        events = self.blind + pair("source_review", issues=[issue("a", "draft"), issue("b", "evidence")])
        self.assertEqual(self.run_flow(events)["state"], "evidence")
        newer = BODY + " More source detail."
        events += [stage("evidence"), stage("outline"), draft(newer)]
        with self.assertRaisesRegex(ValueError, "stale draft"):
            self.run_flow(events + pair("reader_review"))
        self.assertEqual(self.run_flow(events + pair("reader_review", newer)
                                       + pair("source_review", newer))["state"], "readback")

    def test_persistent_issue_and_budget_hold(self):
        problems = [issue("weak-support", "outline")]
        events = self.blind + pair("source_review", issues=problems)
        self.assertEqual(self.run_flow(events, max_drafts=1)["state"], "held")
        newer = BODY + " Changes."
        events += [stage("outline"), draft(newer)] + pair("reader_review", newer)
        result = self.run_flow(events + pair("source_review", newer, problems))
        self.assertEqual(result["state"], "held")
        self.assertIn("persists", result["reason"])

    def test_unresolved_blind_issue_is_not_overwritten(self):
        events = self.initial + pair("reader_review", issues=[issue("link", "draft")])
        self.assertEqual(self.run_flow(events + pair("source_review"))["state"], "draft")

    def test_same_body_and_shrunk_scope_fail_closed(self):
        self.assertEqual(self.run_flow([stage("evidence", ["decision"])])["state"], "held")
        events = self.blind + pair("source_review", issues=[issue("wording", "draft")])
        result = self.run_flow(events + [draft()])
        self.assertEqual(result["state"], "held")
        self.assertIn("identical", result["reason"])

    def test_readback_rejects_different_text_and_scope(self):
        events = self.blind + pair("source_review")
        for text, scope in [(BODY + " ", True), (BODY, False)]:
            reopen = {"kind": "readback", "text": text, "scope_confirmed": scope}
            self.assertEqual(self.run_flow(events + [reopen])["state"], "held")


if __name__ == "__main__":
    unittest.main()
