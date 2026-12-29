"""Show a non-blocking merge readiness check on the commit each contributor submitted."""

import os
from pathlib import Path
import runpy
import sys

# Load the exact policy beside this script, even under python -I.
queue = runpy.run_path(str(Path(__file__).with_name("merge_queue.py")))
api = queue["api"]
REPO = queue["REPO"]
CHECKS = queue["CHECKS"]
NAME = "Merge Readiness"


def report(pr):
    reason = queue["blocked"](pr)
    title = {
        "only open, ready PRs into main qualify": "Draft • mark ready for review",
        "on hold or incomplete label list": "On hold • check the PR labels",
        "waiting for an eligible approving review": (
            "Changes requested • waiting for re-review"
            if pr["reviewDecision"] == "CHANGES_REQUESTED"
            else "Waiting for maintainer approval"
        ),
        "branch is behind, conflicted, blocked or still being evaluated": {
            "BEHIND": "Update branch against main",
            "DIRTY": "Resolve merge conflicts",
            "UNSTABLE": "Waiting for successful checks",
            "BLOCKED": "Waiting for GitHub merge requirements",
        }.get(pr["mergeStateStatus"], "Waiting for GitHub to evaluate mergeability"),
    }.get(reason, reason or "Eligible for the merge queue")
    head = pr["commits"]["nodes"][-1]["commit"]
    rollup = head.get("statusCheckRollup") or {}
    runs = rollup.get("contexts", {}).get("nodes", [])
    results = {r["name"]: (r.get("conclusion") or r["status"])
               for r in runs if r.get("name") in CHECKS
               and ((r.get("checkSuite") or {}).get("app") or {}).get("databaseId") == 15368}
    lines = [
        "### Veyra merge queue",
        f"**{title}**",
        "",
        f"- Review decision — {pr['reviewDecision'] or 'unavailable'}",
        f"- Branch state — {pr['mergeStateStatus']}",
        *[f"- {name} — {results.get(name, 'waiting for a result')}" for name in sorted(CHECKS)],
        "",
        "This is an informational snapshot. The queue checks the latest revision again before merging.",
        f"[Merge policy](https://github.com/{REPO}/blob/main/CONTRIBUTING.md#review-and-merge)",
    ]
    # Never emit pending or failure. The controller requires a successful
    # rollup, so this observer must not block the condition it reports.
    return "neutral" if reason else "success", title, "\n".join(lines)


def publish(number, pr, write):
    sha = pr["headRefOid"]
    conclusion, title, summary = report(pr)
    print(f"#{number} {sha[:10]} — {title}")
    # Preserve the external ID to rename our existing check in place.
    key = f"veyra-tide-pr-{number}"
    runs = api(f"repos/{REPO}/commits/{sha}/check-runs?filter=latest&per_page=100")
    existing = next((run for run in runs["check_runs"]
                     if run.get("external_id") == key and run["app"]["id"] == 15368
                     and run["name"] in (NAME, "Tide") and run["head_sha"] == sha), None)
    if not write:
        return
    path = f"repos/{REPO}/check-runs"
    fields = ["-f", f"name={NAME}", "-f", "status=completed", "-f", f"conclusion={conclusion}",
              "-f", f"output[title]={title}", "-f", f"output[summary]={summary}"]
    if existing:
        if (existing["name"] == NAME and existing.get("conclusion") == conclusion and
                existing["output"].get("summary") == summary):
            return
        api("--method", "PATCH", f"{path}/{int(existing['id'])}", *fields)
    else:
        api("--method", "POST", path, "-f", f"head_sha={sha}", "-f", f"external_id={key}", *fields)


def refresh(write=False):
    pages = api("--paginate", "--slurp", f"repos/{REPO}/pulls?state=open&base=main&per_page=100")
    for page in pages:
        for item in page:
            number = int(item["number"])
            result = api("graphql", "-f", "query=" + queue["QUERY"], "-F", f"number={number}")
            pr = result["data"]["repository"]["pullRequest"]
            if pr and pr["state"] == "OPEN" and pr["baseRefName"] == "main":
                publish(number, pr, write)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--publish"]):
        sys.exit("Usage: python3 -I .github/tide.py [--publish]")
    publish_checks = "--publish" in sys.argv
    if publish_checks and (os.getenv("GITHUB_REPOSITORY") != REPO
                           or os.getenv("GITHUB_REF") != "refs/heads/main"
                           or os.getenv("GITHUB_ACTIONS") != "true"):
        sys.exit("Only the trusted main workflow can publish checks.")
    refresh(publish_checks)
