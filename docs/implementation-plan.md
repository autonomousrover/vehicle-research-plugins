# Scaffold implementation plan

1. Add the Codex marketplace and supported native plugin manifest, repository
   guidance and installation instructions. Keep future plugins independently
   versioned.
2. Write CLI integration tests before the implementation. Exercise temporary
   projects through real commands; validate failure conditions using malformed
   research records and links.
3. Implement a dependency-free Python CLI and explicit agent installer. Source
   files live under the plugin, project data stays under the target root, and
   generated files stay under the configured output directory.
4. Add focused skills, five custom agent TOMLs, an evidence contract, notebook
   template, two-repository example configuration and pressure scenarios.
5. Build and validate the example. Add validation CI plus manual Pages deployment
   with least-privilege permissions. Review the scaffold, fix findings, rerun all
   checks and commit only this new repository.
6. Create a private GitHub repository and push if authenticated network access is
   available. Report the actual local/remote state and any remaining access issue.
