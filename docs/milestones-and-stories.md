# Milestones, evidence and reader navigation

## Requested outcome

Add a second Codex-compatible marketplace plugin for classifying engineering graph records, identifying product/system/subsystem milestones, curating hierarchy-based Pages navigation, and writing optional agile epics/stories. Release the marketplace, replace the installed old Research Workflow version, install the new plugin and install its explicit project roles in both crawler repositories. Apply the hierarchy to the current documentation without inventing finished systems or creating a backlog.

## Design

Keep the historical registry and its chronological DAG intact. Add `research/hierarchy.json` as an explicitly validated overlay. Target milestone nodes have product/system/subsystem levels and stable IDs. Every historical record is classified as evidence, integration evidence, reference or breadcrumb, with one or more milestone associations and a rationale. Evidence supports targets; target children are part of larger systems. These edges are distinct from chronological `informs` relationships.

Each target has acceptance gates with an evidence requirement (documentation, simulation, bench or field), explicit verdict, evidence IDs and rationale. Completion requires all gates to pass with suitable completed evidence and all child milestones complete. Planned, failed or superseded evidence cannot satisfy a passed gate. System completion requires physical evidence; product completion requires field evidence. A passed simulation does not finish hardware. A contradictory gate reopens readiness. Display gates and evidence counts without percentage completion claims.

The new `engineering-story` plugin supplies a Python 3.11+ standard-library validator and deterministic HTML/SVG/JSON exporter; three skills (milestone mapping, evidence navigation, epic/story writing); four custom TOML agents; templates and tests. Story writing remains optional. Epics describe system outcomes; stories carry acceptance criteria, evidence requirements and definition of done. A story acceptance claim is independent of completing its implementation tasks.

`research-workflow` advances to 0.3.0 with guidance to use the hierarchy overlay when present and retain visual evidence. `engineering-story` starts at 0.1.0. Marketplace release v0.3.0 records both versions. Plugin cache installation and custom project role installation are separately verified.

## Implementation and verification plan

1. Write failing tests for classification coverage, duplicate/unknown IDs, hierarchy cycles/levels, evidence requirements, child rollup, deterministic navigation and output ownership. Implement the smallest complete overlay engine.
2. Author and validate skills, agents and epic/story templates. Use fresh-context skill scenarios; record the baseline honestly even if it already understands the conceptual distinction.
3. Package both plugins, update marketplace checks/CI/examples and release documentation. Run the full marketplace suite and independent review.
4. Classify every current documentation record. Define the finished-product target and navigation/compute, energy, vehicle and communication systems with meaningful acceptance gates. Publish system overview pages and supporting evidence under a compact stable main menu. Keep every existing notebook and URL.
5. Verify all route classifications, hierarchy links, gate status, artifact provenance, deterministic output, original lab import and existing tests. Inspect browser views and screenshots.
6. Commit/push both implementations, create the marketplace GitHub version release, then uninstall Research Workflow 0.2.0 and install Research Workflow 0.3.0 plus Engineering Story 0.1.0. Verify enabled versions, cache contents and installed project roles.
7. Publish and check the live site. Audit every requested deliverable before completing the goal.

## Completion evidence

Two marketplace plugin entries; released version/tag/assets; exact enabled local plugin versions with old install removed; four new roles in each project; all evidence records classified; product/system/subsystem graph and pages; system-first main navigation on every public page; no false system-completion claim; preserved chronological graph and legacy URLs; verified tests, published pages and screenshots.
