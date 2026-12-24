# CodeCraft

[![English (current)](https://img.shields.io/badge/English-current-8C2F39?style=flat-square)](README.md)

CodeCraft is the Aegyce software engineering domain agent. It traces source structure and callers, makes focused edits and runs project tests in its assigned workspace.

## Skills

- [Repository analysis](package/skills/repo-analysis/SKILL.md) — Identify project boundaries, build manifests, source files and callers.
- [Feature implementation](package/skills/feature-implementation/SKILL.md) — Implement a requested behavior and verify its callers.
- [Test and debug](package/skills/test-and-debug/SKILL.md) — Use project tests to reproduce ordinary failures and check fixes.
- [Code review and refactoring](package/skills/code-review-refactor/SKILL.md) — Review changed behavior and refactor while preserving caller contracts.

## Tools

Packaged tools accept CLI flags or a JSON object on standard input and return up to 48 KiB of JSON. Paths resolve inside `/workspace`. Test commands run in the execution service sandbox.

- [repo-map](package/tools/repo-map/tool.toml) — Map project directories, manifests, file counts and declaration locations.
- [code-search](package/tools/code-search/tool.toml) — Search UTF-8 source lines by literal text or regular expression.
- [code-edit](package/tools/code-edit/tool.toml) — Preview or apply an atomic UTF-8 file creation or a unique replacement.
- [test-runner](package/tools/test-runner/tool.toml) — Run the selected local project test suite and report its exit status.

For example, send `{"path":"project","pattern":"load_config","glob":"*.py","context":2}` to code_search to locate references with two adjacent lines on either side.

## MCP integrations

CodeCraft ships without MCP integrations.

## License

Original materials are licensed under [CC BY-NC 4.0](LICENSE). Commercial use requires [separate written permission](COMMERCIAL-LICENSE.md).
