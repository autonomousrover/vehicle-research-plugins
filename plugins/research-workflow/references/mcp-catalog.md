# Research MCP catalog procedure

The separate [research-mcp repository](https://github.com/autonomousrover/research-mcp)
owns the exporter, catalog schema and read-only MCP server. This plugin owns the
research workflow guidance. Use an exact server release/full commit, preserve its
lock/version evidence and follow that revision's project-config schema and help.
The Python 3.11+ catalog/export/search core uses the standard library; serving
uses the optional, pinned MCP SDK. Serving an existing JSON snapshot does not
run source validators, experiments or notebook reproduction commands.
The initial implementation is research-mcp 0.1.0 with MCP SDK 2.3.0 for serving;
pin its verified commit until a published release exists. A source revision and
an available hosted endpoint are separate facts.

## Source preflight

Read each configured repository's instructions. For this crawler, first run the
lab's `python3 scripts/check_research.py` and the documentation repository's
research/import checks. Run Research Workflow's `research.py --root ROOT validate`
and `visual-audit`, and Engineering Story's hierarchy validator where applicable.
Use their configured paths/builders; this overlay does not replace them. A
catalog-only refresh does not require rerunning physics or publishing Pages.

Confirm repository identities and exact revisions against the project config.
The crawler config selects `catalog_source: "docs"`; `sources` maps the
`docs`, `lab` and `workflow` aliases to repository identities and refs. Lab
`ref: "published"` resolves through the docs import pin. Use only configured
source text and JSON summaries, keeping the allowlist reviewable.
The docs combined registry is primary; docs `research/lab-import.json` selects
the lab snapshot. Do not append the lab registry again or upgrade that snapshot
to HEAD merely to include newer results. Reconcile the import in source first
if the requested research has changed. Compare the catalog record IDs/count to
the combined registry, retaining stable namespaced IDs and every failed or
superseded branch. Verify new content was committed before exporting.

## Deterministic export and freshness

From the pinned server checkout, substitute actual absolute checkout paths.
Reserve an unused temporary sibling of the final `research.json`; this example
uses `research.candidate.json`. Run all checks on the candidate so a failed
refresh leaves the previous usable catalog in place:

```sh
research-mcp build --project projects/crawler.json --repo docs=/path/docs --repo lab=/path/lab --repo workflow=/path/marketplace --output research.candidate.json
research-mcp validate research.candidate.json
research-mcp check research.candidate.json --repo docs=/path/docs --repo lab=/path/lab --repo workflow=/path/marketplace
```

Export again to a temporary output with the same inputs and compare bytes with
the candidate. A mismatch is a determinism failure to investigate. Check that
each source path/commit/hash resolves to the committed blob and that included
notebooks are complete. Inspect selected summaries and omitted raw/binary
references: large evidence stays external, with an explicit omission reason,
immutable location and expected hash. Check graph and hierarchy references.

`validate` checks structure and payload integrity; `check` compares the source
snapshot/freshness as well. A valid digest alone cannot establish freshness.
For a deliberately imported lab snapshot, compare to the configured published
pin. In 0.1.0, dirty supplied repositories fail freshness; changed selected
docs/workflow commits also fail. A clean lab HEAD ahead of an available published
pin is reported as a note and remains fresh. Confirm that behavior when upgrading
the pinned server rather than assuming HEAD must equal the imported revision.
On stale sources, wrong repository identity, unresolved pins or tampering,
preserve the prior usable catalog, report the error and fix the source/config
before rebuilding. A dirty working file is not committed export input.

## Retrieval regression checks

Use known records from this project's committed evidence, including at least:

| Case | Completion evidence |
| --- | --- |
| Positive: a known Pi/battery simulation | Expected stable ID is returned; fetch has full notebook, source citation, run versions and modeled limits. |
| Negative: a distinctive nonexistent term | No fabricated hit or claim; empty result is accepted. |
| Superseded: a known old result | Status and replacement relationships survive; status-filtered completed search excludes it. |
| Evidence boundary: simulation versus field | Filters retain actual evidence kind; a simulation answer does not become measured endurance or accepted field capability. |

```sh
research-mcp search research.json 'Pi battery' --evidence-kind simulation --status completed --limit 10
research-mcp fetch research.json <id>
```

Record expected IDs and actual results for each case. Use a known superseded
record's ID for fetch and its distinctive text for filtered/unfiltered searches.
If the project lacks that case, report the coverage gap; synthetic fixtures are
test data, not new research. Verify unknown-ID fetch fails clearly. Rank/excerpts
are navigation aids; use full text and pinned evidence to support conclusions.
For the refresh checks above, substitute the candidate path in these search and
fetch commands. After validation, freshness, determinism and retrieval all pass,
atomically replace the owned `research.json` with that sibling candidate (for
example, Python `os.replace`), then discard the second temporary export. Only the
final generated JSON is served; temporary comparison exports are not sources.

## Optional MCP consumer check

When local integration is requested, start the selected transport:

```sh
research-mcp serve research.json --transport stdio
research-mcp serve research.json --transport streamable-http
```

Choose one transport for the intended client. Verify initialize/list/call for
read-only `search_research` and `fetch_research`, then read `research://catalog`
and compare the snapshot/digest. Test the same retrieval cases through the
client. The process loads and validates one snapshot at startup. After promoting
a new catalog, restart/reconnect the MCP process to adopt it; an existing process
continues citing its loaded digest. A repository URL is source code, not a running
server URL. Remote hosting, exposure and publication require their own requested
deployment work.

## Installed activation gate

For an installed-server update, consumer verification is required. Read the MCP
client's configured command/arguments to identify the actual served catalog;
updating a repository copy alone does not update the installation. Preserve a
rollback copy before atomic replacement and update any installation checksum
manifest to match the promoted files. Use the selected pinned exporter/runtime
when the installed version cannot reliably consume or build the new snapshot.
Keep other MCP configuration and SDK pins unchanged.

Compare against current published docs, server and workflow refs. A bundled
catalog is reusable only when its source snapshot and selection still match the
requested publication; otherwise rebuild from the selected committed sources.
A clean lab HEAD ahead of the docs import remains a disclosed historical pin,
not a reason to silently upgrade the import.

After every authorized installed update, complete installation, reconnection and
verification. Reinstall the chosen pinned runtime package when updating or
repairing that runtime, preserving its SDK dependency pins; catalog-only promotion
does not require reinstalling a compatible package. Record the runtime version
actually installed and the catalog digest actually served.

Establish the reconnect path before disconnecting a usable connection. Prefer the
client's supported reload/reconnect control for this MCP. A command that starts a
separate app-server does not reload the existing thread. Discover supported CLI
commands and control endpoints rather than guessing them. Stopping a server
process can leave its existing transport closed; verify client recovery instead
of assuming automatic restart. Leave shared client/Remote hosts running.

If native reload is unavailable, including a Remote/mobile user without desktop
access, open a fresh direct SDK stdio connection with the configured server
command, arguments and required environment. Use the installed SDK's client API
and the configured installed catalog path. Keep this connection available to the
parent via its live session handle or reproducible invocation method so follow-up
research can use it. Test search and fetch through that connection: require the
new payload digest, expected source commits, and a newly published stable ID.
Only after the replacement works, retire stale direct connections owned by this
maintenance task. A closed native transport remains pending native activation.

A verified direct connection restores research access and is distinct from
reconnecting the built-in tool connection. A short-lived test process establishes
only that the installed snapshot can be served. Report native activation and
direct fallback availability separately; for a persistent fallback give the
parent its session handle. If neither route works, preserve the usable installed
snapshot and report the exact failure and remaining client action. Do not claim
a package reinstall, native reconnect or live fallback that was not performed.

Report exported (validated digest/source commits), installed-on-disk (promoted
path and rollback copy), and active-in-client (native tool-returned digest and
new-record fetch, or pending). When used, also report direct SDK connection state,
verified digest and parent access method. The coordinator/Pages owner carries
this handoff after publication. Recurring execution needs a separately configured
trigger; the role itself is not a scheduled service.
