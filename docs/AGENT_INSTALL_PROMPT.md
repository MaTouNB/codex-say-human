# 喂给 AI 的懒人一键安装提示词（复制即用）

> 不会敲命令行、不想自己折腾配置文件？  
> 直接把下面虚线框里的内容**完整复制**，发给你正在用的任意本地 AI Agent（**Codex / Claude Code / Antigravity / Cursor / OpenCode**），它会自动帮你拉取仓库、备份旧配置、安装 4 件套并跑完 0 Token 验收。

---

```text
请帮我部署开源项目 `codex-say-human`，把本机的 Codex 改造成听话、省额度、说人话的本地工兵。

项目地址（如我本地已有该目录则直接使用，否则先 clone 到合适位置）：
https://github.com/MaTouNB/codex-say-human

请严格按以下步骤直接执行，不要只给计划：
1. 检查本机环境：确认 `python3` 可用，并检查 Codex CLI 是否存在（支持 PATH 中的 `codex`，或 macOS `/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex`）。
2. 保护我原有的私人规则：查看我现有的 `~/.codex/AGENTS.md`。如果里面包含我自定义的专属规则（例如特定浏览器、个人工作流或公司规范），把那部分单独抽出来保存到 `~/.codex/AGENTS.local.md`，避免被通用模板覆盖。
3. 先跑项目里的 0 Token 单元测试：`python3 -m unittest -v tests/test_stop_guard.py`，确保全部通过。
4. 执行 `./scripts/install.sh` 完成安装（脚本会自动把原始配置首次备份到 `~/.codex/backups/use-codex-original`）。
5. 根据我本机 Codex 账号可用的模型（可查看 `~/.codex/models_cache.json` 或 `codex` 配置），确认 `~/.codex/worker-fast.config.toml`、`worker.config.toml`、`worker-heavy.config.toml` 里的 `model` 名称有效；如果我的账号用的是其他模型代号（如 gpt-5.x 系列），顺手帮我调整为对应可用的轻量/主力/重型模型。
6. 做 0 Token 注入校验：运行 `use-codex --dry-run -t fast --schema "列出当前目录文件"`，以及 `codex -p worker debug prompt-input "测试"`（如果当前版本支持），确认新版 `AGENTS.md`、`developer_instructions`、`worker-discipline` Skill 都已生效。**不要额外浪费我的模型额度跑大测试。**
7. 最后用 3 句话说人话告诉我：装好了哪些文件、备份在哪、如果后悔怎么一键回滚。不要写免责声明。
```

---

### 如果你只想让 AI 帮你改 `AGENTS.md`（不装脚本和 Hook）

也可以直接复制这段超短版发给 AI：

```text
帮我重写 ~/.codex/AGENTS.md（先备份原文件到 ~/.codex/AGENTS.md.bak，并保留我原有自定义规则）。
加入四条硬约束：
1. 先查现状再直接动手，遇阻优先换本机可用工具，不把本机可跑的命令甩回给我，不半途而废。
2. 禁止愚蠢的防御性编程（不写不可能触发的判空、静默 try/catch 吞错、假数据兜底、无用 checksum、虚构探针）。
3. 改前端删按钮/删功能就彻底删干净，严禁在原位留「已移除/暂不支持」等墓碑说明文案，不擅自加解释段落和免责横幅。
4. 说人话：按「结果 / 改了什么 / 实测输出」简短汇报，严禁法务免责声明、AI 黑话和反复道歉。
改完直接告诉我结果，别废话。
```
