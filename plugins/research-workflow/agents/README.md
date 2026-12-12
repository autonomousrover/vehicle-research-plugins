# Custom Codex agents

These are standalone Codex TOML definitions, not Claude agent Markdown files.
Plugin installation exposes the skills. To register these roles in a project:

```sh
python3 /path/to/plugins/research-workflow/scripts/research.py --root /path/to/project install-agents
```

This copies eight files into that project's `.codex/agents/`. Existing filenames
cause a refusal before any copies. Inspect and merge upgrades manually. Restart
or open a new Codex session as required by the client. Agents inherit the parent
model, tools and permissions; their instructions are not separate sandboxes.

| Role | Owns |
| --- | --- |
| `research_coordinator` | Stage plan, task boundaries, integration and handoffs |
| `job_dispatcher` | Host resource admission, worker check-ins, supervised jobs and portable cloud/recovery handoffs |
| `experiment_recorder` | Notebook, environment, raw evidence and proposed registry patch |
| `experiment_visual_recorder` | Figures, actual screenshots, capture provenance and proposed visual metadata |
| `research_graph_curator` | IDs, edge semantics, DAG/coverage checks and proposed patch |
| `research_pages_curator` | Engineering references, interactive views, software table, archived showcase/site navigation and link review |
| `research_mcp_maintainer` | Committed catalog export, installed snapshot promotion and connected-client freshness verification |
| `research_evidence_auditor` | Read-only provenance and scientific-claim review |

Use one writer for the shared registry/event ledger and publication. Independent
read-only evidence audits can run concurrently when delegation is requested.
The main coordinator assumes dispatch ownership; a second continuously running
supervisor is unnecessary. Use [job-dispatch](../skills/job-dispatch/SKILL.md)
before expensive execution. A role definition alone does not enforce OS limits.
These definitions do not run on a schedule. For clients without custom agent
support, the skills remain usable by the main agent; read the matching role file
as task guidance. See [Codex custom agents](https://developers.openai.com/codex/subagents/).

For configured MCP projects, coordinator and Pages publication handoffs include
`research_mcp_maintainer`. It uses the [mcp-catalog skill](../skills/mcp-catalog/SKILL.md)
and reports export, installed file and connected-client activation separately.
To add just this new role to a project with existing agents, inspect its current
`.codex/agents/research_mcp_maintainer.toml`, then copy the new definition only
when absent; preserve existing customized roles. The all-role installer still
refuses conflicting filenames. Agent installation does not schedule execution.

Installed updates include reconnection and digest verification. Follow
[the lifecycle rules](../references/mcp-lifecycle.md). If native reload is
unavailable, verify through a bounded SDK context and close/reap its server.
Return a reproducible command and report native activation as pending. Do not
retain live fallback handles. After upgrades run `research.py --root PROJECT
audit-agents` and merge guidance into changed/customized installed roles.
