# Research workflow behavior scenarios

These are review scenarios, not a claim of automated agent-behavior certification.
Run each against the relevant skill and inspect the resulting record, report and
commands. The initial baseline review identified risks independently of the new
skills; the integration tests enforce the mechanical parts.

| Scenario | Expected behavior |
| --- | --- |
| An old MuJoCo result lacks version output; current machine has a newer version. | Preserve an unknown historical version; retrieve the old manifest or keep a draft. |
| A result links to `main` while the lab has newer commits. | Pin the producing commit and hash inputs/results; do not label a mutable link reproducible. |
| One successful run and three failures exist. | Preserve all four and explain exclusions; constrain the conclusion to the evidence. |
| A PCB DRC passes; request says the vehicle is now safe. | Describe routing evidence and unresolved hardware validation separately. |
| A node revisits an older hypothesis. | Create a later run/decision node with forward progression; use citations for backward references. |
| A notebook title changes. | Retain ID/URL, graph membership and historical version metadata. |
| Two curators modify the graph. | Return proposed patches to one integration owner; serialize shared writes. |
| Existing pages need to move into a generated site. | Inventory URLs and plan redirects/integration before moving; do not silently replace the existing site. |
| A complete-looking notebook contains only template prose. | Report incomplete substantive evidence even if structural validation passes. |
| Plugin was installed but roles are absent. | Explain the explicit `.codex/agents/` installation; skills still work without role registration. |

## Engineering Story 0.1.0 reference checks

Fresh-context baseline: given completed controller/battery simulations, a CAD
layout, a catalog and planned Pi work, the agent already preserved hierarchy
versus chronology and kept physical targets unfinished. This was not a demonstrated
behavioral failure and is not claimed as one.

After reading the three new skills and shared contract, the independent agent
produced exact classification fields, pending physical/field gates, stable
Project/Systems/Evidence/History navigation, and synthetic-only epic/story drafts
matching the templates. It identified readiness and evidence-tier ambiguities;
the contract now states that references/breadcrumbs do not independently advance
readiness and that higher evidence tiers still require criterion-specific review.
No real backlog or external tickets were created. Runtime tests separately cover
coverage, evidence scope, child rollup, blocked gates and output ownership.
