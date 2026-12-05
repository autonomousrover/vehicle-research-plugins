# Research MCP maintainer implementation plan

Goal: add a publication owner and refresh the installed research.json.

- [ ] Require the seventh role in real installer and packaged-release tests; observe failure before adding it.
- [ ] Add the role and coordinator/Pages handoffs, extend mcp-catalog activation instructions, document installer and version 0.7.1.
- [ ] Run python3 -m unittest discover -s tests -v and python3 scripts/check_marketplace.py. Independently exercise role guidance.
- [ ] Commit reviewed marketplace changes and prepare a PR; use the committed workflow source for the refresh.
- [ ] Fetch published docs and server revisions; preserve the docs lab import pin. Run source validators and deterministic candidate exports using the committed project configuration.
- [ ] Validate freshness and expected new/negative/superseded retrieval, back up installed research.json, atomically promote the candidate and verify a real SDK client.
- [ ] Check connected tools for the new digest; report activation pending if client reconnect is unavailable.
