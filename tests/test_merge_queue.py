"""Exercise the trusted controller with local fixtures. Never contact GitHub."""

import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / ".github" / "merge_queue.py"
SPEC = importlib.util.spec_from_file_location("merge_queue", SCRIPT)
queue = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(queue)


def candidate():
    checks = [{"name": name, "conclusion": "SUCCESS", "status": "COMPLETED",
               "checkSuite": {"app": {"databaseId": 15368}}} for name in sorted(queue.CHECKS)]
    contexts = {"nodes": checks, "pageInfo": {"hasNextPage": False}}
    head = {"oid": "a" * 40, "statusCheckRollup": {"state": "SUCCESS", "contexts": contexts}}
    rule = {"requiresApprovingReviews": True, "requiresConversationResolution": True,
            "requiresStatusChecks": True, "requiresStrictStatusChecks": True,
            "dismissesStaleReviews": True, "requiredStatusCheckContexts": list(queue.CHECKS)}
    return {"state": "OPEN", "isDraft": False, "baseRefName": "main",
            "headRefOid": head["oid"], "reviewDecision": "APPROVED",
            "mergeStateStatus": "CLEAN", "mergeable": "MERGEABLE",
            "labels": {"nodes": [], "pageInfo": {"hasNextPage": False}},
            "baseRef": {"branchProtectionRule": rule}, "commits": {"nodes": [{"commit": head}]}}


class QueueTests(unittest.TestCase):
    def test_eligibility(self):
        self.assertIsNone(queue.blocked(candidate()))
        for key, value in [
            ("state", "CLOSED"), ("isDraft", True), ("baseRefName", "other"),
            ("reviewDecision", None), ("reviewDecision", "CHANGES_REQUESTED"),
            ("reviewDecision", "REVIEW_REQUIRED"), ("mergeStateStatus", "BEHIND"),
            ("mergeStateStatus", "BLOCKED"), ("mergeStateStatus", "UNKNOWN"),
            ("mergeable", "CONFLICTING"), ("headRefOid", "b" * 40), ("baseRef", None)
        ]:
            with self.subTest(key=key, value=value):
                self.assertTrue(queue.blocked({**candidate(), key: value}))

    def test_holds(self):
        for label in ("do-not-merge", "do-not-merge/hold", "do-not-merge/work-in-progress"):
            pr = candidate()
            pr["labels"]["nodes"].append({"name": label})
            self.assertTrue(queue.blocked(pr))
        pr = candidate()
        pr["labels"]["pageInfo"]["hasNextPage"] = True
        self.assertTrue(queue.blocked(pr))

    def test_protections(self):
        for flag in candidate()["baseRef"]["branchProtectionRule"]:
            pr = candidate()
            pr["baseRef"]["branchProtectionRule"][flag] = None
            self.assertTrue(queue.blocked(pr), flag)

    def test_tests_must_be_complete_and_trusted(self):
        for change in ("missing", "app", "skipped", "failed", "pending", "partial"):
            pr = candidate()
            rollup = pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"]
            runs = rollup["contexts"]["nodes"]
            if change == "missing":
                runs.pop()
            elif change == "app":
                runs[0]["checkSuite"]["app"]["databaseId"] = 123
            elif change == "skipped":
                runs[0]["conclusion"] = "SKIPPED"
            elif change == "failed":
                runs[0]["conclusion"] = "FAILURE"
            elif change == "pending":
                rollup["state"] = "PENDING"
            else:
                rollup["contexts"]["pageInfo"]["hasNextPage"] = True
            self.assertTrue(queue.blocked(pr), change)

    @patch("builtins.print")
    @patch.object(queue, "api")
    def test_first_eligible_only_and_exact_head(self, api, _):
        pages = [[{"number": n, "draft": False} for n in (1, 2, 3)]]
        for apply in (False, True):
            api.reset_mock()
            api.side_effect = [
                pages,
                {"data": {"repository": {"pullRequest": {**candidate(), "isDraft": True}}}},
                {"data": {"repository": {"pullRequest": candidate()}}},
                {"merged": True, "sha": "new-main"}
            ]
            queue.reconcile(apply)
            self.assertEqual(api.call_count, 4 if apply else 3)
            if apply:
                api.assert_called_with("--method", "PUT",
                                       f"repos/{queue.REPO}/pulls/2/merge", "-f",
                                       "merge_method=squash", "-f", "sha=" + "a" * 40)
