# Final submission checklist

The [assignment deliverables audit](../reports/ASSIGNMENT_DELIVERABLES_CHECKLIST.md) records the local evidence and current limitations. The [public repository](https://github.com/Arya-code2005/prewise-lead-automation) was verified through the unauthenticated GitHub API on 18 December 2026. Its `main` branch matched local HEAD `5c6978c` at verification time. The documentation follow-ups remain local.

## Before submission

1. Read the [reflection](reflection.md) and [AI assistance disclosure](ai_assistance_disclosure.md). Confirm or edit personal statements to match your actual work.
2. Review the [evaluation report](evaluation_report.md). Live results are 27/80 with 13 paired cases, interrupted by HTTP 429. The 80/80 offline run is a separate workflow check.
3. Run `powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1 -Mode Api -Port 8001`, then open [the local demo](http://127.0.0.1:8001/demo). Use a free port if needed. Record the [walkthrough](demo_script.md), upload it, and add the accessible video link to the README.
4. Review the local changes and publish them only if you choose to do so. Verify the public README and links afterward.
5. Retrieve the official assignment form URL from the assignment email, submit manually, and retain the confirmation.

## Local verification

The latest documentation review ran 288 tests successfully with one Starlette/HTTPX deprecation warning. Ruff and the 40-case dataset validator passed. The offline runner completed 40 cases per prompt. Browser UI HTTP routes returned 200; the prior [release report](../reports/FINAL_RELEASE_READINESS.md) contains the visual walkthrough and known P2/P3 limitations. Fresh interactive browser control was unavailable in the current session.

The prior release scan exited 1 for the documented historical manifest difference. The evidence and baseline remain preserved. No live Gemini requests were made during this review. See [known issues](known_issues.md) for limitations.

## Candidate commit commands

Run from the repository root. The existing index contains staged changes to `docs/bug_status.md`, `docs/known_issues.md` and `reports/FINAL_RELEASE_READINESS.md`. Review both staged and unstaged changes first. The following explicit file list includes those reviewed paths and the assignment documentation changes. Stop if the index contains other files or the content differs from what you intend to commit.

```powershell
git status --short
git diff --cached --name-only
git diff --cached
git diff
git add -- .gitattributes README.md docs/agent_handoff.md docs/bug_status.md docs/evaluation_report.md docs/final_submission_checklist.md docs/known_issues.md docs/mini_prd.md docs/mini_prd.pdf docs/one_page_scoring_rubric.md docs/project_status.md docs/scoring_rubric.pdf docs/workflow_diagram.md prompts/README.md reports/FINAL_RELEASE_READINESS.md reports/ASSIGNMENT_DELIVERABLES_CHECKLIST.md scripts/render_assignment_pdfs.py
git diff --cached --check
git diff --cached --name-only
git diff --cached
```

After reviewing the staged list and content, create the local checkpoint yourself.

```powershell
git commit -m "docs: finalize assignment deliverables and repository documentation"
```

If you decide to publish that checkpoint, verify the destination and push explicitly.

```powershell
git remote -v
git push origin main
```

These commands do not upload a video or submit the assignment. The existing public checkpoint does not include the local documentation changes.
