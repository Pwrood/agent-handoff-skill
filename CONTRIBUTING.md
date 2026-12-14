# 参与改进 · Contributing

欢迎用虚构任务复现问题。请说清使用环境、想达到的结果、实际发生的事，以及能否复现。不要带上私人聊天、凭据或本机路径。安全问题请看 [SECURITY.md](SECURITY.md)。

## 改动与验收

- 主入口保持简短。新平台的差异写入 [references](skills/project-agent-handoff/references/platforms.md)，先找本端已提供的能力。
- 保留用户指定的成员、模型和权限。测试只用本地样本，分清模拟回复、真实调用和成品验收。
- 在仓库根目录使用 Python 3.11+。运行时只使用标准库。有 PyYAML 时会额外独立检查角色文件，缺少它不影响标准库字段检查。

```sh
python -B -m unittest discover -s tests -v
python -B tools/pack.py
python -B tools/pack.py --check
git diff --check
```

打包器只收录上手卡、许可和明确列出的 Skill 文件。修改这些文件后同步更新 ZIP 和 SHA-256。保留目录结构，并在解压副本中试用。

## 提交前

仅提交与本次改动相关的文件。检查变更、提交署名和邮箱。新增图片先核对画面与元数据。不要提交项目运行状态、客户样例或个人环境设置。

Use synthetic examples and offline tests. Run the checks above and inspect your diff, commit identity and any attachments before submitting.
