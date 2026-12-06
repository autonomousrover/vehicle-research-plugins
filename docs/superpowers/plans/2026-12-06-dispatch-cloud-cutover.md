# Dispatcher and cloud cutover implementation plan

> Execute the approved design task by task. Root owns migration, documentation,
> release and cutover; the launcher worker owns its script, policy and tests.

**Goal:** release the portable resource-controlled research workflow from the
AutonomousRover marketplace, switch the local installation and archive its source.

**Architecture:** retain existing plugin identities. Extend research coordination
with a focused dispatch skill/role and a standard-library guarded job launcher.
Keep cloud execution provider-independent through ordinary commands and pinned
inputs; store project evidence in consuming repositories.

**Tech stack:** Python 3.11+, Git, GitHub Actions, Codex plugin CLI.

## Global constraints

- Preserve source commit IDs, branches/tags and immutable research evidence.
- Shared state is per executing host, not per project. Unknown capacity denies
  expensive admission. Monitor, terminate and clean only owned processes/files.
- No external Python dependencies, automatic retries, paid provisioning or scheduler.
- Keep the working installation until release verification; archive the old repo last.

## Task 1: Copy and checkpoint

- [x] Inspect source refs, existing install and repository guidance.
- [x] Run baseline: `python3 -B -m unittest discover -s tests -v` (87 pass).
- [x] Create successor and push original heads/tags with unchanged object IDs.
- [ ] Compare remote heads/tags and committed object reachability; save proof.
- [ ] Save old install registration and customized role hashes for rollback.

## Task 2: Guarded execution and skill integration

Files: `plugins/research-workflow/scripts/job_dispatch.py`,
`references/dispatch-policy.json`, `references/job-dispatch.md`,
`references/cloud-execution.md`, `skills/job-dispatch/SKILL.md`,
`agents/job_dispatcher.toml`, existing coordinator/planning/capture entrypoints,
and `tests/test_job_dispatch.py`.

- [x] Independent baseline pressure scenario: existing guidance lacks resource admission.
- [ ] Write failing tests for denial, reservations and subprocess lifecycle.
- [ ] Implement `status`, `check`, `run` with explicit workspace, policy and job ID.
- [ ] Add worker check-in/routing and cloud setup/recovery instructions.
- [ ] Forward-test denied telemetry/low disk and independent worker handoff.
- [ ] Run unit suite, package-reference closure and actual small hosted smoke job.

## Task 3: Release and installation

Files: plugin manifest, marketplace-release.json, README.md, CHANGELOG.md,
tests/test_release.py, `.github/workflows/dispatch-smoke.yml` and release notes.

- [ ] Bump research-workflow and marketplace to 0.8.0; retain engineering-story version.
- [ ] Run `python3 scripts/check_marketplace.py` and all 3.11/3.13 hosted checks.
- [ ] Run `python3 scripts/package_release.py --output OUTPUT` twice; compare hashes.
- [ ] Tag/release verified source with ZIPs, SHA256SUMS and migration instructions.
- [ ] Register `autonomousrover/vehicle-research-plugins --ref v0.8.0` and reinstall
  the two stable plugin IDs; inspect resolver version/source and compare cache hashes.
- [ ] Install resource dispatcher/coordinator guidance into this project while
  preserving unrelated/customized roles. Verify a fresh-session behavior check.
- [ ] Remove the verified-clean obsolete vehicle checkout from SocialPredict.

## Task 4: Source retirement and completion audit

- [ ] Add deprecation notice and new installation link to source README/description.
- [ ] Verify the successor release and local cutover again, then archive source.
- [ ] Prove every acceptance item from current GitHub/local state; report any
  native-client restart or unavailable cloud UI requirement without claiming it ran.
