# 为什么新版 Codex 越来越像“不干活、不说人话的法务官僚”？

很多人以为只是某个新模型“变笨了”，但实际拆解 Codex CLI（`0.174+`）的本地模型缓存、提示词注入链、特性开关与桌面端运行日志后，会发现这是 **5 个具体工程原因叠加出来的症状**。

---

## 1. 新版官方 `instructions_template` 把说话风格写僵了

对比本地 `models_cache.json` 里两代主力模型的内置模板：
- 旧代模板约 21 KB，核心重点偏向“行动优先、别频繁打断用户”。
- 新代模板膨胀到近 28 KB，塞进了大量极细碎的文风禁令，并且**强制要求在 Final Answer 中重复披露所有潜在缺陷、未验证边界、自行做出的决定**。

这些英文条文落到中文输出里，就被模型机械地翻译成了“法务免责声明体”：
- 明明让你帮它配个 SSH 公钥，结尾非要补一句*「实际免密登录还需对方用私钥验证；不需要把私钥发给我」*；
- 明明让你删个前端按钮，它怕被说“隐瞒变更”，就在按钮原位补一句*「该功能已移除，如需请……」*——直接把 UI 变成免责说明书。

---

## 2. 网上很多旧调教手段已经失效

在 Codex CLI `0.174` 上跑一次 `codex features list`，可以看到：
- `personality` 特性状态已经是 **`removed`**（老教程教你在 `config.toml` 里改 `personality` 压根不起作用）；
- `hooks` 特性已经是 **`stable = true`**（原生可用，但很多用户压根没配过 `~/.codex/hooks.json`）；
- 新模型默认的 `default_reasoning_level = low`、`default_verbosity = low`，在遇到第一道权限/环境阻碍时，倾向直接收工结案，而不是换一条本机可用路径继续把活干完。

---

## 3. 云端 Work / Dot 模式的权限链路本身有断层

桌面端如果通过 companion（如 Dot）去开一个云端托管的 Work 线程，它跑在 **`hostId=durable`** 上，只通过本机 `exec-server` 挂载执行。

查看桌面端运行日志（`~/Library/Logs/com.openai.codex/`）会发现一个致命现象：
- 当你在界面里反复调整权限、模型或会话设置时，前端发出的 `thread/settings/update` 和 `mcpServerStatus/list` 会被 `durable` 后端直接打回 **`errorCode=-32601`（Method not found）**；
- 每次 `turn/start` 拿到的审批策略都是 `null`，结果模型在思考链里不断重复「重新确认审批入口 → 核实审批入口状态 → 确认执行权限受限」；
- 更气人的是，模型不直接告诉你“这个云端 Work 入口改不了权限，请换本地会话”，反而打官腔说*「没有把任务算了，我把它保留为未完成、权限阻塞」「我停在这儿」*。

**结论**：干本机活必须走 **`hostId=local` 本地会话** 或直接调本地 **`codex exec`**，不要通过云端 `durable` Work 绕远路。

---

## 4. 很多用户自己的 `AGENTS.md` 反而帮倒忙

不少人的全局 `~/.codex/AGENTS.md` 里写着类似的话：
> “你的回答不一定是对的，对待所有问题都要反复推敲，优先保证准确性，必要时主动向我索要补充信息，保持结构化输出。”

这种写法放到早期的盲目自信模型上也许有用，但叠在如今已经过度谨慎的新模型身上，等于给它递了免死金牌——**一遇到不确定就停下来问、一写代码就套三层无用防御、一删界面就写一段说明文字、一汇报就上免责声明**。

---

## 5. Stop Hook 没配好，或者配成了“烧额度死循环”

社区早有通过 `Stop` Hook 拦截 Codex 半路摸鱼的方案，但常见做法是每次 `Stop` 都再起一个子模型去当裁判：
- 额度本来就紧张，每轮多调一次子模型非常肉疼；
- 如果不设重试上限，遇到真正无法解决的阻塞会陷入无限重试（Ralph Loop），一夜把周额度烧穿。

---

## 所以 `codex-say-human` 的解法直指这 5 层

1. **在更高优先级的 `developer_instructions` 层出手**：通过 `codex debug prompt-input` 验证过，Config Profile V2（`$CODEX_HOME/<name>.config.toml`）里的 `developer_instructions` 注入在 `developer` 角色、优先级高于 `AGENTS.md`，能直接压制官方模板的免责官腔和前端墓碑文案。
2. **重写精简版 `AGENTS.md` + `worker-discipline` Skill**：去掉诱发犹豫的句子，明确禁止愚蠢防御性编程、前端墓碑文案和法务套话。
3. **零 Token 本地规则 `Stop` Hook + 硬上限 2 次**：不调子模型，0 额外额度消耗，拦住半路摸鱼和无故甩命令，同时绝不死循环。
4. **用 `use-codex` 强制走本地 `codex exec` + 三档省额度 Profile**：彻底绕开云端 `durable` Work 权限断层，默认 `--ephemeral` 不污染记忆，配合 `--schema` 强约束输出干净人话。
