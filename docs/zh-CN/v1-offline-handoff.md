# 离线包交付

当前步骤以[README](../../README.md)为准，交付目录START-HERE直接复制同一README。新默认入口为bash scripts/start_robot_agent.sh --confirm-only-voice，TLS1.2已正式集成，不再需要临时补丁。

默认包目标Linux aarch64/Python3.10；SDK标记只作记录，实际麦流自动发现。不同Python/CPU须匹配对应ROS和SDK并重建依赖，见[ABI与容器](cross-version-integration.md#依赖与容器)。

构建python scripts/build_v1_handoff.py，首次缺wheel时加--download-wheels。完整目录包含机器人ZIP、start_robot_agent.cmd、open_dining_dashboard.cmd、scripts、.env.example、START-HERE.md、source-commit.txt、SHA256SUMS。Key单独准备，旧ZIP/镜像不自动包含更新。

only_voice模式设置与原生Agent真实运行需要确认；统一入口不会自行修改原生模式。新的脚本和适配须按README逐项真机验收，不能以本地回归代替实际声音、动作、表情和记录。
