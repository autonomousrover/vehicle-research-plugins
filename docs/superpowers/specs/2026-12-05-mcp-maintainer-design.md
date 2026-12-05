# Research MCP maintainer

The user requested a marketplace owner for keeping the installed research MCP current, then an immediate refresh. Existing mcp-catalog mechanics remain authoritative. Add research_mcp_maintainer as a seventh Research Workflow role, route configured publication and coordinator handoffs to it, and release Research Workflow 0.7.1 while retaining Engineering Story 0.3.2.

The role owns source freshness, deterministic export, retrieval checks, atomic promotion with rollback backup, and activation verification for the authorized installed target. It preserves the docs-selected lab import and never upgrades it to newer lab HEAD implicitly. Report exported, installed-on-disk and active-in-client states separately; tool-returned source commits and digest prove activation. Catalog-only work does not rerun experiments or publish Pages. A role is invoked by workflows, not an unattended scheduler.

For this request, use the committed current publication and research-mcp 0.1.1, validate the new interconnect records, preserve the existing installed snapshot, then promote the validated catalog. Restart only the configured research MCP when supported. If the active client cannot reconnect in this session, report activation pending explicitly.

Validation: exercise the actual project agent installer and release ZIP, run all marketplace checks, independently review the role, then run the maintainer against the real installed target. Keep source registry and original evidence unchanged.
