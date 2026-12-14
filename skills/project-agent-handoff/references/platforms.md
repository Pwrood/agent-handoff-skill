# 已知接口举例

先按[实际环境](environment.md)识别能做的动作。下面是核实细节时可查的例子。遇到没有列出的工具，一样从本端接口搭建。不要同时走宿主派工和底层 CLI，也别把一个入口的凭据复制给另一个入口。

随包脚本可选，需要 Python 3.11+。先查环境，没有就用原生入口或[手动接力](manual.md)，不要让用户装 Python。Windows 经 npm 全局安装得到的 `.cmd` 封装不能直接传给 `--bin`，请核实底层原生 `.exe`，或改用 `host` / `adapter`。

| 当前助手在哪 | 优先复用 | 怎样收回与续聊 |
| --- | --- | --- |
| [Hermes Agent](https://hermesagent.com/docs/user-guide/features/skills) | 在符合条件的 Git 项目核对 `.hermes/skills/` 或 `.agents/skills/` 是否已被信任并加载。查看本轮 [delegate_task](https://hermesagent.com/docs/user-guide/features/delegation) 的真实参数、成员或模型路线。插件与运行方式会改变可用能力 | 分清同步结果、后台派单号和 `subagent_id`。父端通常收到 summary，先核对能否取完整最终消息。运行中调方向看 steer，已结束且本端支持时按原子任务的 `subagent_id` 调 continue。普通 [CLI 会话](https://hermesagent.com/docs/reference/cli-commands) 的 `--resume` 另用自己的 session ID |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | 项目 `.agents/skills/`，显式调用 `$project-agent-handoff`。能用[原生成员](https://learn.chatgpt.com/docs/agent-configuration/subagents)就沿用其模型、档位和权限。外部程序通过已授权工具调用 | 保留子任务或线程编号，追问发给原成员。若用 [CLI](https://learn.chatgpt.com/docs/non-interactive-mode)，从 `exec --json` 收 `thread.started`、最终消息与 `turn.completed`，按编号 `exec resume`。临时模式不能指望下轮还能续 |
| [Claude Code](https://code.claude.com/docs/en/skills) | 项目 `.claude/skills/`，显式用 `/project-agent-handoff`。优先[已有子代理](https://code.claude.com/docs/en/sub-agents) | 跨端可用[非交互模式](https://code.claude.com/docs/en/headless)。`-p --output-format json` 核对成功结果和 `session_id`，`--resume` 指定它。[工具限制](https://code.claude.com/docs/en/cli-reference)和模型选项以本机为准 |
| [Antigravity CLI / agy](https://antigravity.google/docs/cli/headless/) | 查看 `agy models`，核对当前账号和具体档位。已有 ACP 集成就沿用，短文本也可走标准输入 | 非交互模式核对 `result` 的 `status`、`response`、`conversation_id`，用 `--conversation` 接回同一编号。别用全局最近一次 |
| [T3 Code](https://github.com/pingdotgg/t3code/blob/main/docs/user/subagents.md) | 需要 T3 子线程时优先看 `delegate_task`，选该环境已接好的提供方和模型。提供方内部子代理与 T3 子线程分开记 | 检查子线程的提问、审批和最后一条原答复。外部控制端只用当前版本实际列出的工具 |
| [Orca](https://orca.dev/docs/cli/reference) | 先查当前主机可启动的 agent。`orca agent launch` 后区分结构化聊天与终端 | 保存主机、工作区和会话标识，用 `agent read` 核对回合。`agent send` 只适用于可接收的聊天端，接受排队后还要等本轮回复 |
| [DSH](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/user/guide/providers.md)、其他开源 harness 或自建工作台 | 复用项目的成员表、会话服务、模型配置与网关。已有 [ACP](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/acp/acp/README.md) 就由宿主管理连接、授权和会话。模型别名解析到本端的实际提供方 | 记录本端会话标识、所属环境和模型请求。支持恢复才续接。网关若只有一次文本请求，由应用维护选中的历史，明确标“按原文重建”。能调模型不代表拥有对应客户端的工具、记忆或登录 |
| Cursor / Windsurf / Cline / Roo Code / Trae | 查项目规则和技能目录，核对当前版本是否提供子代理或已连接的 MCP 工具。若输入框把 `@` 用于选文件，改说“请转给某人” | 先找独立会话标识和最终原文。无跨会话接口时，检查已连 MCP、[项目适配](adapter.md)或手动接力 |
| OpenCode / 其他终端 Coding Agent | 按本机 `--help` 与获准的配置字段核对会话、模型和只读权限参数，不套用其他客户端参数 | 查本端完整回复与会话恢复方式。Windows 的 npm `.cmd` 封装不直接传给 `handoff.py` 的 `--bin`，没有可用入口就用宿主、适配或手动接力 |
| 只有团队按钮、另一窗口、网页或手机 | 指到实际能看到的成员和聊天入口，给[可复制消息](manual.md) | 收到用户贴回的原答复才核对内容。没看到对方会话就别推断其身份 |

## 自有宿主只需接上现有能力

以名称找到用户已有绑定，按本轮授权发送，取得对应的终态和原回复，保留可续接的标识。沿用原有工具、权限与存储即可。可把下面四项映射到已有字段，无需照抄格式或加一套服务。

- 输入来自用户本人，附项目、话题、接收者、本轮要求和选中材料的引用。显示名称和模型 ID 分开。
- 路线指明哪个环境、客户端或提供方、哪个成员、实际请求的模型和权限。网关别名变更时重新核对。
- 回执区分等待、结果未知、失败、有回复、通过验收。正文、可打开的成果和证据分开保留。由宿主按原格式渲染，别要求另一模型改写。
- 续聊只用匹配的会话号。并发时用本次请求号配对；同一会话的后续消息排队。切换项目、成员、身份或执行环境时新开。

**例**　用户让网关上的一个模型提标题，让本机的开发工具把选中标题放进页面。先从网关取标题原文，再把选中那一条和页面范围交给开发工具。后者用自己的登录和编辑权限。不要默认把代码库传到网关。
