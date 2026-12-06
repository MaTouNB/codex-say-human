# codex-say-human

**整治 Codex：治好它的不干活、不说人话、前端“墓碑文案”和愚蠢防御性编程。**

一套轻量、省额度、可直接落地的开源工具包与提示词规范，专治 Codex 新模型及云端 Work 模式的各种血压现场，把 Codex 重新驯化成**听话、直接干活、说人话的本地工兵**。

---

## 你是不是也快被新版 Codex 气吐血了？

最近用 Codex 新模型，最让人抓狂的 5 个名场面：

1. **半路摆烂，满嘴太极**：活干到一半自己停了，甩你一句*「没有把任务算了，我把它保留为未完成、权限阻塞」「我停在这儿」*。
2. **光说不干，反手派活给人类**：明明本机有工具能直接执行，非要先写一篇几千字方案，或者把命令扔回来让你*「自行在终端运行」*。
3. **满屏法务免责腔（不说人话）**：改完两行代码，回复末尾要写八行表忠心——*「本次未执行 X、未修改 Y、尚未验证 Z、不需要把私钥发给我」*。
4. **前端“墓碑文案”泛滥**：让它删掉一个按钮，它偏要在原位塞一行灰字*「该功能已移除，如需请……」*，恨不得把整个页面写成产品说明书。
5. **愚蠢的防御性编程 + 烧额度**：没让你加的 checksum、假数据探针、不可能触发的判空、静默 `try/catch` 写满屏，动辄烧掉几千万 token 却没解决核心问题。

---

## 为什么会这样？（不只是模型变笨，是 4 层坑叠出来的）

我们拆了 Codex CLI `0.174` 的本地模型缓存（`models_cache.json`）、桌面端运行日志、特性列表和指令注入链，发现根因非常具体（完整技术拆解见 [docs/WHY_CODEX_SUCKS.md](docs/WHY_CODEX_SUCKS.md)）：

| 根因层级 | 实锤现象 | 导致的后果 |
|---|---|---|
| **1. 官方新模板过度官僚化** | 新一代模型内置 `instructions_template` 体积暴涨，强行塞入大量死板禁令，并**强制在 Final Answer 重复披露一切未验证边界与缺陷** | 中文输出沦为干巴巴的“法务免责公文体”，满屏都是「我没做什么」 |
| **2. 旧调教参数已失效** | `codex features list` 显示 `personality` 特性已被移除（`removed`），而默认推理档位偏向保守 | 网上很多老教程改 `personality` 压根不生效；模型遇阻优先结案而非换工具 |
| **3. 云端 Work / Dot 权限断层** | 桌面端 Dot 派出的云端 Work 线程跑在 `hostId=durable`，前端修改权限的 `thread/settings/update` 会直接返回 `-32601`（Method not found） | 表面看模型一直在原地打转说废话，底层其实是权限改不动、审批弹不出来 |
| **4. 常见 `AGENTS.md` 起了反作用** | 很多人写了「反复推敲、不确定就多问、保持严谨边界」等指令 | 和新模型自身的谨慎倾向叠加，直接放大成**不敢动手 + 光写免责声明** |

---

## 整治前后对比

| 场景 | 整治前 | 整治后（`codex-say-human`） |
|---|---|---|
| 删除前端按钮 | 删掉按钮后在旁边加一行「该入口已移除，暂不支持…」 | 彻底删干净，顺手清掉关联死代码，不留任何废话 |
| 本地任务遇阻 | 读不到文件就摊手结案，或反复说「保留为未完成」 | 优先换本机可用工具完成；真被硬阻塞则一句话报死因 + 替代命令 |
| 半路摸鱼停工 | 输出「接下来我会修这个报错」然后直接结束回合 | 0 Token `Stop` Hook 自动拦截并踹回去继续干（最多 2 次防死循环） |
| 汇报风格 | 八行免责声明 + 宏大架构套话 | 三件事说人话：**结果 / 改了什么 / 实测输出** |
| 额度消耗 | 动不动开最高档推理，单次烧几千万 token | 按任务分 `fast / default / heavy` 三档，Stop Hook **0 Token 消耗** |

更多前后案例见 [docs/BEFORE_AFTER.md](docs/BEFORE_AFTER.md)。

---

## 3 种上手姿势（按懒人程度任选）

### 姿势 1：最省事——直接喂给你的 AI 帮你自动装（推荐小白）

不想敲命令？直接打开 [docs/AGENT_INSTALL_PROMPT.md](docs/AGENT_INSTALL_PROMPT.md)，**全文复制发给你的 Codex / Claude Code / Antigravity / Cursor**，它会自动完成：
1. 备份你原有的 `~/.codex/AGENTS.md` 和 `hooks.json`（保留你自己的私有规则）；
2. 安装新版指令、三档省额度 Profile、0 Token `Stop` Hook、工程纪律 Skill 和 `use-codex` 包装器；
3. 跑完 0 Token 单测与注入校验，并告诉你回滚命令。

### 姿势 2：10 秒抄作业——只要纯提示词版（零安装）

不想装任何脚本，只想立刻让 Codex 闭嘴干活、说人话？
直接复制 [docs/QUICK_PROMPT.md](docs/QUICK_PROMPT.md) 里的极简模板，贴进你的 `~/.codex/AGENTS.md` 或项目根目录 `AGENTS.md`（里面还附带了一条**对话中途叫醒摸鱼 Codex 的急救 Prompt**）。

### 姿势 3：完整工兵 4 件套（推荐开发者 / 多 Agent 总控）

```bash
git clone https://github.com/MaTouNB/codex-say-human.git
cd codex-say-human

# 1. 先跑 0 Token 单测（验证 Stop Hook 13 条用例）
python3 -m unittest -v tests/test_stop_guard.py

# 2. 一键安装到 ~/.codex/（自动首次备份，绝不破坏原有配置）
./scripts/install.sh

# 3. 0 Token 预演检查命令与注入
use-codex --dry-run -t fast --schema "列出当前目录文件"
```

回滚到安装前的原始配置（无损恢复首次备份）：

```bash
./scripts/uninstall.sh
```

---

## 4 件套架构说明

| 组件 | 仓库路径 | 作用 |
|---|---|---|
| **① 全局行为契约** | `config/AGENTS.md` | 干活优先、遇阻换路、禁前端墓碑文案、禁愚蠢防御、禁法务免责腔 |
| **② 三档省额度 Profile + 纪律 Skill** | `config/worker*.config.toml`<br>`skills/worker-discipline/SKILL.md` | 通过高优先级 `developer_instructions` 压制官腔；按任务难度分档控制额度；内置精简版 Stop That Shit + 证据先行纪律 |
| **③ 零 Token 赛博监工 Hook** | `hooks/stop-guard.py`<br>`config/hooks.json` | 挂在 Codex 原生 `Stop` 事件上，纯本地规则拦截半路摸鱼/空口预告/无故甩命令；**不调子模型（0 Token）**，单轮最多拦截 **2 次** 防死循环 |
| **④ 本地工兵包装器 + 输出 Schema** | `bin/use-codex`<br>`schemas/worker-result.schema.json` | 永远走本地 `codex exec`（彻底避开云端 `durable` Work 权限坑），默认 `--ephemeral` 不污染记忆，支持 `--schema` 强制输出干净 JSON |

### 三个省额度档位（按需切换，别无脑开顶配）

| 档位 | Profile | 默认模型 / 推理强度 | 适用场景 |
|---|---|---|---|
| `-t fast` | `worker-fast` | `gpt-6-luna` / `low` | 小修改、查日志、跑简单脚本（最省额度） |
| `-t default` | `worker` | `gpt-6.1-sol` / `medium` | 日常主力开发与排查（听话、稳定、性价比高） |
| `-t heavy` | `worker-heavy` | `gpt-6.2-sol` / `high` | 复杂编码任务（已在 developer 层强压免责腔和假探针） |

> 如果你的账号模型列表名称不同（例如还在使用 `gpt-5.x` 或自定义 Provider），改 `config/worker*.config.toml` 里的 `model` 字段即可，或临时用 `use-codex -m <模型名>` 覆盖。

### 保留个人私有规则（不混入开源模板）

如果你在 `~/.codex/AGENTS.md` 里有只属于自己的私人规则（例如特定浏览器、内网约定、个人路径），把它写进 `~/.codex/AGENTS.local.md`。运行 `./scripts/install.sh` 时会自动把 `AGENTS.local.md` 追加到通用模板末尾。

---

## 常用命令示例

```bash
# 派一个省额度小工兵，强制输出结构化人话 JSON
use-codex -t fast --schema -C /path/to/project "找出未使用的导包并删掉，跑单测验证"

# 派主力工兵修 Bug（默认 workspace-write + ephemeral 不污染记忆）
use-codex -t default -C /path/to/project "修复登录表单重复提交问题，不要给界面加任何额外提示文案"

# 复杂重构任务
use-codex -t heavy -C /path/to/project "重构支付回调处理模块并补齐关键失败路径测试"

# 临时关闭 Stop Hook（仅当前命令生效）
use-codex --no-hooks -t fast "..."
# 或
CODEX_STOP_GUARD_DISABLED=1 codex
```

Stop Hook 的每次放行/拦截审计日志默认记录在 `~/.codex/hooks/stop-guard.audit.log`。

---

## 致谢与灵感参考

本项目在设计过程中吸收并改造了社区的优秀实践：
- [kur114/codex-auto-continue-hook](https://github.com/kur114/codex-auto-continue-hook)（Codex Stop Hook 监工思路；本项目改写为零 Token 本地规则版并加入 2 次硬上限防死循环）
- [lennney/stop-that-shit](https://github.com/lennney/stop-that-shit)（Stop That Shit 反对过度防御与范围膨胀的工程哲学）
- [chipfighter/coding-discipline](https://github.com/chipfighter/coding-discipline)（证据先行与先查根因的编码纪律）

## License

MIT
