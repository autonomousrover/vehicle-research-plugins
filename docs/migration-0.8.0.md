# AutonomousRover marketplace succession

The active successor is `autonomousrover/vehicle-research-plugins`. The personal
`pwdel/vehicle-research-plugins` repository retains historical GitHub records and
receives a deprecation notice before archival. This is an independent repository
copy, not a transfer or continuing bidirectional mirror.

## Preserved history

[The source snapshot](source-copy-0.8.0.json) records all five original branches,
nine tags and original release assets. Both repositories' heads/tags were compared
through the GitHub API immediately after copying: all object IDs matched. Equal
Git object IDs preserve the reachable commit trees/history without rewriting.
Subsequent successor work adds new commits. The source's final deprecation commit
is intentionally separate. Original issues, PR discussions, Actions history and
release asset metadata stay in the personal archive; they were not recreated as
new GitHub objects.

## Release and cutover

Marketplace/research-workflow 0.8.0 adds resource-aware dispatch. Engineering Story
remains 0.3.2. Plugin selectors remain `research-workflow@vehicle-research-plugins`
and `engineering-story@vehicle-research-plugins`. Repository ownership changes;
identifiers remain stable. No consuming research schema/evidence was migrated.

The prior local registration used a vehicle marketplace checkout under
SocialPredict. That project is unrelated. The replacement is the tagged
organization Git source, outside either project tree:

```sh
codex plugin marketplace add autonomousrover/vehicle-research-plugins --ref v0.8.0
codex plugin add research-workflow@vehicle-research-plugins
codex plugin add engineering-story@vehicle-research-plugins
codex plugin list --marketplace vehicle-research-plugins --json
codex plugin marketplace list --json
```

When the existing marketplace name conflicts, preserve its old registration and
cache hashes, remove only that marketplace registration using the supported CLI,
then add the new Git source. Reinstall affected plugins if the resolver still
reports old versions. Do not remove unrelated marketplaces or edit cached files
as if they were authoritative source. Verify resolved source/ref, plugin versions,
enabled state and hashes against the release. Do not infer hot activation in a
running chat: use a fresh session for discovery/behavior verification and report
those states separately. The original working checkout remains rollback material
until the tagged installation is verified.

Custom `.codex/agents/*.toml` files are separate from plugin caches. Existing
installers refuse conflicts. Preserve customized roles, install the new
dispatcher only where requested, and merge the coordinator's dispatch addition
without erasing unrelated guidance. A plugin install does not schedule jobs,
create a cloud environment or configure the research MCP runtime/catalog.

After verified cutover, remove the clean obsolete vehicle checkout from
SocialPredict. Keep any rollback checkout elsewhere until recovery is no longer
needed; do not discard unknown/uncommitted work. Uninstalling plugins and moving
their source registration are different operations.

## Rollback

Re-register the preserved prior source or the original `v0.7.2` snapshot, reinstall
research-workflow 0.7.2 and engineering-story 0.3.2, and restore only the project
roles changed during this cutover from their private backups. Compare hashes and
resolver state. Keep unrelated settings intact. The prior release is also
reachable through the preserved tag in the successor.

## Retirement gate

Before archiving the personal source, verify the successor release/packages,
hosted validation and guarded smoke artifact, local source/version/hash cutover,
new skill behavior and recovery documentation. Update the old README and
description with an explicit deprecation link first. Archive only that personal
marketplace, after checking its default branch has no unexpected new changes.
Do not archive the successor or any lab/docs repository.
