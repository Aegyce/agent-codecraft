# CodeCraft

[![简体中文（当前）](https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-8C2F39?style=flat-square)](README.zh-CN.md) [![English (available)](https://img.shields.io/badge/English-555555?style=flat-square)](README.md)

本仓库维护 [Aegyce OS](https://github.com/Aegyce/Aegyce)（[aegyce.com](https://aegyce.com)）的软件工程领域 Agent **CodeCraft**（`kind = "domain"`，版本 `1.0`，`agent_id = "codecraft"`）。CodeCraft 在分配的 `/workspace` 工作区内完成仓库测绘、调用关系追踪、差异预览与原子编辑、项目测试运行以及代码审查和重构任务。

CodeCraft 采用 Aegyce 签名 **`.agt`** 能力包格式（`aegyce-agent/1`，版本 `1.0`，发布者命名空间 `aegyce`），通过 [GitHub Releases](https://github.com/Aegyce/agent-codecraft/releases) 分发，并在 [Aegyce Marketplace](https://github.com/Aegyce/aegyce-marketplace) 登记官方目录、公开信任根与跨 AI 工具复用指南。

## .agt 发行包与验证安装

已签名的 `.agt` 交付包发布于 [GitHub Releases](https://github.com/Aegyce/agent-codecraft/releases)，并同步保存于 [`packaging/dist/`](packaging/dist/) 目录：

- **`.agt` 交付包**：[`packaging/dist/codecraft-1.0.agt`](packaging/dist/codecraft-1.0.agt)（确定性 ZIP 格式，清单与 RFC 5652 CMS 签名绑定至 `META-INF/descriptor.pb` 与 `META-INF/manifest.json`）
- **完整性校验文件**：[`packaging/dist/codecraft-1.0.agt.sha256`](packaging/dist/codecraft-1.0.agt.sha256)
- **发布者信任元数据**：[`packaging/dist/official-publisher-ca.pem`](packaging/dist/official-publisher-ca.pem) 与 [`packaging/dist/official-publisher-crl.pem`](packaging/dist/official-publisher-crl.pem)

从 [GitHub Releases](https://github.com/Aegyce/agent-codecraft/releases) 下载 `codecraft-1.0.agt` 与 `codecraft-1.0.agt.sha256` 后，可先核验完整性与签名，再在 Aegyce OS 中通过 `/agents` 或 `agt` 导入安装：

```bash
sha256sum -c codecraft-1.0.agt.sha256
agt inspect codecraft-1.0.agt
agt verify codecraft-1.0.agt
```

如需对照本地发布者信任目录（例如 [Aegyce Marketplace](https://github.com/Aegyce/aegyce-marketplace) 中的 `trust/`）校验证书链与吊销列表，可为 `agt verify` 追加 `--trust-dir <trust-dir>` 参数。若需在 Aegyce OS 之外复用 `.agt` 能力包，请参阅[在其他 AI 工具中使用 `.agt` 能力包](https://github.com/Aegyce/aegyce-marketplace/blob/main/docs/using-agt-with-other-ai-tools.zh-CN.md)。

## .agt 源码目录结构（package/）

`.agt` 能力包的完整源码位于 [`package/`](package/)（另见 [`package/README.md`](package/README.md)），包清单定义于 [`package/agent.toml`](package/agent.toml)：

- **包清单**：`schema_version = "aegyce-agent/1"`，`agent_id = "codecraft"`，`version = "1.0"`，`kind = "domain"`，发布者命名空间 `aegyce`，受控运行时为 **Python `3.12`**
- **知识库**：[`package/knowledge/index.toml`](package/knowledge/index.toml) 索引 [`package/knowledge/engineering-standards.md`](package/knowledge/engineering-standards.md)
- **记忆结构**：[`package/memory/schema.toml`](package/memory/schema.toml) 定义 `aegyce-memory/1` 字段（`task_summary`、`domain`、`constraints_observed`）
- **行为规则**：基础规则见 [`package/rules/AGENT.md`](package/rules/AGENT.md)
- **图标资源**：[`package/assets/icon.svg`](package/assets/icon.svg)

### 内置 Skill

| Skill | 入口 | 职责简介 |
| --- | --- | --- |
| `repo-analysis` | [`SKILL.md`](package/skills/repo-analysis/SKILL.md) | 识别项目边界、构建清单、源码文件与调用位置。 |
| `feature-implementation` | [`SKILL.md`](package/skills/feature-implementation/SKILL.md) | 按需求实现代码变更，先预览差异再应用并验证调用方。 |
| `test-and-debug` | [`SKILL.md`](package/skills/test-and-debug/SKILL.md) | 运行项目测试套件以复现故障并确认修复结果。 |
| `code-review-refactor` | [`SKILL.md`](package/skills/code-review-refactor/SKILL.md) | 审查变更行为并在保持外部调用接口不变的前提下完成重构。 |

### 内置工具

CodeCraft `1.0` 内置 4 项基于隔离模式 Python `3.12` 的工具（支持命令行参数或标准输入 JSON 调用，单次输出限制在 48 KiB 以内，全部路径均约束在 `/workspace` 目录内）：

| 工具目录 | 工具标识 | 入口 | 职责简介 |
| --- | --- | --- | --- |
| `repo-map` | `repo_map` | [`tool.toml`](package/tools/repo-map/tool.toml) | 测绘代码仓库的目录结构、构建清单、文件统计与声明位置。 |
| `code-search` | `code_search` | [`tool.toml`](package/tools/code-search/tool.toml) | 按字面量或正则表达式检索 UTF-8 源码并返回受控上下文行。 |
| `code-edit` | `code_edit` | [`tool.toml`](package/tools/code-edit/tool.toml) | 预览或原子化执行 UTF-8 新建文件及唯一文本替换。 |
| `test-runner` | `test_runner` | [`tool.toml`](package/tools/test-runner/tool.toml) | 在超时限制内运行选定的本地项目测试套件（`auto`、`cargo`、`pytest`、`unittest`、`npm`）。 |

### MCP 集成

当前尚未提供 MCP 集成。

### 运行测试

单元测试依赖 `/workspace` 目录验证工作区边界约束。在存在且可写 `/workspace` 的环境中，使用 Python `3.12` 运行：

```bash
python3.12 -m unittest discover -s tests -v
```

### 组件复用说明

其他 AI 工具可解包已签名的 `.agt` 发行包以复用 CodeCraft 的 Skill、规则、工程实践参考及 Python `3.12` 工具脚本（详见 [Aegyce Marketplace — 在其他 AI 工具中使用 `.agt` 能力包](https://github.com/Aegyce/aegyce-marketplace/blob/main/docs/using-agt-with-other-ai-tools.zh-CN.md)）。具体能否加载及接入方式取决于目标 AI 工具支持的格式与接口规范。

## 许可协议

本仓库原创内容采用 [CC BY-NC 4.0](LICENSE) 许可协议。商业用途须另行取得[书面授权](COMMERCIAL-LICENSE.md)。
