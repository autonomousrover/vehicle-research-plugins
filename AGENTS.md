# Marketplace development

This repository distributes plugins; project research belongs in the consuming
lab/documentation repositories. Keep each plugin independently versioned.

Before changing the research contract, read
`plugins/research-workflow/references/research-contract.md`. Update validation,
templates, example data and tests together. Preserve stable record IDs and
earlier evidence when changing the schema.

Run `python3 -m unittest discover -s tests -v` and
`python3 scripts/check_marketplace.py` before committing. The CLI must remain
Python 3.11+ standard library only. Build output must be deterministic and must
not overwrite research sources or an unrelated existing directory.

Custom agent TOMLs are distribution assets, not automatically installed roles.
Use the explicit installer only against the requested target project. Installing
a plugin does not schedule recurring work or authorize publishing to GitHub.
