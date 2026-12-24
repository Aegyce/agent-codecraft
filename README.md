# CodeCraft

[![English (current)](https://img.shields.io/badge/English-8C2F39?style=flat-square)](README.md) [![简体中文 (available)](https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-555555?style=flat-square)](README.zh-CN.md)

This repository maintains **CodeCraft**, the software engineering domain agent (`kind = "domain"`, version `1.0`, `agent_id = "codecraft"`) for [Aegyce OS](https://github.com/Aegyce/Aegyce) ([aegyce.com](https://aegyce.com)). Inside the assigned `/workspace`, CodeCraft maps repository structure, traces callers, applies previewed atomic edits, runs project test suites, and performs focused reviews and refactoring.

CodeCraft is distributed in Aegyce's signed **`.agt`** agent package format (`aegyce-agent/1`, version `1.0`, publisher namespace `aegyce`) via [GitHub Releases](https://github.com/Aegyce/agent-codecraft/releases), indexed with official trust roots and cross-AI `.agt` usage documentation in [Aegyce Marketplace](https://github.com/Aegyce/aegyce-marketplace).

## Release Distribution (.agt)

Signed `.agt` release packages are published on [GitHub Releases](https://github.com/Aegyce/agent-codecraft/releases) and tracked under [`packaging/dist/`](packaging/dist/):

- **Package archive**: [`packaging/dist/codecraft-1.0.agt`](packaging/dist/codecraft-1.0.agt) (deterministic ZIP `.agt` bundle with `META-INF/descriptor.pb`, `META-INF/manifest.json`, and RFC 5652 CMS signature)
- **Integrity checksum**: [`packaging/dist/codecraft-1.0.agt.sha256`](packaging/dist/codecraft-1.0.agt.sha256)
- **Publisher trust metadata**: [`packaging/dist/official-publisher-ca.pem`](packaging/dist/official-publisher-ca.pem) and [`packaging/dist/official-publisher-crl.pem`](packaging/dist/official-publisher-crl.pem)

After downloading `codecraft-1.0.agt` and `codecraft-1.0.agt.sha256` from [GitHub Releases](https://github.com/Aegyce/agent-codecraft/releases), verify integrity and inspect or verify the `.agt` bundle before importing it in Aegyce OS via `/agents` or `agt`:

```bash
sha256sum -c codecraft-1.0.agt.sha256
agt inspect codecraft-1.0.agt
agt verify codecraft-1.0.agt
```

To verify against a local publisher trust directory (such as `trust/` from [Aegyce Marketplace](https://github.com/Aegyce/aegyce-marketplace)), pass `--trust-dir <trust-dir>` to `agt verify`. To reuse the `.agt` bundle outside Aegyce OS, see the [Using `.agt` Packages with Other AI Tools](https://github.com/Aegyce/aegyce-marketplace/blob/main/docs/using-agt-with-other-ai-tools.md) guide.

## Source Layout (package/)

The `.agt` package source tree lives under [`package/`](package/) (see also [`package/README.md`](package/README.md)) and is defined by [`package/agent.toml`](package/agent.toml):

- **Manifest**: `schema_version = "aegyce-agent/1"`, `agent_id = "codecraft"`, `version = "1.0"`, `kind = "domain"`, publisher namespace `aegyce`, managed runtime **Python `3.12`**
- **Knowledge**: [`package/knowledge/index.toml`](package/knowledge/index.toml) indexing [`package/knowledge/engineering-standards.md`](package/knowledge/engineering-standards.md)
- **Memory**: [`package/memory/schema.toml`](package/memory/schema.toml) defining `aegyce-memory/1` fields (`task_summary`, `domain`, `constraints_observed`)
- **Rules**: Base rules in [`package/rules/AGENT.md`](package/rules/AGENT.md)
- **Assets**: Agent icon in [`package/assets/icon.svg`](package/assets/icon.svg)

### Built-in Skills

| Skill | Entry | Summary |
| --- | --- | --- |
| `repo-analysis` | [`SKILL.md`](package/skills/repo-analysis/SKILL.md) | Identify project boundaries, build manifests, source files, and callers. |
| `feature-implementation` | [`SKILL.md`](package/skills/feature-implementation/SKILL.md) | Implement a requested behavior, preview diffs, and verify callers. |
| `test-and-debug` | [`SKILL.md`](package/skills/test-and-debug/SKILL.md) | Run project test suites to reproduce failures and verify fixes. |
| `code-review-refactor` | [`SKILL.md`](package/skills/code-review-refactor/SKILL.md) | Review changed behavior and refactor while preserving caller interfaces. |

### Built-in Tools

CodeCraft `1.0` bundles four tools running on isolated Python `3.12` (accepting CLI flags or JSON on standard input and returning up to 48 KiB of structured JSON; all paths resolve inside `/workspace`):

| Tool Directory | Tool Name | Entry | Summary |
| --- | --- | --- | --- |
| `repo-map` | `repo_map` | [`tool.toml`](package/tools/repo-map/tool.toml) | Map project directories, manifests, file counts, and declaration locations. |
| `code-search` | `code_search` | [`tool.toml`](package/tools/code-search/tool.toml) | Search UTF-8 source lines by literal text or regular expression with bounded context. |
| `code-edit` | `code_edit` | [`tool.toml`](package/tools/code-edit/tool.toml) | Preview or apply an atomic UTF-8 file creation or unique text replacement. |
| `test-runner` | `test_runner` | [`tool.toml`](package/tools/test-runner/tool.toml) | Run the selected local project test suite (`auto`, `cargo`, `pytest`, `unittest`, `npm`) with a bounded timeout. |

### MCP Integrations

No MCP integrations are currently provided.

### Running Tests

The unit test suite exercises workspace containment under `/workspace` using isolated Python `3.12`. On a host where `/workspace` is present and writable, run:

```bash
python3.12 -m unittest discover -s tests -v
```

### Component Reuse

Other AI tools can reuse CodeCraft's skills, rules, engineering knowledge, and Python `3.12` tools by unpacking the signed `.agt` release package (see [Aegyce Marketplace — Using `.agt` Packages with Other AI Tools](https://github.com/Aegyce/aegyce-marketplace/blob/main/docs/using-agt-with-other-ai-tools.md)). Whether and how components load depends on the formats and interfaces supported by the host AI tool.

## License

Original materials are licensed under [CC BY-NC 4.0](LICENSE). Commercial use requires [separate written permission](COMMERCIAL-LICENSE.md).
