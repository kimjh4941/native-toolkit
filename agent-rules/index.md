# AI Agent Shared Rules

This file is the shared entry point for all AI agents used in this repository.
All implementation rules are managed in this folder.

## Index

- Common implementation policy (library dependencies / Clean Architecture / TDD / errors / the C ABI receivers and what a feature needs in the C ABI): ./coding-rules/common.md
- Android coding rules: ./coding-rules/android.md
- iOS coding rules (Swift + the C ABI headers): ./coding-rules/ios.md
- macOS coding rules: ./coding-rules/mac.md
- Windows coding rules: ./coding-rules/windows.md
- Tests on the user's personal iPhone and personal Mac, including the macOS test VM (approval, test classes, preparation, privacy), and the Mac clipboard during simulator runs: ./device-testing.md
- What a person (or an agent that reads pictures) looks at, when to look again, and the last result: ./manual-checks.md
- How to build the test environment from nothing (a new Mac, or a lost VM): the tools, the Android and iOS images, the two macOS VMs, and what is only on this Mac: ./test-environment.md
- The yearly update to new OS versions, build tools and dependencies (deadlines, where the versions are, how to look for deprecated APIs, when a minimum version goes up): ./yearly-update.md
- The commands a person types by hand from a change to a release, without an AI (change it with the commands; `scripts/common/tests/test_maintaining.py` fails when one goes stale): ../MAINTAINING.md
- Issues and vulnerability reports from users (what to do with each, labels, replies): ./issue-triage.md

## Workflows

Canonical workflow definitions shared across all agents (Copilot, Claude, Codex).
Agent-specific wrappers reference these files: `.claude/skills/` (Claude), `.codex/skills/` (Codex) and `.github/skills/` (Copilot).

- Research a feature (企画書作成): ./workflows/research-feature/workflow.md
- Design a feature (設計書作成): ./workflows/design-feature/workflow.md
- Implement feature (実装・テスト・確認): ./workflows/implement-feature/workflow.md
- Design sample app (サンプルアプリ計画作成): ./workflows/design-sample-app/workflow.md
- Implement sample app (サンプルアプリ実装): ./workflows/implement-sample-app/workflow.md
- Write manual (マニュアル作成): ./workflows/write-manual/workflow.md
- Verify manual (マニュアル整合検査): ./workflows/verify-manual/workflow.md
- Publish the documentation site (文書のサイトの公開・改訂・戻し): ./workflows/publish-site/workflow.md
- Release (リリース): ./workflows/release/workflow.md
- Review implementation feature (機能実装レビュー): ./workflows/review-implementation-feature/workflow.md
- Review implementation sample app (サンプルアプリ実装レビュー): ./workflows/review-implementation-sample-app/workflow.md
- Review document (企画書・設計書レビュー): ./workflows/review-document/workflow.md
- Commit message (コミットメッセージ生成): ./workflows/commit-msg/workflow.md

## Searching the repository

- `.ignore` keeps `docs/` (the published documentation up to 1.15.0, generated API references included; later versions are on the site) and `dist/` (built binaries) out of ripgrep-based searches; they are about 93% of the tracked files. Name the path explicitly, or use `rg --no-ignore`, to look inside them.

## Design documents

- Layout of `artifact/` (<os> / topics) and the topic list: ../artifact/README.md
- The workflows above write to `artifact/<os>/<feature>/<kind>/`, where `<os>` is `android`, `ios`, `macos` or `windows`. A step that looks for candidates before the OS is chosen searches `artifact/*/<feature>/<kind>/`. Documents under `artifact/topics/` are written by hand.
- Completed work in `artifact/` is folded: the working tree keeps the files that `scripts/` or code outside `artifact/` names (checkers read them as data), the README, the closing record, the last version of each document and the last review round of each document; the rest stays in git history under a pushed tag `records/<topic>` on the save commit. While work is in progress, every revision and review round is a new `-vN` file and nothing is overwritten. To find an older record: search the working tree, then the table of folded records in ../artifact/README.md and the closing record's folded-records section (paths and the commit), then `git grep <word> <tag> -- <path>` or `git show <tag>:<path>`; if the topic is unknown, run `git grep` over every tag of `git tag -l 'records/*'`. Details: ../artifact/README.md (文書の残し方と畳み方).

## Common policy

- For platform-specific implementation, apply the corresponding platform rule file.
- Write comment text in English.
- Write user-facing message text in English.
- When adding rules, update this index and place details in each rule file.
- Commit only through the commit-msg workflow (./workflows/commit-msg/workflow.md). Do not run `git commit` directly.

## Working with the user

- When the user has to decide, name the option you recommend and why in one line. Do not present a neutral list of choices.
- Do not offer to stop or pause at a milestone. Finish the step, report the result, and go on to the next one; the user says when to stop. Still ask before anything hard to reverse or outward-facing (commits, pushes, PRs, releases, messages to others).
- Choose the number of subagents or reviewers yourself from the work (distinct viewpoints, not volume), and state the choice in one line.
- Write findings, decisions and remaining work into `artifact/` when they happen, not at release time. An agent's own memory and its session transcripts are only a backup: they stay on one machine, and transcripts are deleted after a retention period.
