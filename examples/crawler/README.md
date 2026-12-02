# Planned crawler demonstration

This is a synthetic workflow example naming the two actual project repositories.
Its three planned records illustrate branching research: frame a question, then
plan mechanics and carrier-layout work independently. They do not describe
executed runs or replace the project's existing research history.

Exact software versions, producing commits, artifacts and hardware manuals are
intentionally unselected. The pages label those gaps. To import actual earlier
work, use historical manifests and source-backed dates, and retain existing URLs
through the migration process in the Pages curator skill.

Build from the marketplace root:

```sh
python3 plugins/research-workflow/scripts/research.py --root examples/crawler build
```

The untracked `research-site/` output includes an index, directed graph and three
notebook pages. Serve it with a static HTTP server; no external JavaScript is used.
The Engineering Story demonstration adds `research/hierarchy.json`. After building
the chronological research site, run the milestone CLI and open
`milestones/index.html` or `milestones/graph.html`. Its product and two systems
remain planned. The overlay classifies all three demonstration records and does
not change their original research identities or claim actual vehicle evidence.
