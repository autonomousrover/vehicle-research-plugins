# Resource-aware dispatch and marketplace succession

The user approved copying the marketplace with full history into AutonomousRover,
adding dispatch/cloud methodology, releasing and installing it locally, then
deprecating and archiving the personal source. This is a repository copy, not a
GitHub ownership transfer. Existing lab/docs ownership and research evidence stay
unchanged. The SocialPredict checkout is not the destination or installation source.

## Acceptance

- Preserve source branch/tag object IDs and all reachable commits in the new repo.
- Keep stable marketplace/plugin identities. Release research-workflow 0.8.0 and
  marketplace 0.8.0; engineering-story remains independently versioned unless changed.
- The main coordinator owns a queue and authorizes bounded worker stages. Workers
  report ownership, backend, reservation/job ID, progress, checkpoint, results and
  cleanup; no recursive delegation or unreserved expensive work.
- A Python 3.11+ standard-library launcher checks macOS/Linux host capacity, denies
  missing capacity, uses one host-wide locked reservation ledger, supervises its
  own process group, bounds memory/scratch/output/time, cleans only owned scratch,
  and preserves terminal checkpoints. No automatic retries or provider purchases.
- Cloud instructions use pinned Git inputs, the same launcher and commands,
  explicit permissions, durable artifacts and manifest hashes. Local plugin hooks
  are not presented as cloud enforcement. Installation is not a cloud deployment.
- Tests cover resource denial, telemetry loss, concurrency, subprocess cleanup,
  timeout, output/scratch budgets and checkpoint recovery without stressing the Mac.
- Keep existing research validation and deterministic packages passing. Verify a
  small hosted job, publish checksummed packages, and test skill behavior independently.
- Switch the local marketplace to the tagged organization Git source, verify
  resolver versions and installed bytes, and preserve customized project roles.
- Remove the verified-clean vehicle checkout from SocialPredict after cutover.
- Only after replacement verification, add a successor notice to the personal
  repository and archive it. Preserve its releases, issues, PRs and run history.

## Boundaries

An agent or hook is not an OS resource guarantee. Commands outside the launcher,
unrelated applications, sudden allocations and host failure remain outside its
control. Recovery must work from persisted source/run IDs and checkpoints.
Native skill discovery in an already-running chat may require a fresh session;
report resolver, installed files and actual behavioral checks separately.

## Baseline

Source main: `6a81970897d8430f20c49ea4c6ee12dd1a465f26` (v0.7.2).
Local installed: research-workflow 0.7.2, engineering-story 0.3.2.
Baseline: 87 unit tests pass and marketplace validation passes.
The independent pressure scenario found no resource thresholds, shared admission,
runtime supervision or recovery/remote execution contract in the existing skills.
