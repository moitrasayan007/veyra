# Contributing to Veyra

Try Veyra on a small problem and help shape how it works. A three-line example that exposes a misleading error or an incorrect gradient makes a useful contribution on its own. You can [open an issue](https://github.com/moitrasayan007/veyra/issues/new/choose) or submit a pull request from a fork.

## Start from a fork

Open [moitrasayan007/veyra](https://github.com/moitrasayan007/veyra) and choose **Fork**. Replace `YOUR-USERNAME` with your GitHub username and choose a branch name for your change.

```sh
git clone https://github.com/YOUR-USERNAME/veyra.git
cd veyra
git switch -c improve-diagnostics
```

## Run a local checkout

From the repository root, create a virtual environment using Python 3.9 or later. On macOS or Linux, run the following commands.

```sh
python3 -m venv .venv
source .venv/bin/activate
```

On Windows, use PowerShell.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

With the environment active, install the checkout and run a small example.

```sh
python -m pip install -e .
python -m veyra --version
python -m veyra --check examples/linear.vey
python -m veyra --seed 0 examples/linear.vey
```

The fitted line should predict approximately 11 at input 4. The `--check` command checks syntax and names without executing the program. Running the example also checks its numerical assertion.

## Pick a first contribution

Check [existing issues](https://github.com/moitrasayan007/veyra/issues) for related work. These are starting points you can adapt.

| Area | Small change | How to verify it |
| --- | --- | --- |
| Diagnostics | Add a CLI regression test for a source line containing a tab before an error. | Check that the caret lines up with the failing operator and the message includes the source location. |
| Documentation | Add a short broadcasting example to the [tutorial](docs/tutorial.md) using a batch of two rows and one bias vector. | Show both shapes, then use `assert` to check the result against a hand-computed matrix. |
| Editor support | Add a test comparing the builtin names in [analysis.py](veyra/analysis.py) with the [VS Code grammar](editors/vscode/syntaxes/veyra.tmLanguage.json). | Make sure the test reports the missing name if you remove one locally, then restore it. |
| Numerical behavior | Show how a shared parameter affects two terms in a loss. | Compute the derivative by hand and check that `grad` includes both contributions at two different inputs. |

If you are trying the language for the first time, tell us what you expected at the first point of confusion. Include the command or example you used. For larger language changes, a proposal with a short `.vey` program lets others discuss the behavior before implementation.

## Check a change

Run a focused test while working, then run the full suite from the repository root.

```sh
python -W error -m unittest discover -s tests -p "test_frontend.py" -v
python -W error -m unittest discover -s tests -v
```

- For parser changes, cover one accepted program and one rejected program with a useful source location.
- For tensor operations, check the forward values, shapes and error cases. Compare derivatives with a hand calculation or centered finite differences away from discontinuities. Explain tolerances for approximate checks.
- For training or sampling changes, include the seed and a small synthetic input. Keep checkpoints and personal datasets out of the repository.
- For a new builtin, check argument counts, runtime handling, the [reference](docs/reference.md) and editor highlighting. Mention any effect on existing programs.

## Open a pull request

Review your diff, stage the intended files and commit one focused change. Push the branch to your fork with `git push -u origin HEAD`. On GitHub, open a pull request from that branch into the default branch of `moitrasayan007/veyra`.

Describe the problem, include a before-and-after example when behavior changes, and report the commands you ran. Note any checks you skipped and why. For a docs-only change, try the edited examples.

Issues, pull requests and commits in public forks are visible to everyone. Use redacted paths and small, shareable inputs. Keep credentials, private corpora and sensitive vulnerability details out of these channels. Contact a maintainer privately about a sensitive issue.

Veyra uses the [Apache License 2.0](LICENSE). Contribute work you have the right to share under that license and retain applicable third-party notices.

## Review and merge

[Veyra CI](.github/workflows/test.yml) runs the full suite and CLI checks in three required jobs. **Compatibility · Python 3.9** covers the oldest supported version. **Train & Generate · Python 3.12** also trains and samples the character model. **Interpreter · Python 3.13** verifies the runtime on Python 3.13.

**Queue Preview** validates changes to the merge automation in read-only mode. GitHub may ask a maintainer to inspect a first-time contributor's changes and approve the run. Approving the run is separate from approving the code.

The [merge controller](.github/merge_queue.py) follows a policy inspired by [Istio's Tide configuration](https://github.com/istio/test-infra/blob/master/prow/aws/config.yaml). It runs on GitHub Actions. A normal contributor PR into `main` qualifies when it meets all of these conditions.

- It is ready for review and has an approving GitHub review from a maintainer with write access. A comment saying LGTM is insufficient. New changes can invalidate the approval.
- All three GitHub Actions tests succeeded for the current head. The branch is up to date, mergeable and free of unresolved review conversations.
- It has none of the following labels. `do-not-merge`, `do-not-merge/hold`, `do-not-merge/work-in-progress`. Add a hold before approving to pause a change. Remove the label to resume.

Open the PR’s **Checks** tab and select **Merge Readiness** for the queue decision on the current commit. A neutral result describes why the PR is waiting. A green result means it was eligible when checked. This informational check is separate from the required tests. The [status workflow](.github/workflows/tide.yml) runs on trusted code from main and refreshes open PRs after test, review and queue events. It cannot merge changes. This is Veyra’s own GitHub Actions implementation.

The queue checks after tests, approval signals and hold removal. It also retries at minutes 17 and 47 of each hour. Each run squash-merges at most one PR, choosing the oldest eligible one. If another change lands first, use **Update branch**, wait for fresh tests and check the review status. The controller never writes to contributor branches.

Use [Merge queue](https://github.com/moitrasayan007/veyra/actions/workflows/merge.yml) to inspect decisions or run a manual dry run. Maintainers can also run `python3 -I .github/merge_queue.py` with an authenticated GitHub CLI. The privileged job reads the controller only from the trusted main branch. It never runs PR code, approves reviews or overrides protections. The hold labels govern the controller only. Leave GitHub's separate auto-merge button off for queued PRs to avoid a second merge path. Repository administrators retain their manual override for exceptional maintenance.
