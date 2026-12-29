"""PR status checks never participate in the queue's required CI list."""

import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

from test_merge_queue import candidate

SPEC = importlib.util.spec_from_file_location("tide", Path(__file__).resolve().parents[1] /
                                              ".github" / "tide.py")
tide = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tide)


class TideTests(unittest.TestCase):
    def test_report_never_blocks_its_own_queue(self):
        pr = candidate()
        pr["reviewDecision"] = "CHANGES_REQUESTED"
        result, title, summary = tide.report(pr)
        self.assertEqual(result, "neutral")
        self.assertIn("Changes requested", title)
        self.assertIn("Train & Generate · Python 3.12 — SUCCESS", summary)
        pr["reviewDecision"] = "APPROVED"
        runs = pr["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["nodes"]
        runs.append({"name": "Merge Readiness", "conclusion": "NEUTRAL", "status": "COMPLETED"})
        self.assertEqual(tide.report(pr)[0], "success")
        pr["labels"]["nodes"].append({"name": "do-not-merge/hold"})
        self.assertIn("On hold", tide.report(pr)[1])

    @patch("builtins.print")
    @patch.object(tide, "api")
    def test_publish_on_head_and_reuse_only_owned_check(self, api, _):
        pr = candidate()
        sha = pr["headRefOid"]
        check = {"id": 99, "app": {"id": 15368}, "name": "Tide", "head_sha": sha,
                 "external_id": "veyra-tide-pr-4", "output": {}, "conclusion": "neutral"}
        api.return_value = {"check_runs": [check]}
        tide.publish(4, pr, False)
        self.assertEqual(api.call_count, 1)
        tide.publish(4, pr, True)
        self.assertEqual(api.call_args.args[:3], ("--method", "PATCH", f"repos/{tide.REPO}/check-runs/99"))
        self.assertIn("name=Merge Readiness", api.call_args.args)
        check["name"] = "Merge Readiness"
        check["conclusion"] = "success"
        check["output"]["summary"] = tide.report(pr)[2]
        api.reset_mock()
        tide.publish(4, pr, True)
        self.assertEqual(api.call_count, 1)
        for diff in [{"app": {"id": 222}}, {"external_id": "another-check"}, {"head_sha": "old"}]:
            api.return_value = {"check_runs": [{**check, **diff}]}
            tide.publish(4, pr, True)
            args = api.call_args.args
            self.assertEqual(args[:3], ("--method", "POST", f"repos/{tide.REPO}/check-runs"))
            self.assertIn(f"head_sha={sha}", args)
            self.assertIn("name=Merge Readiness", args)
            self.assertIn("conclusion=success", args)

    @patch("builtins.print")
    @patch.object(tide, "api")
    def test_every_open_pr_gets_a_check(self, api, _):
        pages = [[{"number": 4}], [{"number": 5}]]
        api.side_effect = [pages,
                           {"data": {"repository": {"pullRequest": candidate()}}},
                           {"check_runs": []}, {},
                           {"data": {"repository": {"pullRequest": dict(candidate(), isDraft=True)}}},
                           {"check_runs": []}, {}]
        tide.refresh(True)
        writes = [c.args for c in api.call_args_list if c.args[0] == "--method"]
        self.assertEqual(len(writes), 2)
        self.assertIn("external_id=veyra-tide-pr-4", writes[0])
        self.assertIn("conclusion=neutral", writes[1])
