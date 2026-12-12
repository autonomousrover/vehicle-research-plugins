# Research MCP client lifecycle

Register research-mcp in the consuming trusted project's `.codex/config.toml`,
not globally in `~/.codex/config.toml`. Repositories with their own Git roots may
need their own project entry; verify effective configuration from each working
directory. Unrelated projects must have no enabled research-mcp registration.
Use the server's reviewed `configure-codex` migration command to preview, back up
and apply scoped entries. Preserve all other settings. For an individual Codex
CLI run, `-c mcp_servers.research-mcp.enabled=false` disables research entirely.
See [Codex MCP configuration](https://developers.openai.com/codex/mcp).

One stdio server belongs to one MCP client connection. Concurrent conversations
and subagents may have independent connections; never multiplex their stdio
pipes through a singleton lock. Codex owns native connections. Age, low CPU, an
unchanged snapshot, a shared parent, or fd 0 pointing at `/dev/null` do not prove
abandonment: the SDK duplicates the wire into a private descriptor.

Use native tools when available. Do not start a server just to inspect metadata,
check freshness, validate, export, or rebuild. These operations use finite CLI
commands. Rebuild into a sibling candidate and atomically replace the target;
never edit a served inode in place. Old clients retain their pinned snapshot.
Do not kill a native server to force reconnection or claim that a separate
app-server reconnects the current conversation.

When native reload is unavailable, perform a bounded SDK `async with Client(...)`
search/fetch check, close it at the end of the operation and reap its owned child
in `finally`, including timeout, exception and cancellation paths. Return the
verified hash and a reproducible command for later calls. Report native activation
as pending. Do not leave a live fallback handle, polling process, hidden daemon,
or persistent REPL merely to keep research available. A shared HTTP backend is
a separate deliberate deployment, not an automatic response to multiple clients.

Resource-efficient server versions pin a file at startup, load and fully validate
on first research use and keep one validated representation. `--eager` requests
startup validation. Parsed data is released after five idle minutes and reloaded
from the same pinned file on demand. Search/fetch schemas,
citations, evidence kinds and payload hashes remain unchanged. Reading the full
`research://catalog` still transfers the entire snapshot; use bounded tools for
ordinary research. Catalog replacement and runtime upgrades affect new clients;
verify each active client by its returned digest rather than the disk hash.

Use `research-mcp diagnostics --footprint` for process identities, age, parent,
RSS/physical footprint, snapshot path, runtime/hash receipts and pipe-peer evidence.
Unknown status remains unknown. `research-mcp cleanup` only removes receipts for
confirmed dead PIDs. `cleanup --pid PID --expect-start 'START'` refuses a running
instance unless its matching receipt explicitly records a completed disconnect;
it never kills by age/name or escalates to SIGKILL. Legacy processes lack loaded
hash receipts and are preserved unless their own client closes them.

After plugin upgrades run `research.py --root PROJECT audit-agents`; existing
custom agent files are not automatically replaced. Merge lifecycle guidance into
customized roles, preserving project-specific instructions. The packaged skill,
reference and role are the durable upgrade source; do not rely on editing a cache.
