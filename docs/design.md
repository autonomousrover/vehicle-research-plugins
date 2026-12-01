# Vehicle research marketplace scaffold

The marketplace holds independent plugins under `plugins/`. Its first plugin,
`research-workflow`, organizes research across an executable lab and a published
documentation repository. The existing repositories remain unchanged by scaffold
creation. This is an initial working toolchain, not an imported research history.

## Decision

Use a versioned JSON registry and Markdown notebooks in the documentation repo.
Generate static HTML, a directed SVG graph, JSON export and Mermaid from that
registry. Compared with a graph database, files need no service and preserve
history in Git. Compared with instructions alone, a small Python standard-library
CLI can enforce page coverage, provenance and reproducibility rules in CI.

Each record has a permanent ID, research stage, status, evidence kind, dates,
question, source snapshots, software versions, parts/manuals, artifacts, notebook
and next steps. Unknown values require explicit reasons and block completed or
failed experimental records. Planned work can retain unknowns. Failed work is
published with its observations. Software is recorded per stage; later upgrades
never silently change historical metadata.

Edges always run from earlier work to later work. `informs`, `prerequisite_for`,
`validates`, `refutes`, and `superseded_by` have one documented direction. A new
experiment revisiting an old question gets a new node. The progression graph is
acyclic; citations are metadata, not progression edges. Branches and merges are
supported. Git tracks edits; an append-only event ledger records explicit stage
creation and changes without inventing a retrospective chronology.

## Components

- Six scoped skills: setup, planning, experiment notebook, graph maintenance,
  Pages curation, and evidence audit.
- Five Codex TOML agents: coordinator, experiment recorder, graph curator, Pages
  curator and evidence auditor. An explicit installer copies them into a target
  project's `.codex/agents/` without replacing existing definitions.
- A CLI for initialization, registration, validation and deterministic builds.
  It accepts an explicit project root and never guesses which repository to edit.
- A starter project, notebook template, GitHub Actions validation and an opt-in
  Pages deployment workflow. No daemon, hooks, external LLM, graph service or
  automatic publishing is needed.

## Acceptance

Run end-to-end tests for fresh initialization, notebook creation and registration,
duplicate prevention, missing versions, unpinned sources, broken local links,
orphan notebooks, cycles, traversal escapes, graph navigation, deterministic
builds and agent installation conflicts. Validate marketplace/plugin metadata
and run a second-agent review. Native plugin installation and live GitHub Pages
deployment require separate runtime checks and are not implied by local tests.
