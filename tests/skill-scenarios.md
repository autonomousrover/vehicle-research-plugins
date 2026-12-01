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
