<h1 align="center"><img src="docs/assets/cover-en.jpg" width="100%" alt="Project Agent Handoff · One chat. @ any role."></h1>

<p align="center">
  <a href="downloads/project-agent-handoff.zip?raw=true"><strong>Download Skill ↓</strong></a>　 ·　 <a href="README.md">简体中文</a>　 ·　 <a href="CHANGELOG.md">Changelog</a>
</p>

Building a page in Codex and want Gemini's opinion? Once connected, ask **`@Design what would you change?`** Follow up in the same thread when supported. When you choose a draft, send only that version to the next person or agent.

**Project Agent Handoff** is a lightweight skill for your existing assistant. You choose the names, tools, models and responsibilities. No extra server is required.

### Send this to an assistant with network and project access

```text
Install project-agent-handoff from https://github.com/Pwrood/agent-handoff-skill in this project, verify that it loads, then ask about my task and help me choose roles.
```

Copy only `skills/project-agent-handoff/` into the active agent's project skill directory. Keep the subfolders intact. Preserve any customized copy. Verify discovery in the client before reporting success. Installing the skill and running a real handoff are separate checks.

<img src="docs/assets/demo-en.gif" width="100%" alt="An editor suggests a headline, shortens it in the same session, then hands only the shorter version to the frontend role.">

<sub>Offline walkthrough using preset replies and a page mockup. The second headline is the only draft handed off.</sub>

## Try it on your own work

With the [Skills CLI](https://github.com/vercel-labs/skills), run this from your project and choose your agent.

```sh
npx skills add Pwrood/agent-handoff-skill --skill project-agent-handoff
```

[Download and unzip](downloads/project-agent-handoff.zip?raw=true). Keep the `project-agent-handoff` folder intact. Drag it into your project chat or give your assistant its path, then send this message.

```text
Read project-agent-handoff/SKILL.md.
Set this up for my tools and task.
Show me one real run.
```

| Where you work | First step |
| --- | --- |
| Local project assistant | Use the prompt above. Your agent checks existing roles, models and permissions before connecting anything new. |
| Browser or desktop chat | Paste [SKILL.md](skills/project-agent-handoff/SKILL.md) with your task and preferred roles. If direct routing is unavailable, relay the prepared message and bring back the original reply. |
| Custom workbench or gateway | Ask your agent to read the [skill](skills/project-agent-handoff/SKILL.md), [environment guide](skills/project-agent-handoff/references/environment.md) and [setup guide](skills/project-agent-handoff/references/setup.md). |

## One conversation, two drafts

| You type | What happens |
| --- | --- |
| `@Design review the headline in draft B.` | The selected assistant's full reply comes back with attribution. |
| `@Design make it shorter.` | The agent checks the project, topic and session before continuing. It tells you if the original session is unavailable. |
| `@Frontend use Design’s second version. Only change the headline.` | The next agent gets that specific reply and the relevant constraints, then checks the result. |

If `@` opens a file picker, say “Please send this to Design.” Available tools and session support vary by client. With only one model, you choose between separate sessions, working here, connecting another model or stopping.

## Privacy and setup

Use your own accounts and check what may be sent to each destination. The optional Python 3.11+ scripts use only the standard library. If Python is unavailable, use native tools or a manual handoff. The local `.handoff/` directory stores unencrypted messages, session IDs and bindings. Keep it out of version control and shared folders.

The core instructions and detailed guides are in Chinese. You can ask your assistant to work in English.

[Integration guide](skills/project-agent-handoff/references/adapter.md) · [Recover a pending call](skills/project-agent-handoff/references/bridge.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE) · [SHA-256](downloads/project-agent-handoff.zip.sha256)

If this saved you a round of copying between chats, a **Star** helps others find the project.
