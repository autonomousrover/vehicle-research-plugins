# Portable remote research execution

Use Codex Cloud for bounded engineering investigation/editing and existing hosted
workflows for repeatable computation. A hosted runner means a machine supplied by
GitHub or another configured provider, not a self-hosted runner on the user's Mac.
An alternate backend is available only after actual access/setup is verified.

## Choose the executing host

| Work | Starting location |
| --- | --- |
| Read a small report, choose the next stage, review a figure | Current agent |
| CAD/native exports, large browser views, full site build, repeated checks | Existing GitHub-hosted workflow with pinned tools |
| Investigate remote failures or edit code while the Mac is unavailable | Codex Cloud task with required repository access |
| Job larger than the available runner | A separately authorized VM/batch runner; record its capacity first |
| USB/bench hardware, macOS-only application | Suitable local host with explicit capacity admission |

Capacity is host-specific. Current Codex Cloud defaults vary by plan and may be
smaller than a laptop. Check [environment specifications](https://learn.chatgpt.com/docs/environments/cloud-environments)
instead of assuming unlimited RAM/disk. No agent may purchase compute, relax
network permissions or create credentials just because local admission failed.

## Prepare a Codex Cloud environment

1. Choose **Work in > Cloud**, then create/select an environment. Connect only
   the needed source repositories. Keep the marketplace, lab and docs separate.
2. Select a reviewed marketplace release (`v0.8.0` for this procedure). Put a
   reproducible setup script in the consuming repository, including its exact Git
   commit/lockfile/tool versions. Do not make a VM's remembered state the only setup.
3. Make `research-workflow` available using supported plugin installation, or a
   pinned checkout with its scripts and selected skill instructions. Personal
   Mac skills and project custom-agent files do not automatically sync. Verify
   actual discovery; a file existing on disk is not proof the client loaded it.
4. Allow the package/vendor/Git/artifact destinations the task needs. Supply
   narrowly scoped secrets using the environment's supported secret mechanism;
   never commit values or print full environment variables. Local tokens, local
   MCP processes and Mac filesystem paths are not remote configuration.
5. Test runtime versions and a small guarded command before publishing/reusing
   the environment. Keep browser tooling optional unless the task needs it.

For this standard-library marketplace, setup requires Python 3.11+ and Git. No
Python package installation is needed:

```sh
python3 --version
git rev-parse HEAD
python3 plugins/research-workflow/scripts/job_dispatch.py status --workspace "$PWD"
python3 plugins/research-workflow/scripts/job_dispatch.py run \
  --workspace "$PWD" \
  --policy plugins/research-workflow/references/remote-dispatch-policy.json \
  --job-id marketplace-validation-01 -- python3 scripts/check_marketplace.py
```

The remote policy budgets a small validation job, not a CAD simulation. Derive a
reviewed workload policy from observed host capacity and expected peak use. All
chats on a shared remote host use the same state root; separate task VMs naturally
have separate resources. Admission and supervision run on the executing host.

Cloud orchestration does not support local command/plugin hooks as equivalent
enforcement. Use the portable launcher for mechanical checks, checkpointing and
cleanup. Read [current hook coverage](https://learn.chatgpt.com/docs/hooks).
Installation of a skill is not creation of a cloud environment, a remote run or
a scheduler. Report each of those states explicitly.

## GitHub Actions execution

Prefer existing project workflows with a frozen source revision, pinned native
tools and explicit input/output manifests. The marketplace's `Dispatch smoke`
workflow demonstrates a small guarded Linux command and retains its checkpoint.
Use `gh workflow run WORKFLOW --repo OWNER/REPO --ref REF` only when the workflow
exists and execution is authorized. Record the returned/listed run ID and exact
head SHA. Query that ID with `gh run view RUN_ID --repo OWNER/REPO`.

An observation timeout does not establish job failure. Recheck the same live run;
do not submit a duplicate just because polling failed. Keep one controller for
dispatch and one writer for shared research integration. Remote workflow
concurrency, timeout and artifact-retention settings complement launcher limits.

## Checkpoint and hand back

Before a stage, persist source SHA/branch, relevant uncommitted changes, command,
inputs/hashes, acceptance, host/tool versions, budgets and expected artifact paths.
At each completed stage, persist the run ID, output manifest/hashes, failed
checks, scientific limits, terminal launcher status and exact next command.

Commit source and small reports. Put large native outputs in appropriate durable
artifact/release/object storage with recorded hashes and retention. Download only
needed summaries/previews to the Mac. Preserve existing evidence; changing the
storage strategy does not authorize deleting history or raw research.

Verify the stored artifacts independently before claiming completion. A running
VM, green workflow, screenshot or exported mesh alone does not pass scientific or
hardware acceptance gates. Connect evidence through the existing research contract.
On resumption, inspect actual saved outputs and live run handles before launching.

## Usage and exit path

Scope one bounded task, cap concurrency/retries and stop on unmet prerequisites.
Use scripts for repetitive computation and compact reports for agent review.
Track Codex usage separately from runner compute, artifact storage and bandwidth.
Local and cloud chats share plan allowances; see [pricing/usage](https://learn.chatgpt.com/docs/pricing).
Do not promise a script-level runtime budget is a billing cap.

Keep the same command, lockfiles/container recipe, Git revision and output schema
usable on another Linux VM or local host. Store project decisions and recovery
instructions in version control, not only the conversation or cloud filesystem.
The optional backend must be replaceable without rewriting the experiment.
