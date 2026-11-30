---
name: code-review
description: Review a GitHub pull request for actionable bugs, regressions, and violations of repository rules. Use when asked to review or re-review a PR; report findings locally unless asked to post them on GitHub.
---

# Pull Request Review

## Establish scope

- Resolve the pull request from the supplied URL or number and repository. Use `gh pr view` for its title, description, state, and head commit, and `gh pr diff` for the changes. If GitHub details are unavailable, review the exact PR diff supplied by the user and state the resulting limits. Do not substitute unrelated local changes.
- Skip closed or draft PRs unless the user specifically asks to review them. If your review already covers the same head commit, avoid repeating it unless the user asks for a re-review. Say why when skipping; bot authorship alone is not a reason to skip.
- Check the repository's review guidance, including root and applicable nested `AGENTS.md` or `CLAUDE.md` files. Apply path-scoped rules only to the files they govern.

## Verify findings

- Start from the diff. Read surrounding code, callers, and tests as needed to verify the behavior, and compare against the base when deciding whether a problem is introduced by the PR. Check build failures, incorrect behavior, regressions, and clear violations of applicable repository rules.
- Report only issues with a concrete impact and a credible triggering input or state where relevant. Cite the exact rule for a rule violation. Leave out unchanged defects, lint-only issues, subjective improvements, and unverified suspicions.
- Lead with findings in severity order. For each, give the file and line, explain what breaks and when, and suggest a fix when useful. If there are no findings, say so and distinguish checks performed from checks not run. Do not edit the PR as part of a review.

## Post on GitHub only when requested

- `--comment` or an explicit request to post authorizes comments on the specified PR only. Otherwise, return the review in chat. Do not approve, request changes, or merge unless separately requested.
- Before posting, confirm the repository, PR number, and reviewed head SHA, and check existing comments for duplicates. If the head changed, stop posting and report that the review is stale. If a write has an uncertain outcome, check whether it landed before any retry; stop if you cannot verify it.
- Post one inline comment per distinct finding, anchored to the relevant diff line. Link supporting code or repository rules using the correct repository and full commit SHA, for example `https://github.com/OWNER/REPO/blob/FULL_SHA/path/to/file#L10-L15`. Use a GitHub suggestion block only when applying it fully fixes the issue at that location.
- If there are no findings and posting was requested, use `gh pr comment` to post a brief summary of what was checked. If inline posting is unavailable, return the findings in chat and say they were not posted.
