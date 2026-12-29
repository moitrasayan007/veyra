"""Reconcile one eligible PR using trusted GitHub metadata only."""

import json
import os
import subprocess
import sys

REPO = "moitrasayan007/veyra"
CHECKS = {
    "Compatibility · Python 3.9",
    "Train & Generate · Python 3.12",
    "Interpreter · Python 3.13",
}
HOLDS = {"do-not-merge", "do-not-merge/hold", "do-not-merge/work-in-progress"}

# Keep the list query small. Look up the live decision, labels, protections
# and checks together before submitting a compare-and-merge request.
QUERY = """
query($number: Int!) {
  repository(owner: "moitrasayan007", name: "veyra") {
    pullRequest(number: $number) {
      state isDraft baseRefName headRefOid mergeStateStatus mergeable reviewDecision
      labels(first: 100) { nodes { name } pageInfo { hasNextPage } }
      latestOpinionatedReviews(first: 100) {
        nodes { state authorCanPushToRepository commit { oid } }
      }
      commits(last: 1) {
        nodes {
          commit {
            oid
            statusCheckRollup {
              state
              contexts(first: 100) {
                pageInfo { hasNextPage }
                nodes {
                  ... on CheckRun {
                    name status conclusion checkSuite { app { databaseId } }
                  }
                }
              }
            }
          }
        }
      }
    }
  }
}
"""


def api(*args):
    response = subprocess.run(["gh", "api", *args], text=True, stdout=subprocess.PIPE, timeout=30)
    if response.returncode:
        # Do not print PR data or credentials when reporting a denied field.
        if args[0] == "graphql":
            for error in json.loads(response.stdout or "{}").get("errors", []):
                print("GitHub query field:", error.get("path", []))
        raise RuntimeError("GitHub API request failed")
    return json.loads(response.stdout)


def blocked(pr):
    """Return the first reason to wait, or None when all gates are satisfied."""
    if not pr or pr["state"] != "OPEN" or pr["isDraft"] or pr["baseRefName"] != "main":
        return "only open, ready PRs into main qualify"
    labels = pr["labels"]
    if labels["pageInfo"]["hasNextPage"] or HOLDS.intersection(
            label["name"].casefold() for label in labels["nodes"]):
        return "on hold or incomplete label list"
    if pr["reviewDecision"] != "APPROVED":
        return "waiting for an eligible approving review"
    if pr["mergeable"] != "MERGEABLE" or pr["mergeStateStatus"] != "CLEAN":
        return "branch is behind, conflicted, blocked or still being evaluated"
    reviews = pr["latestOpinionatedReviews"]["nodes"]
    if not any(r["state"] == "APPROVED" and r["authorCanPushToRepository"]
               and (r["commit"] or {}).get("oid") == pr["headRefOid"] for r in reviews):
        return "missing write-authorized approval of this exact commit"
    head = pr["commits"]["nodes"][-1]["commit"]
    rollup = head.get("statusCheckRollup")
    if head["oid"] != pr["headRefOid"] or not rollup or rollup["state"] != "SUCCESS":
        return "waiting for checks on the current commit"
    contexts = rollup["contexts"]
    if contexts["pageInfo"]["hasNextPage"]:
        return "incomplete check list"
    passed = set()
    for run in contexts["nodes"]:
        name = run.get("name")
        if name in CHECKS:
            app = (run.get("checkSuite") or {}).get("app") or {}
            if (app.get("databaseId") != 15368 or run["status"] != "COMPLETED"
                    or run["conclusion"] != "SUCCESS"):
                return "required test missing a successful GitHub Actions result"
            passed.add(name)
    if passed != CHECKS:
        return "missing required checks"
    return None


def reconcile(apply=False):
    # Oldest eligible first. No PR title, comment, artifact or branch name
    # becomes a command, a file path or executable code.
    # Public branch metadata exposes required checks without admin access.
    # GitHub enforces strict freshness and resolved discussions on the merge.
    branch = api(f"repos/{REPO}/branches/main")
    protection = (branch.get("protection") or {}).get("required_status_checks") or {}
    trusted = {c["context"] for c in protection.get("checks", []) if c.get("app_id") == 15368}
    if not branch["protected"] or not CHECKS.issubset(trusted):
        raise RuntimeError("main must require all three GitHub Actions checks")
    pages = api("--paginate", "--slurp",
                f"repos/{REPO}/pulls?base=main&state=open&sort=created&direction=asc&per_page=100")
    for page in pages:
        for item in page:
            number = int(item["number"])
            if item["draft"]:
                continue
            data = api("graphql", "-f", "query=" + QUERY, "-F", f"number={number}")
            pr = data["data"]["repository"]["pullRequest"]
            reason = blocked(pr)
            if reason:
                print(f"#{number}: {reason}", flush=True)
                continue
            sha = pr["headRefOid"]
            if not apply:
                print(f"#{number}: eligible at {sha} (dry run)")
                return
            # GitHub also enforces branch protection at write time. A new
            # head between the query and this request causes a conflict.
            result = api("--method", "PUT", f"repos/{REPO}/pulls/{number}/merge",
                         "-f", "merge_method=squash", "-f", f"sha={sha}")
            if not result.get("merged"):
                raise RuntimeError(f"GitHub declined the merge of #{number}")
            print(f"Merged #{number} at {result['sha']}")
            return
    print("No eligible pull requests.")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--apply"]):
        sys.exit("Usage: python3 -I .github/merge_queue.py [--apply]")
    apply = "--apply" in sys.argv
    if apply and (os.getenv("GITHUB_REPOSITORY") != REPO
                  or os.getenv("GITHUB_REF") != "refs/heads/main"
                  or os.getenv("GITHUB_ACTIONS") != "true"):
        sys.exit("Merges may only run in the upstream main workflow.")
    reconcile(apply)
