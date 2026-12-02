# Project Showcase Implementation Plan

> **For agentic workers:** Use inline execution with test-first checks and independent skill/release review. The user authorized commit, push, merge to main and local reinstallation.

**Goal:** Release the agreed showcase skill/agent, permanent software index and preserved showcase history as reusable plugin capabilities.

**Architecture:** Engineering Story owns the presentation overlay; Research Workflow owns site integration and historical experiment provenance. Presentation metadata references existing experiments and freezes each published edition separately. No live crawler website changes are part of this plugin release.

**Tech Stack:** Markdown skills/contracts, TOML roles, Python 3.11+ standard library, native Codex plugin CLI.

## Global Constraints

Preserve experiment IDs, historical versions, raw evidence, research DAG and Project/Systems/Evidence/History hierarchy. Display 3–4 selected demonstrations; distinguish modeled and measured scope. Use actual recorded software usage or N/A. Archive earlier→later feature sets without inventing dates or rewriting prior editions. Preserve interactive references and immutable source/asset records. Plugin installation does not publish sites or schedule agents.

### Task 1: Presentation overlay and skills

- [x] Run installed-skill baseline scenario and record missing behavior.
- [x] Add `tests/test_showcase.py` for usage joins/N/A, immutable edition recording, missing assets/IDs, escaping, directed history, output safety and deterministic rendering; observe missing implementation failure.
- [x] Add `plugins/engineering-story/scripts/showcase.py`: `validate(root)`, `record(root, draft)`, `build(root, check=False)` and `--root ROOT validate|record --draft FILE|build [--check]`.
- [x] Add `references/showcase-contract.md` and a complete `templates/software.json` and `templates/showcase.json`; schema/CLI examples live in the contract.
- [x] Add `skills/project-showcase/SKILL.md` and `agents/engineering_showcase_curator.toml`; route selection through the skill and integration through Pages curator.
- [x] Update evidence-navigation, Pages curator, visual-evidence and relevant role routing for interactive assets, catalog and archive duties.
- [x] Run helper tests and independent realistic application scenario; correct demonstrated gaps.

### Task 2: Release and installation

- [x] Update marketplace to 0.5.0, Engineering Story to 0.2.0, Research Workflow to 0.5.0; update manifests, README, changelog and release tests.
- [x] Run full unittest suite, marketplace checks, both example builders and reproducible ZIP packaging. Inspect generated presentation fixture.
- [x] Independent review before merge; resolve material issues.
- [x] Commit feature branch; push and merge verified commit to main; verify GitHub main SHA and CI. Tag/package v0.5.0 release.
- [x] Refresh the existing local marketplace source without overwriting unrelated files; reinstall both plugins with native CLI and verify installed versions/cache contents.
- [x] Verify every requirement against authoritative source, remote main, release and local installation before marking goal complete.

## Baseline evidence

The read-only baseline agent identified that existing skills lack canonical showcase selection, software-catalog usage semantics, append-only editions, replacement lifecycle and generated showcase-history checks. Existing screenshot provenance remains required; interactive demonstrations are complementary published artifacts.


## Completion record

Implementation/release commit: `22d3f3699d8d9a4d7a88690391eef2f60d2e7d63`.
Both branch and main GitHub checks passed (Python 3.11/3.13).
Published tag/release: https://github.com/pwdel/vehicle-research-plugins/releases/tag/v0.5.0
Remote ZIP digests match the locally reproduced packages. The original local
marketplace checkout is on main. Native Codex remove/add reinstalled both plugins
and list confirms installed/enabled: Research Workflow 0.5.0, Engineering Story
0.2.0. All 42 distributed plugin files match their installed caches byte-for-byte;
the cached CLI validates/build-checks the two-edition fixture. Both crawler projects
have all 11 matching role definitions; 8 new/updated files were installed with
backups of replacements. Live website content was not changed.
