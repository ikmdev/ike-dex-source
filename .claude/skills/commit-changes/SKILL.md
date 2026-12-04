---
name: commit-changes
description: Create a commit in this repository with a concise, high-level message, have the user verify or revise the message, and ask whether and where to push. Use when asked to commit, amend a commit, or commit and push changes.
argument-hint: <optional what to commit, or instructions for the message>
---

Commit the changes this session made (or what `$ARGUMENTS` names) in this repo. Invoking this skill is the user's request to commit; pushing happens only if they choose it at the end.

**Inspect first.** Run `git status -sb`, `git diff` (and `git diff --cached`), `git branch --show-current` and `git log -5` to see the changes, the branch and the house style. Other work may be in the tree (for example another ingest in progress): commit only what the request covers, and when it is unclear which files belong, ask with `AskUserQuestion`.

**Stage.** Add the intended files by path, never `git add -A` or `git add .`. Do not `git add -f`: `src/main/resources/` (changesets, manifests) and `.claude/` are gitignored on purpose. If an intended file is ignored, say so and ask rather than forcing it (an already-tracked file stages normally; git's "ignored" hint for it is harmless). Confirm with `git diff --cached --name-only`.

**Write the message.** Concise, and high level: say what was implemented and what it supports, not each action or file.
- Subject: imperative, no type prefix, no trailing period, about 72 characters or fewer. Name the device and its primary DI in parentheses when the commit is about one device, as in `Ingest source documents for Cepheid Xpert Xpress CoV-2/Flu/RSV plus (07332940008604)` and `Add DeX record for Abbott Alinity Creatinine2 (00380740159528)`.
- Body (omit for a small change): one to three short paragraphs wrapped near 76 columns, after a blank line. For an ingest, say which source documents were added, that each carries confirmed provenance, copyright and license headers, that the device module rebuilds them, and that the DeX record comes later; for a DeX record, say what it, its changeset and its manifest cover and what they link to; for a skill or tooling change, say the behavior it now has and what that supports. Mention anything deliberately left out or deferred, such as a device not yet listed in `devices/pom.xml`.
- Last line, after a blank line: `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

**Verify the message with the user, before committing.** Nothing is committed until the user has accepted a message. Ask with `AskUserQuestion` (do not print the message and wait in prose). One question, header `Message`, with these options in this order:
- Option 1, `Recommended message (Recommended)`: your full message from above. Put the complete message, trailer included, in its `preview`. The preview already starts with the subject, so the description must not repeat it: the tool requires a description, so use just `Full message`.
- Option 2, `Shorter message`: a more concise version: the subject line only, with no body, then the trailer. A preview shows only for the option the user has focused, so the user could not see this message beside the first. Put the whole shorter message in its description instead, as exactly two lines: the subject, then the full `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` trailer on its own line (no blank line between them in the description). Give it no preview. When you commit it, put a blank line between the subject and the trailer, as git needs.
- In a preview, write each paragraph of the body as one unwrapped line, with a blank line between paragraphs and before the trailer. The preview pane is narrower than 76 columns and re-wraps text, so lines wrapped by hand come out ragged. Wrap the body near 76 columns only when you write the commit.
- The question's own free-text "Other" answer is the third choice: the user types a commit message of their own, or instructions for changing yours.

Treat a typed answer that reads as a complete message as the message, used as written, adding the `Co-Authored-By` line if missing. Treat anything else as instructions: apply them, then ask again with the revised message as option 1 and a shorter form as option 2, until the user accepts one.

**Commit.** Only after an option is accepted, `git commit -F -` with that message on stdin, the body wrapped near 76 columns (same words as the accepted preview). Never use `--no-verify`. Amend (`git commit --amend`) only when the user asked to amend, and then restage only the intended files. Show the result with `git log -1 --stat`.

**Ask about pushing.** Ask with `AskUserQuestion`, header `Push`, naming the current branch and how far it is ahead of its remote:
- `Don't push (Recommended)`: stop; the commit stays local.
- `Push to {current branch}`: `git push origin {current branch}`.
- `Create a new branch`: ask a second `AskUserQuestion` for the branch name, proposing a short kebab-case name from the subject as the first option. Then `git switch -c {name}` and `git push -u origin {name}`. If the commit you just made was the only one the original branch had ahead of its remote (`git rev-list --count origin/{branch}..{branch}` was 1 before switching), move the original branch back with `git branch -f {branch} origin/{branch}` so it does not carry an unpushed commit; otherwise leave it and tell the user.

Never force-push. Never open a pull request unless the user asks. If a push is rejected, report the error and stop.

**Finish** with the commit hash and subject, the files it holds, the branch, and whether it was pushed and where.
