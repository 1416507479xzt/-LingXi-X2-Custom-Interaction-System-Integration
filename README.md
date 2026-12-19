# LingXi X2 Custom Interaction System Integration

灵犀X2自研交互系统：语音唤醒、连续对话、屏幕表情、预设动作，以及经用户确认后保存、网页查看的食堂反馈。

**当前主线包含2026-12-19实验室真机修复。** 默认使用TLS 1.2、按实际VAD发现麦流、自动加载可用ROS环境，不再按SDK版本号拒绝启动。未知接口仍须适配，不能据此宣称所有历史及未来SDK均已验证。

## 导航

- [当前使用的模型与语音服务](#当前使用的模型与语音服务)
- [当前验证状态](#当前验证状态)
- [首次部署与更新离线包](#首次部署与更新离线包)（包含日常启动和食堂网页）
- [使用当前电脑部署到另一台X2](#现场部署)
- [恢复原生交互](#恢复原生交互)
- [清理自研项目并重新部署](#清理自研项目并重新部署)
- [常见问题](#常见问题)
- [演示视频](#演示视频)
- [容器镜像交付](#容器镜像交付)

当前主线为 **v0.5.0 后续修复版（2026-12-19）**；比赛前快照保存为 **v0.4.0**。[两个版本对比](https://github.com/1416507479xzt/-LingXi-X2-Custom-Interaction-System-Integration/compare/v0.4.0...v0.5.0)、[版本管理与回退](docs/zh-CN/version-management.md)。源码主线main；版本变更见[CHANGELOG](CHANGELOG.md)。历史v0.3.0标签和旧18f4a23交付包不包含后续表情动作及现场连接适配。Git更新后必须重新构建交付包；现存ZIP和镜像不会自动更新。

## 当前使用的模型与语音服务

按本文完整启动命令及源码默认配置，当前使用以下三项云端服务：

| 环节 | 当前名称 | 完整模型ID / 资源ID | 用途 |
|---|---|---|---|
| 对话与决策（LLM） | Doubao-Seed-2.0-Mini，260428版 | `doubao-seed-2-0-mini-260428` | 生成回答、承接上下文、选择表情与动作 |
| 语音识别（ASR） | 豆包语音识别，按时长资源 | `volc.seedasr.sauc.duration` | 将机器人收到的语音转成文字 |
| 语音合成（TTS） | Seed TTS 2.0，双向流式合成 | `seed-tts-2.0` | 将回答合成为机器人播放的声音 |

TTS默认音色ID为 `zh_female_vv_uranus_bigtts`；它是音色标识，与对话模型ID用途不同。ASR和TTS使用 `DOUBAO_SPEECH_API_KEY`，对话模型通过火山方舟使用 `ARK_API_KEY`。实际配置可覆盖语音资源或音色，本文列的是仓库默认值，不读取或展示私有Key。

机器人屏幕表情及预设动作由AimDK执行，模型负责选择；食堂记录由本项目程序保存。当前完整流程只使用上表的Mini作为对话模型。

此前对比测试过的另外三款对话模型为 `doubao-seed-2-1-lite-260915`、`doubao-seed-evolving`、`doubao-seed-2-1-pro-260628`，不在当前启动命令中启用。历史评分记录中的Pro是 **260628版**，不能与 `doubao-seed-2-1-pro-260915` 混称；详见[四模型测试记录](docs/zh-CN/model-evaluation/2026-11-08/赛事评分对比.md)。

## 当前验证状态

| 范围 | 实际结论 |
|---|---|
| 实验室 | X2 Ultra、AimDK v1.0.0、Python3.10，语音、表情、动作、反馈闭环已确认 |
| 12月5日赛场 | Agi v1.1.5、SDK文件标记v0.0.0-g14fe2e8；原install环境脚本不存在但ROS消息已预加载；用户确认更新包按步骤复现全部功能 |
| 12月6日赛场 | VAD收音正常；ASR握手EOF及BAD_RECORD_MAC；临时固定TLS1.2启动后用户确认成功，证书校验未关闭 |
| 12月19日实验室 | Agi v1.1.5，部署v0.5.0时发生ROS共享库加载异常；修复环境脚本、预检后，用户确认全部功能正常，包括食堂反馈网页 |
| 当前主线 | 含上述修复；本轮现场验证为更新两个脚本后的整体功能确认，新构建的完整ZIP待从空目录复测 |
| 未扩展的结论 | 未逐项验证全部29动作、所有SDK、长期运行或容器真机运行；不承诺固定响应时延 |

[12月19日记录](docs/zh-CN/2026-12-19-native-library-fix.md)、[12月5日记录](docs/zh-CN/2026-12-05-onsite-integration.md)、[本次优化与兼容边界](docs/zh-CN/cross-version-integration.md)。业务对话继续使用Mini和原有完整回答策略，不重新引入已撤回的延迟实验。

## 执行窗口与设备

| 位置 | 识别方式 | 操作 |
|---|---|---|
| 电脑PowerShell | 提示符PS C:\...> | 构建、上传、SSH、打开反馈网页 |
| PC2 | 已测机器登录横幅SoC1 | 运行自研程序，项目目录/home/agi/eldercare-x2/eldercare_x2 |
| PC3 | 从PC2再SSH，已测横幅SoC2 | 管理提供收音的原生Agent |

PC2 Wi-Fi IP每次从机器人信息页查看；PC3固定机内地址10.0.1.42。两者可能同为agi@agi提示符，不能据此区分。退出一层SSH只返回上一层。程序不进入PC1开发、不改原生SDK/系统/运控，不安装或解除禁用的容器服务。

## 首次部署与更新离线包

以下为PC2允许直接运行二开程序时的ZIP流程。官方要求v1.2.0起在PC2使用容器；这类机器使用[容器交付](#容器镜像交付)，不能靠去掉版本检查绕过部署要求。[官方开发模式](https://x2-aimdk.agibot.com/zh-cn/latest/quick_start/prerequisites.html)。

### A. 电脑PowerShell：准备源码与交付包

新电脑需要Git和Python才能构建；只接收现成交付目录时不需要安装这些工具。首次取得源码：

```powershell
git clone --depth 1 --filter=blob:none --sparse https://github.com/1416507479xzt/-LingXi-X2-Custom-Interaction-System-Integration.git
```

再执行：

进入下载的项目目录：

```powershell
Set-Location .\-LingXi-X2-Custom-Interaction-System-Integration
```

获取部署所需目录，减少视频下载：

```powershell
git sparse-checkout set x2_agent scripts data tests docker .github docs/zh-CN docs/en docs/fr
```

在电脑下载锁定依赖并制作离线交付包：

```powershell
python scripts/build_v1_handoff.py --download-wheels
```

现有电脑保留私有配置并确认本地修改已保存，再更新main、重建：

当前开发电脑先进入仓库根目录（其他电脑填写实际路径）：

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码'
```

在main分支更新源码：

```powershell
git pull --ff-only
```

重新构建ZIP：

```powershell
python scripts/build_v1_handoff.py
```

查看交付包对应提交：

```powershell
Get-Content -LiteralPath '.\dist\x2_v1_handoff\source-commit.txt'
```

source_revision为构建提交号，source_dirty=False表示构建时跟踪源码干净。

默认交付目录dist/x2_v1_handoff包含Linux aarch64/Python3.10 ZIP、统一启动工具、反馈网页工具、START-HERE.md、源码提交号及SHA256SUMS；机器人不需要pip下载依赖。START-HERE与本README同步。首次缺wheel时加--download-wheels。其他Python/CPU目标见[依赖构建](docs/zh-CN/cross-version-integration.md#依赖与容器)，不能将cp310包强行用于其他ABI。新版本仍需目标真机验收。

### B. 电脑PowerShell：准备Key

首次创建配置（已有.env时跳过复制）：

```powershell
Copy-Item -LiteralPath '.env.example' -Destination '.env'
```

打开文件填写自己的两把Key后保存关闭：

```powershell
notepad .env
```

仅首次在仓库根目录复制.env.example为.env，填写DOUBAO_SPEECH_API_KEY和ARK_API_KEY。已有.env不要覆盖。Key、真实反馈、日志和录音不入Git、不进交付ZIP。云端服务仍需联网，TLS1.2和证书校验默认开启。

### C. 电脑PowerShell：上传并登录PC2

确认机器人与电脑同网，旧自研Agent和网页服务已停止。以下每个代码框单独执行，等待输入密码、传输完成、返回提示符再继续。

步骤1：进入电脑仓库根目录（当前开发电脑示例）

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码'
```

其他电脑填写实际项目路径。

步骤2：输入当前机器人Wi-Fi IP

```powershell
$RobotIp = (Read-Host '输入机器人当前 PC2 Wi-Fi IP').Trim()
```

填写机器人信息页显示的实际IP。

步骤3：检查是否输入地址

```powershell
if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
```

如报错，请重新输入IP。

步骤4：创建项目目录

```powershell
ssh "agi@$RobotIp" 'mkdir -p /home/agi/eldercare-x2'
```

输入密码，已有目录须确认属于本项目。

步骤5：上传离线程序包

```powershell
scp -O .\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip "agi@$($RobotIp):/home/agi/eldercare-x2/"
```

等待文件显示100%。

步骤6：单独上传Key配置

```powershell
scp -O .\.env "agi@$($RobotIp):/home/agi/eldercare-x2/.env"
```

等待.env显示100%。

步骤7：SSH登录PC2

```powershell
ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@$RobotIp"
```

输入SSH密码并核对SoC1横幅。保活参数用于检测连接中断。看到agi@agi提示符才执行下面Linux命令。

### D. 机器人PC2：解压

每条命令单独执行。

1. 进入上传目录

```bash
cd /home/agi/eldercare-x2
```

进入ZIP存放位置。

2. 设置配置文件权限

```bash
chmod 600 .env
```

仅当前用户可读写Key配置。

3. 解压交付包

```bash
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
```

生成或更新eldercare_x2程序子目录。

4. 移入配置

```bash
mv -n .env eldercare_x2/.env
```

已有目标配置时保留原文件；更换Key需明确核对目标.env。

5. 进入项目运行目录

```bash
cd eldercare_x2
```

后续脚本在此目录执行。

6. 设置正式配置权限

```bash
chmod 600 .env
```

确保配置仅当前用户可读写。

7. 加载ROS与AimDK环境

```bash
source scripts/bootstrap_robot_env.sh
```

自动检查当前环境、加载SDK消息包。12月19日新增真实类型支持检查及同一SDK前缀的共享库路径检测，必要时补充LD_LIBRARY_PATH。

8. 运行环境预检

```bash
python3 scripts/robot_preflight.py
```

检查依赖、ABI、消息字段和原生类型支持。看到ROS audio message/service fields and native type support OK及预检通过后继续。实际收音、云端和动作需要后续验证。

### 每次启动自研交互与查看食堂反馈

#### 1. 电脑PowerShell：登录PC2

已经登录PC2时直接跳到第2步。新窗口先输入IP：

```powershell
$RobotIp = (Read-Host '输入机器人当前 PC2 Wi-Fi IP').Trim()
```

```powershell
ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@$RobotIp"
```

#### 2. PC2：进入项目并加载环境

```bash
cd /home/agi/eldercare-x2/eldercare_x2
```

```bash
source scripts/bootstrap_robot_env.sh
```

确认旧自研Agent已经停止。只读检查：

```bash
pgrep -af 'start_robot_agent.py|run_robot_agent.py'
```

没有输出表示未发现匹配进程。有输出时在旧程序窗口按Ctrl+C停止。

#### 3. PC2：设置only_voice

```bash
bash scripts/set_robot_mode.sh only_voice
```

调用ROS模式服务，暂停原生大模型问答并保留收音链路。脚本检查服务实际响应和code=0。若报错，先排查本步。

#### 4. PC2：通过SSH重启PC3原生Agent

先查看PC3原生Agent的实际进程：

```bash
ssh -T agi@10.0.1.42 'bash -s -- status' < scripts/native_agent_control.sh
```

再刷新原生Agent，使模式设置生效：

```bash
ssh -T agi@10.0.1.42 'bash -s -- restart' < scripts/native_agent_control.sh
```

输入PC3密码。脚本执行完仍在PC2。restart内部先查旧PID；有旧进程时执行一次aima em stop-app agent，等待旧PID消失。若已经自动出现新进程，则直接核对；若没有，则执行一次aima em start-app agent。最后应显示Agent process exists。停止失败或旧PID未消失时先排查。音频还需实际验证。

如果需要手工排错，也可在第3步成功后单独SSH进入PC3操作（使用上面的restart脚本时跳过本段）。

```bash
ssh agi@10.0.1.42
```

确认登录横幅SoC2。查询当前真实Agent进程：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

有旧进程时，停止一次：

```bash
aima em stop-app agent
```

停止成功后等待5秒：

```bash
sleep 5
```

再次检查PID：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

若已出现新PID，直接核对状态。若旧PID仍在或管理异常，停止排查。只有确认旧进程已退出且没有新进程时，启动一次：

```bash
aima em start-app agent
```

再次查看真实进程：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

确认原生Agent运行后退回PC2：

```bash
exit
```

已实机运行过的合并入口也可代替第3、4步，两种方法选一种：

```bash
bash scripts/robot_interaction_mode.sh only_voice
```

#### 5. PC2：确认模式和收音话题

说原生唤醒词、问“现在几点”，确认原生大模型停止问答。只读查询实际音频话题：

```bash
ros2 topic info /agent/process_audio_output -v
```

应有发布端。若话题改名，则查询现场同类型话题：

```bash
ros2 topic list -t | grep ProcessedAudioOutput
```

无发布端时检查PC3原生Agent；实际音频数据由下一步启动时确认。

#### 6. PC2：启动完整自研交互

让机器人通过原生控制稳定站立，留出手臂活动空间，然后启动。

```bash
bash scripts/start_robot_agent.sh --confirm-only-voice
```

--confirm-only-voice表示操作者已核对实际模式。脚本自动加载环境并组合完整参数。下表解释各参数，日常运行仅执行上面一条命令即可。

| 参数 | 用途 |
|---|---|
| --transport aimdk | 真机ROS音频传输 |
| --enable-robot-audio | 启用真机语音 |
| --competition-mode | 智慧养老对话流程 |
| --health-semantic model | 由模型理解健康问询 |
| --llm-model doubao-seed-2-0-mini-260428 | 当前对话模型 |
| --presentation-backend aimdk | 真机表现接口 |
| --enable-robot-presentation | 屏幕表情 |
| --enable-robot-motion | 允许预设动作 |
| --mic-stream-id auto | 自动观察实际VAD麦流 |
| --vad-idle-seconds 1.5 | 缺END时停收补交 |
| --aimdk-streaming-asr | 收音期间实时上传ASR |
| DOUBAO_SPEECH_TLS=1.2 | 默认TLS1.2连接 |
| --dining-feedback-records | 食堂反馈JSONL路径 |
| --log-file / --metrics-file | 独立运行日志及耗时统计 |

看到等待实际VAD音频提示后，30秒内说“灵犀灵犀”或“你好灵犀”，观察实际麦流、识别文字和回答。明确知道麦流为1时，可停止当前程序后改用：

```bash
bash scripts/start_robot_agent.sh --confirm-only-voice --mic-stream-id 1
```

只测试语音可加--voice-only，允许缺少接口时部分运行可加--allow-partial。完整展示保留默认入口和稳定站立、控制权及8秒动作间隔检查。

#### 7. 电脑另开PowerShell：打开食堂反馈网页

保留Agent窗口。今天出现过在桌面找不到open_dining_dashboard.cmd的问题。先进入电脑项目目录（当前开发电脑示例）：

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码'
```

其他电脑填写实际仓库位置，或进入完整x2_v1_handoff交付目录。再执行：

```powershell
.\open_dining_dashboard.cmd
```

输入机器人当前Wi-Fi IP，在新SSH窗口输入密码。浏览器会自动打开脚本打印的本地地址（通常http://127.0.0.1:18765/），保留SSH窗口。多个项目目录时选择当前Agent使用的目录。

网页负责查看，Agent负责保存：描述意见、复述、明确确认、写入data/dining_feedback.jsonl。网页未运行时仍会保存，以后打开可查看历史。

#### 8. 验收及停止

依次验证语音唤醒、连续对话、表情、挥手和比心（间隔至少8秒）、食堂反馈确认及网页记录。观察完整播音、动作收回和站立稳定。播完后在自研Agent窗口按Ctrl+C停止，关闭网页SSH窗口。可清理当前会话变量：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS X2_AUDIO_PROFILE_OVERRIDE
```

需要恢复原生问答时继续执行恢复流程。

<a id="现场部署"></a>

## 使用当前电脑部署到另一台X2

电脑已有源码、私有.env和当前交付包时，先确认机器人与电脑同网及原生问答正常。新PowerShell执行：

```powershell
$ProjectDir = (Read-Host '输入电脑上的仓库根目录').Trim().Trim('"')
```

提示后只粘贴实际项目路径。当前开发电脑示例：

```text
C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码
```

```powershell
Set-Location -LiteralPath $ProjectDir -ErrorAction Stop
```

```powershell
if (-not (Test-Path -LiteralPath '.\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip')) { throw '先构建当前交付包' }
```

```powershell
if (-not (Test-Path -LiteralPath '.\.env')) { throw '先准备私有.env' }
```

```powershell
Get-Content -LiteralPath '.\dist\x2_v1_handoff\source-commit.txt'
```

下面按顺序执行上面的逐条命令，链接直接指向对应步骤。

| 步骤 | 执行窗口 | 操作 |
|---|---|---|
| 2 | 电脑PowerShell | [输入IP、创建目录、上传程序与配置](#c-电脑powershell上传并登录pc2) |
| 3 | 电脑PowerShell | SSH登录PC2 |
| 4 | PC2 | [解压、配置与预检](#d-机器人pc2解压) |
| 5 | PC2 | [切换only_voice](#3-pc2设置only_voice) |
| 6 | PC2 | [经SSH重启PC3原生Agent](#4-pc2通过ssh重启pc3原生agent) |
| 7 | PC2 | [确认收音](#5-pc2确认模式和收音话题)，[启动交互](#6-pc2启动完整自研交互) |
| 8 | 电脑另开PowerShell | [进入仓库并打开反馈网页](#7-电脑另开powershell打开食堂反馈网页) |
| 9 | 真机 | [验收及停止](#8-验收及停止) |
| 10 | PC2 | [恢复原生交互](#恢复原生交互) |

## 恢复原生交互

先在自研Agent窗口按Ctrl+C停止。PC2逐条执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
```

```bash
source scripts/bootstrap_robot_env.sh
```

设置normal模式，等待成功响应：

```bash
bash scripts/set_robot_mode.sh normal
```

刷新PC3原生Agent，使模式生效：

```bash
ssh -T agi@10.0.1.42 'bash -s -- restart' < scripts/native_agent_control.sh
```

也可使用合并命令代替模式设置和重启：

```bash
bash scripts/robot_interaction_mode.sh normal
```

确认真实进程恢复后，说原生唤醒词并问“现在几点”，验证实际原生回答。

## 清理自研项目并重新部署

用于删除本项目后，从头重测部署流程。本节为**不备份、直接删除**方案：项目内的代码、离线依赖、私有 `.env`、日志和食堂反馈记录会一起删除。需要保留的数据应先自行备份；本节命令不创建备份。

删除目标固定为 `/home/agi/eldercare-x2`。电脑上的源码、交付包及已有备份保留；机器人原生系统、`/home/agi/aimdk`、`/agibot`、`/opt/ros` 和运控目录均不作为删除目标。不使用sudo，不修改原生服务。其他部署目录或旧备份不能通过扩大通配符直接删除，须另行核对来源与准确路径。

### 清理前停止进程并连接PC2

在自研Agent、反馈网页服务和诊断脚本各自的终端按Ctrl+C停止。不要停止原生Agent或运控服务。

已经登录PC2时跳过下面的连接命令。尚未连接时，在电脑Windows PowerShell整体执行，按提示输入机器人当前Wi-Fi IP：

```powershell
& {
    $RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
    if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
    ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@$RobotIp"
}
```

核对登录横幅为PC2（已测设备SoC1）；后面的Linux命令在机器人SSH窗口执行，不在 `PS C:\...>` 窗口执行，也不在PC3执行。

### 只读盘点项目目录

```bash
cd /home/agi
pgrep -af 'start_robot_agent.py|run_robot_agent.py|feedback_dashboard.py|aimdk_.*probe.py|aimdk_asr_diagnostic.py'
find /home/agi -mindepth 1 -maxdepth 1 \( -iname '*eldercare*' -o -iname '*x2*' -o -name logs \) -printf '%y %p\n'
```

确认没有相关运行进程，并核对 `/home/agi/eldercare-x2` 是本项目目录后继续。find只用于列出候选路径，名称匹配不能单独证明属于本项目。发现其他目录时先核对，不自动删除；若项目目录本来不存在，可跳过删除。

### 直接删除已核对的项目目录

在PC2 SSH终端整体执行下面一段。程序会再次检查路径、符号链接和运行进程，检查不通过则停止，不执行删除。

```bash
cd /home/agi
python3 - <<'PY'
from pathlib import Path
import shutil
import subprocess

target = Path('/home/agi/eldercare-x2')

if target.is_symlink() or not target.is_dir():
    raise SystemExit('目录检查失败，未删除')

if target.resolve().parent != Path('/home/agi').resolve():
    raise SystemExit('路径检查失败，未删除')

check = subprocess.run(
    ['pgrep', '-af',
     'start_robot_agent.py|run_robot_agent.py|feedback_dashboard.py|aimdk_.*probe.py|aimdk_asr_diagnostic.py'],
    capture_output=True, text=True
)
if check.returncode != 1:
    print(check.stdout)
    raise SystemExit('存在相关进程或查询异常，未删除')

shutil.rmtree(target)
print('已删除：', target)
print('目录是否仍存在：', target.exists())
PY
```

### 清理后核对与重新部署

删除结束后，再单独执行只读核对：

```bash
find /home/agi -mindepth 1 -maxdepth 1 \( -iname '*eldercare*' -o -iname '*x2*' -o -name logs \) -printf '%y %p\n'
```

删除输出中目录存在状态应为False。后续查询无匹配输出，只表示上述用户目录候选项不存在，不代表整机恢复出厂。2026-12-04用户已执行本节删除命令，确认项目路径不存在，且后续查询无匹配输出。

删除项目不会重置交互模式；需要原生问答时，先按[恢复原生交互](#恢复原生交互)设置normal并实际验证。随后从[首次部署与更新离线包](#首次部署与更新离线包)或[当前电脑部署完整流程](#现场部署)重新开始，保留本次使用的提交号及测试结果。

## 常见问题

| 现象 | 处理 |
|---|---|
| SDK标记0.0.0/未知 | 不再因标签拒绝启动；检查消息接口、ROS环境和包ABI |
| install/local_setup.bash不存在 | 使用bootstrap自动加载；已预加载的ROS可直接用，其他设备入口用X2_ENV_SETUP指定 |
| libaimdk_msgs__rosidl_generator_py.so找不到 / UnsupportedTypeSupport | 更新12月19日修复版，重新加载bootstrap；仍失败时按修复记录查询原生共享库 |\n| PowerShell找不到open_dining_dashboard.cmd | 先进入仓库或完整交付目录，再运行网页命令 |\n| Agent连接建立但没声音 | 看是否收到实际VAD；音频话题不存在先查PC3原生进程，存在但无数据再查唤醒/麦流/ROS组网 |
| 多路麦流/话题 | 使用--mic-stream-id或X2_AUDIO_INPUT_TOPIC明确指定，不靠版本猜测 |
| ASR EOF/BAD_RECORD_MAC | 默认TLS1.2；保留证书校验，握手最多2次重试、总等待15秒；持续失败需排查网络/服务，不能保证自动恢复 |
| 401/403/429或证书校验失败 | 不自动重复请求；核对Key、资源权限/额度或证书，不关闭证书校验 |
| 没动作 | 完整入口已包含开关；检查站立、控制权、8秒间隔、接口适配及回执 |
| already running/500 | 检查真实进程和音频，不能把所有500当作成功；不反复杀进程或重启 |
| Python/CPU不匹配 | 重建对应依赖包或使用匹配的官方容器；不移除ABI检查强行加载 |
| 网页没新增 | Agent运行、明确确认、网页与Agent的JSONL路径相同；网页本身不负责保存 |
| Windows提示source/python3不存在 | 当前是电脑PowerShell；先SSH进入PC2，再执行Linux命令 |

完整只读接口报告：PC2项目目录执行source scripts/bootstrap_robot_env.sh，再运行python3 scripts/robot_capabilities.py。报告不录音、不读Key、不下发动作。接口新增且不影响必需字段时可兼容；改名/语义变化未有适配器时仍需实现和真机验收。

### 已部署v0.5.0的局部修复

已经部署v0.5.0时，可按[12月19日修复记录](docs/zh-CN/2026-12-19-native-library-fix.md)仅上传修改的两个脚本，再重新预检及启动。

## 演示视频

2026-11-19现场演示，分别记录电脑屏幕操作与机器人实机。点击预览图或下方链接进入视频文件页面播放；如果浏览器未显示播放器，可使用文件页面的下载入口观看。两段视频分别展示现场过程，不作为全部功能或全部动作验收证明。

| 电脑屏幕录制（约4分45秒） | 机器人实机（约2分51秒） |
|---|---|
| [![电脑屏幕演示预览](docs/media/x2-desktop-preview.jpg)](docs/media/x2-desktop-demo.mp4) | [![机器人实机演示预览](docs/media/x2-robot-preview.jpg)](docs/media/x2-robot-demo.mp4) |
| [播放／下载电脑屏幕视频](docs/media/x2-desktop-demo.mp4) | [播放／下载机器人实机视频](docs/media/x2-robot-demo.mp4) |

电脑录屏为适合仓库分发的H.264压缩副本，保留原分辨率、完整时长和声音；实机视频保留原文件。开发电脑上的两份原视频没有修改。视频仅用于项目展示，不包含在机器人运行所需的离线部署包中。


## 容器镜像交付

容器与ZIP共享本次TLS、音频及启动代码。镜像构建文件和Actions已同步更新；每次源码变更生成新的提交号镜像，旧镜像不会自动包含优化。只使用Actions成功构建、源码摘要匹配的交付附件，不能拿历史镜像当当前版本。

在官方允许且已安装Podman/Docker的设备上，按[docker交付说明](docker/CONTAINER-QUICKSTART.md)导入：

```bash
bash run.sh load
bash run.sh preflight
```

容器模式先执行bash run.sh mode-only-voice，确认服务响应后在宿主机使用交付scripts/native_agent_control.sh通过SSH刷新PC3。完整命令见[docker交付说明](docker/CONTAINER-QUICKSTART.md)，避免依赖宿主机ROS。确认原生only_voice并稳定站立后：

```bash
export X2_ONLY_VOICE_CONFIRMED=1
bash run.sh full-agent
```

容器入口同样自动加载只读挂载的SDK，使用真实麦流发现及TLS1.2，记录持久化在state目录。SDK/ROS/系统库须与目标固件匹配；不替换原生SDK。已有设备Docker服务被禁用时，不自行解禁；需设备方提供官方环境。官方v1.2.0起要求PC2容器构建运行，外部上位机跨机模式另需匹配SDK和ROS组网。[官方说明](https://x2-aimdk.agibot.com/zh-cn/latest/quick_start/prerequisites.html)。

截至本次记录，容器运行入口和构建流程已更新，尚未取得本次容器整包真机验收。历史镜像记录见[2026-11-20构建](docs/zh-CN/2026-11-20-full-container-build.md)。

## 代码与开发文档

| 主题 | 入口 |
|---|---|
| 本次适配、限制和测试 | [跨版本接入说明](docs/zh-CN/cross-version-integration.md) |
| 赛场环境差异与原始原因 | [12月5日现场记录](docs/zh-CN/2026-12-05-onsite-integration.md) |
| 原生Agent异常历史 | [启停分析](docs/zh-CN/2026-12-03-native-agent-restart-analysis.md) |
| 动作表情目录 | [自主表现](docs/zh-CN/autonomous-presentation.md) |
| 食堂反馈 | [使用说明](docs/zh-CN/stage4-dining-feedback.md) |
| 版本与来源 | [CHANGELOG](CHANGELOG.md)、[版本管理](docs/zh-CN/version-management.md)、[开源引用](开源引用说明.md) |

私有配置、运行日志、录音和真实JSONL不提交Git。药品与提醒配置为演示资料，不能代替个人医嘱或真实预约。
