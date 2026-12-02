# Showcase release verification — 2026-12-02

Scope: marketplace 0.5.0, Engineering Story 0.2.0, Research Workflow 0.5.0.
This release changes reusable plugin capabilities, not the live crawler site.

## Requirements and evidence

| Requirement | Implementation / verification |
| --- | --- |
| 3–4 compelling demonstrations linked to registered experiments | project-showcase skill, explicit curator role, card validation/rendering and notebook/graph links |
| Actual interactive references alongside screenshots | Pages/visual recorder routing; frozen viewer HTML hash, declared dependency assets and source pin; browser control exercised in isolated fixture |
| Permanent top-homepage open-source software table | Catalog template, official repo/docs/license references, generated table and site-integration requirement |
| Actual usage or N/A | Exact software-name joins, recorded run/version evidence; planned candidates stay N/A; missing catalog identities rejected |
| Original and replaced feature sets retained | Append-only edition IDs/files, HTML/assets/source hashes, ordered captions and frozen experiment/catalog metadata |
| Incomplete early historical sets | Early legacy_import editions preserve original HTML and disclose mapping/date gaps without fabricated experiments |
| Directed history above full research DAG | Clickable earlier→later edition progression, galleries/previous-next links, JSON/Mermaid export, followed by full graph/link |
| Preserve existing research/navigation | Separate overlay; unchanged experiment schema, hierarchy, evidence hashes and chronological DAG |
| Safe/repeatable rendering | Dedicated generated directory, no archive inputs inside output, canonical path checks, escaped text and deterministic build/check |

## Executed checks

- Installed-skill read-only baseline identified missing catalog, showcase and archive semantics.
- New helper tests observed missing capability before implementation; later review reproductions became failing regression tests before fixes.
- 67 unittest cases passed on Python 3.11 and Python 3.15, including 15 presentation/usage/archive/output tests.
- Marketplace checker passed: 7 Research Workflow skills, 4 Engineering Story skills, 11 agent TOMLs.
- Skill-creator quick_validate passed for the new skill and all three changed skill entrypoints, using a temporary PyYAML development environment. Distributed CLI remains standard-library-only.
- Both existing research and milestone example validators/builders passed; milestone build --check passed.
- Repeated per-plugin ZIP builds produced identical checksums; packaging tests check new skill/role/helper/contract presence.
- Independent review found and verified fixes for URL-encoded archive overlap, contradictory known dates across unknown dates, and missing legacy-edition representation. Re-review found no blocking issue.
- Independent skill application created two explicitly synthetic isolated editions. 187 fixture assertions, 117 overlay/archive links and 72 integrated-preview links passed; prior edition/asset bytes stayed unchanged.
- Browser inspection confirmed the generated software usage/N/A table, edition order above the research graph, notebook/viewer links, an interactive disclosure changing state and desktop/mobile rendering. Viewport was restored afterward.

## Boundaries

The fixture has placeholder previews, source commits, external tool links and
notebook/graph content. Its interactive controls expose frozen metadata, not a
physics replay. Neither the test nor this release establishes real experiment
findings, licenses, hardware readiness or a real publication date. Real-site
rollout requires source-backed recovery, meaningful previews, dependency-closure
review, actual viewer operation and authorized site publication.

Overlay validation checks declarations, references, available hashes and
chronology; evidence-audit and Pages curation establish scientific claims,
publication truth, official license/source identity and live interaction.
