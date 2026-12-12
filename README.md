# Vehicle Research Plugins

A small Codex plugin marketplace for the autonomous vehicle project. The prepared **0.9.1** release contains four independently versioned plugins:

| Plugin | Version | Purpose |
| --- | --- | --- |
| Research Workflow | 0.8.1 | Research evidence, resource-aware dispatch, cloud execution and MCP catalog upkeep |
| Engineering Milestones and Stories | 0.3.2 | Product/system milestones, evidence classification, system-first Pages and optional agile epics/stories |
| CAD Topology | 0.1.0 | Native FreeCAD mesh/sketch/solid checks and bounded repairs on copies |
| CAD Assembly Simplification | 0.1.0 | Compare complete alternatives with an intermediate connection or mounting layer |

The lab, documentation site and marketplace are separate repositories. The
plugins supply fifteen skills, fifteen explicit agent roles and standard-library Python
tools. Project evidence and planning artifacts live in the consuming repositories.

Research Workflow 0.8.1 adds bounded MCP verification, project scope guidance,
idle-memory lifecycle rules and `audit-agents`. Package regression checks retain
these rules across upgrades. The currently reviewed installation remains 0.9.0
until the prepared release is reviewed and published.

## Install in Codex

The active source is [autonomousrover/vehicle-research-plugins](https://github.com/autonomousrover/vehicle-research-plugins). The personal `pwdel` repository is retained as a deprecated historical archive.

Install the reviewed 0.9.0 release from Git (independent of any SocialPredict
checkout):

```sh
codex plugin marketplace add autonomousrover/vehicle-research-plugins --ref v0.9.0
codex plugin add research-workflow@vehicle-research-plugins
codex plugin add engineering-story@vehicle-research-plugins
codex plugin add cad-topology@vehicle-research-plugins
codex plugin add cad-simplification@vehicle-research-plugins
```

For development, from this checkout:

```sh
codex plugin marketplace add .
codex plugin add research-workflow@vehicle-research-plugins
codex plugin add engineering-story@vehicle-research-plugins
codex plugin add cad-topology@vehicle-research-plugins
codex plugin add cad-simplification@vehicle-research-plugins
```

Or open the Codex/ChatGPT desktop Plugins Directory, choose **Vehicle Research
Plugins**, and install **Vehicle Research Workflow**. Restart the desktop app
after local plugin changes. Marketplace discovery and installation depend on
the client; the CLI and skills can also be used directly from this checkout.

The package uses the supported `.codex-plugin/plugin.json` compatibility format
and `.agents/plugins/marketplace.json` catalog. See the
[official packaging and marketplace guide](https://developers.openai.com/plugins/build/plugins).

Custom agent roles require a separate explicit project installation:

```sh
python3 plugins/research-workflow/scripts/research.py --root /absolute/path/to/project install-agents
python3 plugins/engineering-story/scripts/milestones.py --root /absolute/path/to/project install-agents
python3 plugins/cad-topology/scripts/geometry.py install-agent --root /absolute/path/to/project
python3 plugins/cad-simplification/scripts/compare.py install-agent --root /absolute/path/to/project
```

This copies TOML definitions into the target `.codex/agents/` without replacing
existing files. It does not modify global Codex configuration. See
[agent roles and routing](plugins/research-workflow/agents/README.md).
The `research_mcp_maintainer` owns configured publication-to-installed-server
refreshes, including connected-client digest verification; it is invoked by
publication workflows and does not run on a schedule.

## Use the skills

| Skill | Use |
| --- | --- |
| `$research-workflow:research-setup` | Connect lab/docs repositories and plan existing-page migration |
| `$research-workflow:job-dispatch` | Supervise bounded jobs, host capacity, worker check-ins and portable cloud/recovery handoffs |
| `$research-workflow:research-plan` | Define stages, dependencies and experiment acceptance criteria |
| `$research-workflow:experiment-notebook` | Record tool versions, evidence, parts/manuals and experimental results |
| `$research-workflow:research-graph` | Register stages and preserve directed historical lineage |
| `$research-workflow:pages-curator` | Maintain engineering references, interactive views, homepage software table and archived showcase navigation |
| `$research-workflow:visual-evidence` | Record figures, actual screenshots and their distinct capture provenance; enforce visual publication policy |
| `$research-workflow:evidence-audit` | Review reproducibility and the claims supported by evidence |
| `$research-workflow:mcp-catalog` | Refresh one generated research JSON catalog and verify source freshness and read-only retrieval |
| `$engineering-story:milestone-mapping` | Classify evidence and define product/system acceptance |
| `$engineering-story:evidence-navigation` | Organize system navigation beneath the visitor-facing showcase |
| `$engineering-story:project-showcase` | Curate 3–4 interactive demonstrations, software usage/N/A and immutable showcase history |
| `$engineering-story:epic-story-writing` | Prepare acceptance-driven engineering epics and stories |
| `$cad-topology:check-geometry` | Classify geometry, audit native FreeCAD models and apply explicit bounded repairs to copies |
| `$cad-simplification:compare-assemblies` | Build a conceptual intermediate layer and compare complete engineering alternatives |

The CAD plugins do not install FreeCAD or launch jobs during installation.
Use [topology requests](plugins/cad-topology/references/geometry-requests.md)
and the [assembly comparison contract](plugins/cad-simplification/references/comparison-contract.md)
for reproducible inputs. The latter treats miniature DIN rail as one possible
part, not a required architecture. Fewer display triangles alone cannot justify
replacing an assembly. Native CAD, meshing and dependency installation follow
Research Workflow's shared-host resource admission.

Example request:

> Use Research Workflow to plan the next crawler experiment. Read both
> repositories' guidance, create its notebook and graph entry, and identify
> which versions, manifests and parts manuals must be captured before execution.

Roles are available when invoked in a supporting Codex client. They are not
background services; no scheduling or publishing is triggered by installation.

For projects declaring a [research-mcp](https://github.com/autonomousrover/research-mcp)
project configuration, `mcp-catalog` keeps the committed source repositories and
one generated `research.json` consistent. Sources remain authoritative; full
notebooks, graph/hierarchy, selected summaries and workflow guidance are exported
with pinned paths, commits and hashes. Raw/binary evidence stays referenced.
The skill covers deterministic export, validation/freshness and positive,
negative and superseded retrieval checks. See the
[catalog procedure](plugins/research-workflow/references/mcp-catalog.md).
The separate server runs locally or on a separately configured host; publishing
its code does not provide a hosted endpoint. Its catalog core is standard-library
Python; the MCP SDK is an optional serving dependency. Installing this plugin
does not install the server or authorize simulation, publishing or global setup.

## Try the sample

Requires Python 3.11 or later; no packages to install. From the marketplace root:

```sh
python3 plugins/research-workflow/scripts/research.py --root examples/crawler validate
python3 plugins/research-workflow/scripts/research.py --root examples/crawler build
python3 plugins/engineering-story/scripts/milestones.py --root examples/crawler validate
python3 plugins/engineering-story/scripts/milestones.py --root examples/crawler build
python3 -m http.server 8000 --directory examples/crawler/research-site
```

Open `http://localhost:8000/` for the notebook index and `graph.html` for clickable
directed history. The example is three **planned demonstration stages**, not an
import of executed crawler research. Its config names the actual documentation
and lab GitHub repositories. Unknown tool versions are displayed explicitly.

## Start a project

Set `CLI` to this checkout's script path and `DOCS_ROOT` to the intended project
directory. The directory must already exist; `init` refuses existing research.

```sh
CLI=/absolute/path/to/vehicle-research-plugins/plugins/research-workflow/scripts/research.py
DOCS_ROOT=/absolute/path/to/documentation-repository
python3 "$CLI" --root "$DOCS_ROOT" init --name "Crawler research"
python3 "$CLI" --root "$DOCS_ROOT" new --id drive-baseline --title "Drive baseline" --stage simulation --question "How does predicted load affect drive energy?"
python3 "$CLI" --root "$DOCS_ROOT" new --id drive-decision --title "Drive design decision" --stage decision --after drive-baseline
python3 "$CLI" --root "$DOCS_ROOT" validate
python3 "$CLI" --root "$DOCS_ROOT" build
```

Fill the Markdown notebook and prepare a JSON metadata patch. Use
`amend --id drive-baseline --patch /path/to/patch.json` to update it with history.
Use `register --record /path/to/record.json` for an existing complete notebook
record (or a JSON array to import several notebooks together), and use
`link --earlier ID --later ID --relation prerequisite_for --rationale
"Why this dependency exists"` for additional relationships.

Every generated stage page includes stage/status and dates, tool/version evidence,
parts/manual links, commit-pinned source links, hashed artifacts, notebook sections
and earlier/later navigation. The graph exports HTML/SVG, JSON and Mermaid.
Completed or failed experiments require versions, immutable sources and artifacts;
planned work shows unresolved metadata. Read the
[research contract](plugins/research-workflow/references/research-contract.md)
for the full record shape and edge meanings.

Existing `autonomous-crawler-docs` pages and its committed-lab report builder
remain authoritative until a deliberate migration. This tool generates a separate
`research-site/`; it does not rewrite existing pages or preserve legacy URLs
automatically. The Pages curator skill covers inventory and migration.

## Milestones and optional stories

Use `$engineering-story:milestone-mapping` to classify every historical node as
evidence, integration, reference or breadcrumb and associate it with product,
system or subsystem targets in `research/hierarchy.json`. Acceptance gates derive
readiness; a finished simulation does not finish a physical system. The overlay
keeps original chronological edges and exact historical evidence intact.

Use `$engineering-story:evidence-navigation` for Project, Systems, Evidence and
History navigation. Recent experiments belong under their systems. The CLI
generates system summaries, acceptance tables, evidence lists and a separate
HTML/SVG/JSON milestone graph. Existing-site integration is explicit.

Use `$engineering-story:epic-story-writing` when a backlog is requested. Its epic
and story templates link outcomes, Given/When/Then criteria, evidence kind,
dependencies and definition of done to unmet acceptance gates. Installation or
milestone mapping does not create stories or external tickets automatically.

Read the [milestone contract](plugins/engineering-story/references/milestone-contract.md)
and [design/verification plan](docs/milestones-and-stories.md).

For a fresh reinstall after refreshing the marketplace source:

```sh
codex plugin remove research-workflow@vehicle-research-plugins
codex plugin add research-workflow@vehicle-research-plugins
codex plugin remove engineering-story@vehicle-research-plugins
codex plugin add engineering-story@vehicle-research-plugins
codex plugin list --marketplace vehicle-research-plugins --json
```

Project agent definitions are separate from plugin caches. Preserve any locally
modified role before replacing it; both explicit installers refuse conflicts.

## Validate and publish

```sh
python3 -m unittest discover -s tests -v
python3 scripts/check_marketplace.py
```

CI runs these checks and builds the sample. A separate **Publish example research
site** workflow runs manually after Pages is configured to use GitHub Actions.
It publishes the demonstration, not the project's existing research website.
For another repository, adapt the
[Pages workflow template](plugins/research-workflow/references/pages-workflow.yml).
See [GitHub's custom Pages workflow guidance](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

Structural validation checks local links and notebook heading fragments, metadata presence, hashes and graph
consistency. Human/agent evidence review still checks scientific conclusions,
manual compatibility, exact version provenance and live external links. The
small Markdown renderer supports headings, paragraphs, code fences and links;
it escapes raw HTML. Rich tables/math can use the existing report builder.

## Extend the marketplace

1. Add `plugins/<plugin-name>/.codex-plugin/plugin.json` and focused skills under
   its `skills/` directory.
2. Add a local-source entry to `.agents/plugins/marketplace.json`, with the
   source path relative to this repository root.
3. Give the plugin its own version, test its capabilities and run the checks.

The initial design and implementation scope are in [docs/design.md](docs/design.md).

## Repeatable visual experiment pages

Research Workflow 0.4.0 assigns figures/screenshots to the explicit
`experiment_visual_recorder` role and `$research-workflow:visual-evidence` skill.
The notebook recorder and Pages curator route through it. The optional project
visual policy freezes historical exemptions and requires new/selected completed
experiments to provide a readable figure and a distinct actual screenshot, linked
to hashed raw evidence. Stage pages display them inline with captions and source
revision/tool/capture provenance; original simulator versions remain unchanged.

Run `research.py --root ROOT visual-audit` for honest legacy coverage gaps. Read
[the visual contract](plugins/research-workflow/references/visual-evidence.md)
for the schema, policy migration, source capture workflow and authenticity limits.
The skill never fabricates screenshots or runs hidden browser capture services.

## Visitor-facing project showcase

Engineering Story 0.2.0 adds `$engineering-story:project-showcase` and the explicit
`engineering_showcase_curator` role. The curator selects 3–4 compelling registered
interactive demonstrations; Pages curator integrates them below the hero with
honest simulation/bench/field scope and notebook/graph links. The permanent
homepage software table lists official repositories/docs and derived experiment
usage or N/A for unexecuted candidates. Exact run versions stay in notebooks.

`showcase.py` validates the opt-in catalog and appends immutable, hashed editions
with archived HTML, interactive assets, ordered captions and frozen experiment
metadata. Its deterministic renderer supplies a homepage gallery/table, a software
page, and dated showcase galleries with a clickable directed progression above
the full historical evidence graph. Earlier editions remain reproducible when
new selections replace them. Unknown historical publication dates are disclosed.

Read the [showcase contract](plugins/engineering-story/references/showcase-contract.md)
for templates, metadata, publication sequencing and CLI commands. Existing-site
integration is explicit: this release adds reusable plugin capabilities and does
not change the live crawler website. Automated checks verify declared file hashes
and links; the curator still operates viewers and audits their dependency closure.


## Publish major interactive experiments

Engineering Story 0.3.0 and Research Workflow 0.6.0 require homepage demonstration
review and software-table reconciliation whenever a new major experiment with an
interactive visualization is published. The best four demos may remain, with an
explicit reasoned review. Executed CAD/layout/export/visualization stages count
as software usage when pinned sources, artifacts and version evidence support
them, retaining their original evidence kind. Older breadboard reports can be
related-history links without claiming a schematic demonstrates physical testing.

Integrate the read-only `showcase.py plan-publication --proposal FILE --check`
gate in the real site builder. It fingerprints proposed/outgoing displays and
blocks a selection/order/preview/claim change until the actual outgoing confirmed
presentation is preserved. A stale archive ID does not satisfy preservation.
Prepared plans remain separate from confirmed publication records. Read
[publication-plan.md](plugins/engineering-story/references/publication-plan.md)
for the JSON interface, archive relocation, recovery and deployment boundary.

These are reusable distribution capabilities. Custom agent TOMLs are not installed
or scheduled by this release, and no consuming site, lab, global configuration,
publication or release is changed automatically.


Marketplace 0.6.1 / Engineering Story 0.3.1 includes homepage evidence-scope labels
and result destinations in display fingerprints. Missing historical fields stay
explicitly unknown; old canonical records recover omitted fields only from their
own immutable frozen cards. Existing archives remain unchanged. Site adapters
comparing archived identities should call `edition_presentation(root, edition)`.

## Resource-aware execution and cloud work

Use `$research-workflow:job-dispatch` before expensive CAD/simulation, mesh exports,
full site builds, large downloads and browser captures. The main coordinator owns
the queue and worker check-ins. The portable Python launcher checks the executing
host, locks a shared reservation ledger, supervises its own process group and
retains a bounded checkpoint/log. Unknown capacity denies admission.

Read the [dispatch contract](plugins/research-workflow/references/job-dispatch.md)
and [cloud setup/recovery procedure](plugins/research-workflow/references/cloud-execution.md).
Default local concurrency is one expensive job. The small remote policy is for
validation; choose CAD budgets from measured runner requirements. External apps,
commands that bypass the launcher and host failure remain outside its guarantees.
Local plugin hooks are not cloud enforcement; this release installs no hidden
global hook, background AI supervisor, scheduler or paid compute.

For ownership migration, rollback and local cutover evidence, see
[the 0.8.0 migration record](docs/migration-0.8.0.md). Historical tags preserve
original commit IDs; original issues, PR discussions, Actions history and release
assets remain accessible in the personal source archive.
