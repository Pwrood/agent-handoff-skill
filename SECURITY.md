# 资料与权限 · Security

**只把完成当前任务所需的内容交给获准的接收者。** 转交前请检查选中版本里是否还嵌着旧引文、客户资料或凭据。跨工具可能产生额外配额消耗。让目标工具沿用自己的登录和审批。

- 使用接力脚本时，项目下的 `.handoff/` 保存角色、路径、会话号、提示和回复原文。记录未加密。请使用非共享目录，排除云同步、提交和打包。忽略规则只影响 Git。
- 在陌生项目运行前，核对客户端与适配文件来源。Python 适配文件会以当前用户权限执行。先读代码，确认路径与内容指纹，保留原生权限检查。
- 调用中断时，先到原端核实，按[恢复说明](skills/project-agent-handoff/references/bridge.md)处理。不要删除标记后盲目重发。
- 公开反馈只放虚构样例和必要的版本信息。不要上传原始日志、个人目录、密钥、会话号、`.handoff/` 或聊天截图。

## 报告安全问题

如果仓库的 Security 页面有 **Report a vulnerability** 入口，请私下报告。若不可用，可在 Issues 只请求私下沟通渠道，不贴敏感细节。如已泄露凭据，先到原服务撤销或轮换。

Keep credentials, full transcripts and local state private. Use the repository's private vulnerability reporting option if available. Otherwise request a private channel without posting sensitive details.
