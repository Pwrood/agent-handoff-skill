<h1 align="center"><img src="docs/assets/cover.jpg" width="100%" alt="Project Agent Handoff · 在原对话里 @ 另一位 AI"></h1>

<p align="center">
  <a href="downloads/project-agent-handoff.zip?raw=true"><strong>下载 Skill ↓</strong></a>　 ·　 <a href="START_先看这里.txt">第一次使用</a>　 ·　 <a href="README.en.md">English</a>　 ·　 <a href="CHANGELOG.md">更新记录</a>
</p>

在 Codex 里写网页，想听 Gemini 的意见？把它接成“审美”，直接发 **`@审美 来看看首页`**。还想改？接着问同一位助手，定稿后只把你选中的那版交给前端。

**Project Agent Handoff** 是一个轻量 Skill。你定称呼、模型和分工，助手复用现有工具，无需另装服务。

### 复制这一句，发给能联网、能读写项目的助手

```text
请从 https://github.com/Pwrood/agent-handoff-skill 把 project-agent-handoff 安装到当前项目，验证加载后，先问我想做什么，再和我一起定分工。
```

还没想好怎么分工也没关系。先说说平时做什么、哪一步最麻烦，让助手给出建议。你确认后，再拿一件小任务跑通。

<img src="docs/assets/demo.gif" width="100%" alt="示例：审美先给出「木纹里的安静秩序」，续问改成「木纹有序」，前端只收到第二版。">

<sub>离线演示 · 用预设回复验证续问与选稿，末帧是页面效果示意。<a href="skills/project-agent-handoff/references/examples.md">看一轮完整对话 →</a></sub>

## 按你的环境安装

<details>
<summary><strong>给负责安装的 Agent · 路径与验证</strong></summary>

1. 先确认当前项目和实际执行任务的客户端。检查本仓库的 [Skill 文件夹](skills/project-agent-handoff/SKILL.md)，只复制完整的 `skills/project-agent-handoff/`，保留子目录。先查重，遇到定制版先停下，不覆盖。无需运行仓库脚本或安装依赖。
2. 使用当前客户端实际支持的项目技能目录。常见位置为 Codex 的 `.agents/skills/`、Claude Code 的 `.claude/skills/`、DSH 的 `.dsh/skills/`。Hermes 需要项目技能已启用并信任该项目。使用工作台时先确认当前会话由哪个 Agent 执行。
3. 核对最终路径为 `<项目技能目录>/project-agent-handoff/SKILL.md`。用客户端的技能列表或新会话确认加载。只能确认文件已复制时就说明还需怎样刷新。不要擅自全局安装或改动信任设置。
4. 读主文件，先和用户聊实际任务，再按本机能力提议分工。加载成功和跨端协作试跑成功分开汇报。

</details>

也可用 [Skills CLI](https://github.com/vercel-labs/skills) 在项目目录中安装，按提示选择客户端。

```sh
npx skills add Pwrood/agent-handoff-skill --skill project-agent-handoff
```

无法直接联网时，[下载并解压](downloads/project-agent-handoff.zip?raw=true)，将完整的 `project-agent-handoff` 文件夹交给助手，说“先读这个文件夹里的 SKILL.md，按我的工具和任务配好，跑一单给我看。”

| 使用环境 | 怎样开始 |
| --- | --- |
| 本地项目助手 · Codex、Claude Code、Cursor 等 | 发上面的安装句。助手先查已有模型、成员和权限，优先用现成入口。 |
| 网页或桌面聊天 · ChatGPT、Claude、Kimi 等 | 拖不进文件夹就复制 [SKILL.md](skills/project-agent-handoff/SKILL.md) 全文，加上任务和分工。不能自动转交时，按提示[手动接力](skills/project-agent-handoff/references/manual.md)。 |
| 自建工作台、网关或其他 Agent | 让主助手读 [SKILL.md](skills/project-agent-handoff/SKILL.md)、[环境识别](skills/project-agent-handoff/references/environment.md)和[项目配置](skills/project-agent-handoff/references/setup.md)，对接现有接口。 |

## 选定哪一版，就交哪一版

| 你说 | 助手做什么 |
| --- | --- |
| **`@审美来看看第二版`** | 找到你指定的助手，带回署名的完整原话。 |
| **`@审美 标题再短一点`** | 核对项目、话题和会话号，接回同一位助手。接不回时先说明。 |
| **`@前端 用审美第二版，只改标题`** | 交出选中回复的原文和必要限制。改完再核对页面。 |

<details>
<summary><strong>只有一个模型，能试吗？</strong></summary>

可以。助手会先停下来让你选，用同一个模型分会话试、只在当前对话做、再接一个模型，或暂时不继续。只有实际跑通任务、核对回执或成品以后，才算配好。

</details>

<details>
<summary><strong>输入 @ 弹出文件列表，或工具不在支持名单里怎么办？</strong></summary>

直接说“请转给审美，看看第二版”。点名入口由客户端决定。[平台示例](skills/project-agent-handoff/references/platforms.md)只供查找线索。能不能发消息、取回原文、恢复会话或改文件，要在你当前的环境里分别确认。

</details>

<details>
<summary><strong>需要安装 Python 或交出账号吗？</strong></summary>

不用提供密码或密钥。每位用户沿用自己的登录、权限和额度。随包脚本可选，只用 Python 3.11+ 标准库。没有合适版本时直接走原生入口或手动转贴。

跨工具前先确认材料能发给谁。接力脚本会在项目的 `.handoff/` 里保存未加密的消息原文、会话号和绑定。不要提交、同步或共享这个目录。[隐私与安全](SECURITY.md)

</details>

## 自己接入和维护

[接力脚本与中断恢复](skills/project-agent-handoff/references/bridge.md) · [接入自己的工具](skills/project-agent-handoff/references/adapter.md) · [试跑遇到问题](skills/project-agent-handoff/references/gaps.md) · [测试与打包](CONTRIBUTING.md)

如果它帮你省下了在几个窗口之间来回复制的工夫，欢迎点个 **Star**。也欢迎在 Issues 里分享你用什么工具、哪一步最想改进。

[MIT License](LICENSE) · [下载包 SHA-256](downloads/project-agent-handoff.zip.sha256)
