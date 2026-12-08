# CAD Plugins Implementation Plan

> **For agentic workers:** Use `$executing-plans` for bounded implementation;
> skill evaluation and independent review use separate read-only agents.

**Goal:** Ship independently packaged topology checking and alternative assembly
comparison tools matching the approved design.

**Architecture:** Two plugins, each with a short skill, specialist role, CLI and
disclosed references. The topology plugin provides a native FreeCAD adapter;
the comparison plugin consumes explicit measurements/evidence rather than
assuming that abstract geometry proves simplification.

**Tech Stack:** Python 3.11+ standard library, TOML/JSON/Markdown, optional native
FreeCAD Python runtime, existing GitHub Actions validation.

## Global Constraints

- Python CLIs require 3.11+ and the standard library only.
- Each new plugin is independently versioned at 0.1.0.
- Preserve source bytes; create new output directories and refuse collisions.
- Heavy execution uses shared-host resource admission; never bypass denial.
- Abstract geometry and fewer display faces are not engineering acceptance.
- Existing research records, client setup and active CAD work remain unchanged.

## Task 1: Native topology capability

**Files:** `plugins/cad-topology/{.codex-plugin/plugin.json,skills/check-geometry/SKILL.md,agents/cad_geometry_specialist.toml,scripts/*,references/*,examples/*}`;
`tests/test_cad_topology.py`; `tests/native_cad_smoke.py`.

**Interfaces:** Standalone CLI with `--help`, capability inspection and explicit
project agent installation. A native FreeCAD adapter accepts an explicit JSON
request, audits a file and applies named repairs to a copy. Results include
schema version, source SHA-256, runtime versions, parameters, before/after
measurements, failures and pending acceptance. All output is uniquely owned.

- [ ] Write tests first for request validation, unavailable runtimes, unchanged
  source bytes, output collisions and role conflicts. Execute focused tests to
  confirm absence of capability before implementing.
- [ ] Add native audits for mesh, B-rep and sketches and bounded named repairs.
  Expose GUI/manual checks for unsupported operations; avoid speculative APIs.
- [ ] Test pure helpers locally with tiny fixtures. Add actual native smoke
  fixtures for closed/open meshes, valid solids and sketch endpoint gaps.
- [ ] Write the short skill and open-source tool reference with verified links,
  explicit units/tolerances, mesh-vs-solid routing and dispatch procedure.
- [ ] Verify and independently review the task before release integration.

Focused verification: `python3 -m unittest discover -s tests -p 'test_cad_topology.py' -v`.
Expected: all focused tests pass; native checks are explicitly deferred to CI.

## Task 2: Deterministic assembly comparison

**Files:** `plugins/cad-simplification/{.codex-plugin/plugin.json,skills/compare-assemblies/SKILL.md,agents/assembly_simplification_specialist.toml,scripts/compare.py,references/*,examples/*}`;
`tests/test_cad_simplification.py`.

**Interfaces:** `compare.py compare INPUT --output NEW_DIRECTORY` validates the
comparison, writes stable JSON and Markdown, and preserves its input.
`compare.py install-agent --root PROJECT` installs only its one agent.
Pure `compare(data)` returns a report without I/O. `null` measurements/checks
stay unknown. Named engineering objectives have a direction, minimum improvement
and allowed regression; required checks use pass/fail/unknown with evidence.

- [ ] Write failing tests for a fully specified beneficial candidate, an
  abstract box with missing hardware, functional mismatch, failed/unknown
  physical gates, tradeoffs exceeding budget, missing evidence and display-only
  improvement. Include invalid numeric values, duplicate IDs and collisions.
- [ ] Implement validation and transparent deltas without arbitrary weighted
  scoring. Use exact enum recommendations from the design.
- [ ] Write canonical comparison JSON and a readable report using exclusive
  output creation. Add a runnable conceptual example and explicit role installer.
- [ ] Write skill, agent and comparison contract; independently forward-test
  realistic requests against the example and inspect actual artifacts.

Focused verification: `python3 -m unittest discover -s tests -p 'test_cad_simplification.py' -v`.
Expected: all tests pass, including insufficient-evidence and regression cases.

## Task 3: Marketplace integration and hosted verification

**Files:** `.agents/plugins/marketplace.json`, `marketplace-release.json`,
`README.md`, `CHANGELOG.md`, `tests/test_release.py`, `.github/workflows/cad-native.yml`.

- [ ] Add both independently versioned plugins to the catalog and next marketplace
  release. Update release tests for four ZIPs and include both new agent/skill
  assets and local reference closure.
- [ ] Add bounded hosted native verification using actual FreeCAD packages and
  the packaged dispatcher on the executing host. Retain logs on failure.
- [ ] Run `python3 scripts/check_marketplace.py` and focused unit tests locally.
  Local disk admission is denied; keep full-suite/native work hosted.
- [ ] Run full hosted `python3 -m unittest discover -s tests -v` plus existing
  sample validation/build steps and the native smoke job.
- [ ] Review the whole diff and fix material findings. Verify reproducible ZIPs,
  check final branch state and provide a concrete reviewable result.

## Progress and evidence

- Base: `80a26a128db92119dc9ee6333386d8a2f4348529`, checked against remote main.
- Native worktree request did not return; a separate small local clone isolates edits.
- Shared local dispatcher denied heavy work: free disk below the 20 GiB reserve.
- Baseline skill scenario evaluation already made appropriate decisions. New
  skills add executable capabilities and evidence contracts, not extra discipline
  rules based on an invented behavioral failure.
- Initial full synthetic suite: 150 tests passed, with process-observation
  permission required by the existing cleanup tests. Marketplace checker and
  package/reference closure checks passed. Native fixture execution is pending
  the hosted job; no local expensive job was admitted.
