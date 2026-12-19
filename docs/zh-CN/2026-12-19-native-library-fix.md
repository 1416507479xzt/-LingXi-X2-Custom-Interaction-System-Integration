# 2026-12-19 实验室 Agi v1.1.5 真机接入记录

实验室机器人升级至比赛现场同代 Agi v1.1.5 后，使用 v0.5.0 进行部署。执行 `bash scripts/robot_interaction_mode.sh only_voice` 时，ROS 服务客户端在导入消息类型支持阶段报错：

```text
ImportError: libaimdk_msgs__rosidl_generator_py.so: cannot open shared object file: No such file or directory
UnsupportedTypeSupport: Could not import 'rosidl_typesupport_c' for package 'aimdk_msgs'
Mode service failed/timed out; no restart should follow.
```

Python 已找到 `/home/agi/aimdk/src/aimdk_msgs/prebuilt_aarch64/local/lib/python3.10/dist-packages/aimdk_msgs/`。原环境检查仅确认 `rclpy`、`aimdk_msgs` 可导入，无法发现原生共享库加载失败。此次错误发生于服务客户端创建阶段，模式请求未能正常提交。

## 修复内容

- `scripts/bootstrap_robot_env.sh` 改为实际导入 AimDK 原生类型支持；若失败，加载现有 ROS/SDK 环境，再尝试同一消息包前缀的 `lib` 及 `local/lib` 中的共享库。必要时补充当前进程的 `LD_LIBRARY_PATH`，再次检查类型支持。
- `scripts/robot_preflight.py` 对收音、播放、音频焦点消息及服务执行真实类型支持检查，提前发现原生库加载错误。
- `tests/test_bootstrap_robot_env.py` 模拟 Python 可导入但共享库未加载的情况，验证正确目录可恢复、共享库缺失时报错停止。相关环境、音频、原生启停及部署可移植性回归共75项通过；README及本记录的Bash和PowerShell命令语法检查通过。

## 已部署旧 v0.5.0 时的更新方法

先停止自研Agent。电脑 PowerShell 进入最新源码目录（当前开发电脑示例）：

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码'
```

输入机器人当前IP：

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
```

上传两个修正脚本：

```powershell
scp -O .\scripts\bootstrap_robot_env.sh .\scripts\robot_preflight.py "agi@$($RobotIp):/home/agi/eldercare-x2/eldercare_x2/scripts/"
```

回到PC2 SSH窗口，逐条执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
```

```bash
source scripts/bootstrap_robot_env.sh
```

```bash
python3 scripts/robot_preflight.py
```

若类型支持仍失败，保留报错，并只读查询现有SDK共享库：

```bash
find /home/agi/aimdk -name libaimdk_msgs__rosidl_generator_py.so -print
```

预检通过后，执行已验证的合并模式切换命令：

```bash
bash scripts/robot_interaction_mode.sh only_voice
```

确认PC3原生Agent已运行、机器人处于稳定站立后启动：

```bash
bash scripts/start_robot_agent.sh --confirm-only-voice
```

## 食堂反馈网页

今天电脑PowerShell位于桌面时执行 `.\open_dining_dashboard.cmd`，PowerShell报命令不存在。该文件在电脑仓库或完整交付目录中。另开PowerShell先进入项目目录：

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码'
```

然后执行：

```powershell
.\open_dining_dashboard.cmd
```

输入机器人当前Wi-Fi IP、SSH密码，保留网页SSH窗口。

## 验收范围

2026-12-19用户反馈“现在所有功能都正常了，食堂反馈表也能正常打开了”。记录为升级后的实验室机器人、局部脚本更新后的整体功能实机确认。此次未提供各动作逐项回执、具体SDK版本文件、完整新ZIP从空目录重部署或退出恢复日志；这些项目继续按实际验证记录。公开仓库保留v0.5.0历史标签，本次修复进入main。
