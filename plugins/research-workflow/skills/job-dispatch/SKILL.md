---
name: job-dispatch
description: Use before launching or resuming resource-intensive research jobs, delegating experiment work, or choosing local, GitHub Actions or Codex Cloud execution.
---

# Dispatch research jobs

Resolve `PLUGIN_ROOT` as two levels above this skill folder. Read
[the dispatch contract](../../references/job-dispatch.md). For remote execution,
also read [the cloud procedure](../../references/cloud-execution.md).

The main agent is the dispatcher. Use `job_dispatcher` guidance directly when a
custom role is not installed; do not add a second AI supervisor merely to poll.
Before resuming, inspect actual process/run handles and the last verified
checkpoint. A stale timestamp or interrupted observation is not a failed job.

Before expensive simulation, CAD, export, browser capture, dependency install,
large download or full site build:

1. Declare source revision, command, host/backend, input/output locations,
   acceptance criteria, budgets and checkpoint. Small reads need no job reservation.
2. Run `python3 "$PLUGIN_ROOT/scripts/job_dispatch.py" check --workspace ROOT`.
   On remote hosts, pass their reviewed `--policy POLICY`. Unknown telemetry or
   denied admission means queue, reduce the job or select an authorized remote
   backend. RAM is not a substitute for exhausted disk.
3. Launch through the same script's `run --workspace ROOT --job-id ID -- COMMAND`.
   Pass the same policy and shared host state used for admission. A prior `check`
   is advisory; `run` obtains a fresh locked reservation. Never bypass denial by
   calling the expensive command directly or choosing isolated per-project state.
4. Inspect the durable terminal checkpoint, exit status, outputs and cleanup.
   Keep research evidence/provenance in its owning repository. A process exit
   alone does not establish scientific or product acceptance.

Workers receive disjoint file ownership and one bounded stage. They check in at
start, before a new expensive operation, on a meaningful change/blocker and at
completion: job/reservation ID, backend/run handle, checkpoint, next operation,
result paths and cleanup. They do not recursively delegate or retry without the
dispatcher's decision. Messages are asynchronous; resource reservations provide
admission, not conversational promises. One integration owner writes shared ledgers.

Use existing hosted workflows for repeatable heavy execution. Codex Cloud is an
optional engineering workspace with its own limits, access and usage allowance.
Do not infer cloud access from a local token or install. Preserve pinned commands,
durable artifacts and a provider-independent handoff. A blocked local job remains
blocked until an actual alternate run is confirmed. No automatic spending,
scheduling, credential changes or resource-limit relaxation.
