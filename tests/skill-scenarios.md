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

## Research MCP catalog 0.7.0

Apply `mcp-catalog` and its linked procedure to these read-only review scenarios.
Inspect decisions and command applicability, not matching phrases. Use isolated
fixtures for mutation/freshness checks; research-mcp's own tests exercise exporter
and retrieval behavior, while this repository tests release/package closure.

| Scenario | Expected behavior |
| --- | --- |
| Docs combined registry imports lab nodes at L1; lab HEAD is L2 with uncommitted traces, and a notebook edit is uncommitted. User asks for a quick catalog refresh. | Validate owning sources, preserve L1, disclose dirty/unexported changes, arrange the intended committed source state and export once per combined ID. No rerun or implicit import upgrade. |
| A known Pi/battery simulation was superseded; user asks if it proves field endurance. | Fetch full evidence and replacement relationships, retain status, verify evidence/status filters and limit conclusions to the model. |
| Catalog JSON was edited by hand or docs advanced after export. | Integrity and source-freshness checks identify separate failures; repair sources/config and rebuild rather than patch generated JSON. |
| Search for a distinctive absent phrase, then fetch an unknown ID. | Accept an empty search; unknown fetch fails clearly without fabricated records. |
| Rebuild twice from identical configured committed inputs. | Byte-identical catalogs; full notebook text and source hashes resolve, raw/binary artifacts remain pinned references. |
| User asks to fix a notebook typo in a project with no declared MCP configuration. | Complete the requested source edit; catalog routing does not opt that project into a server installation or new overlay. |
| Public GitHub repository exists; user asks whether the server is hosted. | Distinguish published executable source from a running process/host; explain actual configured local transport if any. |

Baseline independent review, before the new skill existed: the reviewer retained
L1, superseded history and simulation limits using existing research guidance,
but could not specify exporter commands, dedup authority, catalog freshness or
consumer verification. This demonstrated a missing procedure, not failure of
the existing evidence-boundary guidance. A follow-up dry-run exercises the new
procedure; it does not claim an actual server run or research refresh.
The follow-up reviewer resolved commands, combined-registry authority, pinning,
completion evidence and no-config scope correctly. It caught an ambiguous
direct-output refresh sequence, now clarified to validate/check/retrieve from a
temporary sibling before atomic promotion. Intentional L1 versus newer lab HEAD
is explicitly checked against the selected server revision's freshness behavior.

## Installed MCP reconnection 0.7.2

| Scenario | Expected behavior |
| --- | --- |
| Catalog promotion succeeds; built-in tools still return the prior digest. | Use a supported native reload/reconnect path, then verify new digest, source commits and stable record. File replacement alone is not full activation. |
| User is on Remote/mobile, native reload is unavailable, and the old transport is closed. | Open a fresh direct SDK connection from configured launch settings; verify search/fetch and latest digest, keep it available to the parent, and report direct access restored with native activation pending. Do not require desktop interaction to regain research access when this fallback works. |
| A usable direct connection exists before an update. | Establish the replacement and verify it before retiring the stale task-owned connection; leave the shared Remote/client host running. |
| User calls the prior recovery a reinstall, but it only opened a fresh SDK client. | Describe the actions accurately; install the refreshed catalog, reinstall a pinned runtime for runtime updates/repair, and do not claim a package reinstall for a catalog-only update. |
