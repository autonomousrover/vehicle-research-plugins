# Resource admission and worker supervision

The main research coordinator is the dispatcher. This role does not require a
second always-running agent or a scheduler. Use a small process supervisor for
mechanical checks and agent messages for decisions and bounded handoffs.

## Admission

Run the packaged `scripts/job_dispatch.py` on the host executing the job. Its
`status`, `check` and `run` commands emit JSON. `status` reports observations;
`check` predicts admission; only `run` atomically reserves a slot and supervises
the command. All participating chats on one host use the same state root, including
jobs from different projects. Do not create one state root per worker/project.

The packaged [local policy](dispatch-policy.json) starts with one concurrent job,
20 GiB disk reserve, 2 GiB available memory, 2 GiB job RSS, 512 MiB owned scratch,
1 MiB output and 30 minutes runtime. These are conservative operating defaults,
not universal platform limits or an OS guarantee. Review a different policy for
another host/workload; reserve headroom for the OS and unrelated applications.
The [remote policy](remote-dispatch-policy.json) is for small validation jobs,
not permission to move a full CAD workload to an undersized VM.

```sh
python3 /path/to/research-workflow/scripts/job_dispatch.py status --workspace "$PWD"
python3 /path/to/research-workflow/scripts/job_dispatch.py check --workspace "$PWD"
python3 /path/to/research-workflow/scripts/job_dispatch.py run \
  --workspace "$PWD" --job-id docs-validation-01 -- python3 scripts/check_research.py
```

Use `--help` for command options. A nonzero admission result means no command may
start. Treat missing memory/process observations as unknown. macOS available
memory may be an estimate; retain its source and estimate flag in the checkpoint.
Do not provide synthetic telemetry to a production launch. Tests inject readings
inside the test harness, without allocating large amounts of memory or disk.

## Supervision and recovery

The launcher owns a process session/group and one uniquely created scratch
directory. It sets temporary-directory/thread-limit environment values, monitors
budgets and persists a bounded checkpoint/log. Only its owned process group and
scratch are eligible for termination/deletion. Job outputs that must survive
belong in an explicit durable output location, not temporary scratch.
Run trusted commands that stay in the owned process group; detached sessions
escape that boundary. Checkpoints record command arguments in private state, so
provide secrets through the supported environment/secret mechanism, not arguments.

Read the terminal checkpoint and check actual output hashes and acceptance gates.
A timeout/resource stop is evidence of that stop, not a completed experiment.
Keep failed research, input/source versions and original producing tool versions.
Register a new execution separately when research policy requires it.

Never reclaim a live reservation solely because a heartbeat is old. Inspect the
recorded owner PID and actual run/process handle. Unknown liveness holds the slot;
an actual dead owner permits stale cleanup. PID reuse may conservatively hold a
slot and need manual inspection. Do not delete shared state to force admission.

For a restart, save source revision/branch, dirty/untracked changes, input hashes,
remote run IDs, completed outputs, failed checks and exact next command. Preserve
valuable work from system temporary directories before reboot or cleanup.

## Worker messages

Workers report at start, before another expensive step, on meaningful changes or
blockers, and at completion. Include: task/file owner, source revision, backend,
job/reservation/run ID, checkpoint, output paths, measured/unknown resources,
next operation and cleanup status. The dispatcher grants bounded work, serializes
shared research writes and combines evidence. Workers do not recursively spawn
agents, launch hidden background services or retry indefinitely.

Agent interruption is not a substitute for verifying subprocess cleanup. Agent
messages arrive at tool/message boundaries; they are not synchronous locks.
The launcher handles mechanical admission and cleanup, while the dispatcher
handles dependencies, scientific acceptance and backend choice.

## Enforcement scope

Commands that bypass this launcher, unrelated applications, sudden allocations,
privileged child processes and host/agent termination remain outside its control.
Checks are samples; a job can allocate between samples. Never promise that this
prevents all memory/disk failures. Linux cgroups/container limits can add stronger
OS controls on a separately configured runner.

Local Codex hooks can be an additional reviewed entry-point check. This release
does not silently install global hooks or claim every skill invocation is hooked.
Keep essential enforcement in the launcher. Plugin hooks require client trust,
and local command/plugin hooks do not automatically run under cloud orchestration.
See [Codex hooks](https://learn.chatgpt.com/docs/hooks).
