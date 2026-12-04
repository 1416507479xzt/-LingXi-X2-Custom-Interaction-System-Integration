# 赛方X2现场部署

2026-12-05已在比赛现场X2 Ultra完成接入，用户确认功能全部正常。当前以[README完整部署步骤](../../README.md#现场部署)及[本轮接入记录](2026-12-05-onsite-integration.md)为准，不再使用到场前的未确认状态作为当前结论。

现场Agi v1.1.5与SDK标记0.0.0是不同版本；旧install环境脚本不存在，但ROS与消息包已预加载。显式选择1.0.0音频配置对应实际stream_id=1，不改SDK版本文件。默认未知版本检查保留，手动覆盖不证明其他机器人兼容。

only_voice模式下仍须在PC3运行原生Agent提供音频。停止后先查进程，自动恢复时不重复启动，未恢复时执行一次start并再次确认进程。get-app仅显示配置不能证明Agent运行。回到PC2确认/agent/process_audio_output及实际stream_id后再启动。

完整演示命令必须同时开启机器人音频、表情和动作，保留稳定站立检查。食堂网页在电脑运行交付目录open_dining_dashboard.cmd；网页是查看入口，记录由Agent确认后保存。

项目文件仅放在/home/agi/eldercare-x2，不修改原生SDK、系统文件、PC1运控或系统服务。使用ZIP及锁定依赖，不要求安装Docker/Podman。未知接口字段仍会被程序拒绝，无法靠覆盖版本解决。
