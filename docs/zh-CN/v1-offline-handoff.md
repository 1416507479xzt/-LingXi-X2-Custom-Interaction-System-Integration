# X2离线包交付：以比赛现场部署为主

当前完整步骤以[仓库README](../../README.md)为准，生成交付目录中的START-HERE.md直接复制当前README，避免两套步骤不一致。

2026-12-05比赛现场X2 Ultra已实测接入。Agi横幅v1.1.5不等于SDK版本；现场SDK标记0.0.0，环境没有旧install/local_setup.bash，ROS和消息包已预加载。使用显式音频配置1.0.0对应实测麦流1，保留消息接口检查。

开发电脑更新源码后执行 `python scripts/build_v1_handoff.py`。首次构建缺依赖时加 `--download-wheels`，只在电脑下载。整个dist/x2_v1_handoff交给新电脑，Key单独准备。机器人不需要pip下载Python依赖，云端语音和模型仍须联网。

交付目录包含ZIP、网页工具、scripts、.env.example、START-HERE.md、source-commit.txt及SHA256SUMS。源码指纹必须对应本次构建；旧包不因git pull而自动更新。重建后重新上传解压，私有.env、日志和反馈不打包。

原生Agent运行于PC3，切换only_voice并重启后必须核对真实Agent进程，再返回PC2确认音频话题和麦流。只查get-app配置不能证明进程运行。完整启动必须同时启用表情和动作开关。

现场验收与限制见[赛场接入记录](2026-12-05-onsite-integration.md)。未知机器人仍需按实际接口处理；不修改原生系统、SDK或运控。
