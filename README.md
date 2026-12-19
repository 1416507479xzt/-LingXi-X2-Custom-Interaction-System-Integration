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

### A. 电脑PowerShell：取得源码并构建

首次取得源码时，在电脑安装 Git、Python 和 OpenSSH，执行下面一组命令：

```powershell
git clone --depth 1 --filter=blob:none --sparse https://github.com/1416507479xzt/-LingXi-X2-Custom-Interaction-System-Integration.git
Set-Location .\-LingXi-X2-Custom-Interaction-System-Integration
git sparse-checkout set x2_agent scripts data tests docker .github docs/zh-CN docs/en docs/fr
python scripts/build_v1_handoff.py --download-wheels
```

依次取得仓库、进入目录、拉取部署源码、下载锁定依赖并生成离线包。

已有仓库的电脑在当前仓库根目录（main分支且修改已保存）执行：

```powershell
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw "源码更新失败" }
python scripts/build_v1_handoff.py
```

这两项操作分别更新源码并重新打包。若缺少wheel，构建命令加--download-wheels。交付目录为dist/x2_v1_handoff，包含ZIP、网页工具和校验清单。直接接收完整交付目录的电脑无需重新构建。其他Python/CPU见[依赖构建](docs/zh-CN/cross-version-integration.md#依赖与容器)。

### B. 首次配置两把Key（只做一次）

在电脑仓库根目录执行：

```powershell
if (-not (Test-Path -LiteralPath '.env')) { Copy-Item '.env.example' '.env' }
notepad .env
```

在记事本填写自己的DOUBAO_SPEECH_API_KEY（语音）和ARK_API_KEY（对话模型），保存关闭。已有配置会保留。云端服务需要联网。

### C. 上传、解压与预检

按照下方[使用当前电脑部署到另一台X2](#现场部署)的步骤1至步骤4完成首次下发；后续同一台机器人更新代码时，也使用这四步。若直接使用现成交付目录，在该目录执行上传命令时，将ZIP路径改为 .\eldercare_x2_aarch64_py310.zip，并单独准备私有.env。

### 每次启动自研交互与查看食堂反馈

已经完成部署的机器人，日常只需以下四步。

#### 1. 电脑PowerShell：登录PC2

已经在PC2终端时跳过连接。执行：

```powershell
& {
    $RobotIp = (Read-Host '输入机器人当前 PC2 Wi-Fi IP').Trim()
    if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
    ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@$RobotIp"
}
```

输入设备当前Wi-Fi IP及密码，看到SoC1横幅后进入PC2。保活参数用于检测SSH连接中断。

#### 2. PC2：切换only_voice及启动原生Agent

停止旧自研Agent后执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2 && \
    bash scripts/robot_interaction_mode.sh only_voice
```

第一行进入项目目录，第二行自动加载SDK环境、设置only_voice，并从PC2连接机内PC3（10.0.1.42）刷新原生Agent。输入PC3密码；脚本检查旧PID、等待退出并按需启动，出现Agent process exists表示进程已运行。模式服务失败或原生启动异常时先排查。[原生Agent详细说明](docs/zh-CN/cross-version-integration.md#原生agent状态)。

说原生唤醒词并问“现在几点”，确认原生大模型已停止问答。PC3原生Agent仍提供收音。

#### 3. PC2：启动完整语音、表情与动作

机器人稳定站立并留出手臂空间后执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2 && \
    bash scripts/start_robot_agent.sh --confirm-only-voice
```

进入项目并启动完整交互。--confirm-only-voice确认实际模式已切换。启动器自动加载ROS/SDK和共享库，检查消息接口，默认使用TLS1.2、自动选择实际麦流、Mini模型、流式ASR、表情和动作、食堂记录与日志。看到等待VAD提示后30秒内说“你好灵犀”，观察识别和回答。[启动参数与适配说明](docs/zh-CN/cross-version-integration.md)。

#### 4. 电脑另开PowerShell：打开食堂反馈网页

保留Agent窗口，使用下面一个代码框进入项目并打开网页（当前开发电脑示例）：

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码' -ErrorAction Stop
.\open_dining_dashboard.cmd
```

其他电脑将第一行改为自己的仓库或完整交付目录。输入当前机器人IP和SSH密码，保留新窗口，浏览器自动打开本地网页。Agent在用户确认后保存data/dining_feedback.jsonl，网页打开与否均可记录。

验收语音、连续对话、表情、动作（间隔至少8秒并观察稳定收回）、食堂反馈和网页新增记录。结束时等播音完成，按Ctrl+C停止Agent，关闭网页窗口；需要原生问答时按[恢复原生交互](#恢复原生交互)执行。

<a id="现场部署"></a>

## 使用当前电脑部署到另一台X2

本节适用于已有仓库、私有.env及新版交付包的电脑。遵循以下步骤即可完成完整部署。先确认机器人与电脑同网、原生问答正常；更新已有机器人时停止旧自研Agent与反馈网页服务。每个命令框整体复制，等运行完成再继续。

### 步骤1：电脑PowerShell准备仓库与交付包

```powershell
& {
    $ProjectDir = 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码'
    Set-Location -LiteralPath $ProjectDir -ErrorAction Stop
    if (-not (Test-Path -LiteralPath '.\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip')) { throw '先构建当前交付包' }
    if (-not (Test-Path -LiteralPath '.\.env')) { throw '先准备私有.env' }
    Get-Content -LiteralPath '.\dist\x2_v1_handoff\source-commit.txt'
}
```

第一行是当前电脑的仓库位置，换电脑时改成实际路径。随后进入仓库、检查ZIP和Key文件是否存在，并显示交付包源码提交号。出现报错时先完成上面的构建或Key配置。

### 步骤2：电脑PowerShell上传程序和配置

```powershell
. {
    $RobotIp = (Read-Host '输入机器人当前 PC2 Wi-Fi IP').Trim()
    if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
    ssh "agi@$RobotIp" 'mkdir -p /home/agi/eldercare-x2'
    if ($LASTEXITCODE -ne 0) { throw '创建项目目录失败' }
    scp -O .\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip "agi@$($RobotIp):/home/agi/eldercare-x2/"
    if ($LASTEXITCODE -ne 0) { throw '程序上传失败' }
    scp -O .\.env "agi@$($RobotIp):/home/agi/eldercare-x2/.env"
    if ($LASTEXITCODE -ne 0) { throw '配置上传失败' }
}
```

输入当前IP（该地址保留供下一步SSH使用），按提示逐次输入SSH密码。命令依次创建项目目录、上传程序ZIP和私有配置；两个文件均显示100%后继续。已有目录必须确认属于本项目。

### 步骤3：电脑PowerShell登录PC2

```powershell
ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@$RobotIp"
```

看到SoC1登录横幅和agi@agi提示符才执行以下Linux命令。如果回到PS C:\...>，需要重新SSH登录。

### 步骤4：PC2解压、配置与预检

```bash
cd /home/agi/eldercare-x2 && \
chmod 600 .env && \
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip . && \
mv -n .env eldercare_x2/.env && \
cd eldercare_x2 && \
chmod 600 .env && \
source scripts/bootstrap_robot_env.sh && \
python3 scripts/robot_preflight.py
```

这组命令依次进入上传位置、保护Key文件、解压ZIP、将配置移入项目、加载ROS/SDK环境及执行预检。&&表示前一项成功才执行下一项。mv -n保留已有正式配置。12月19日修复已包含共享库发现和真实类型支持检查，看到ROS audio message/service fields and native type support OK及预检通过后继续。

### 步骤5：PC2切换模式并刷新PC3原生Agent

```bash
cd /home/agi/eldercare-x2/eldercare_x2 && \
    bash scripts/robot_interaction_mode.sh only_voice
```

自动设置only_voice并通过SSH刷新PC3的原生Agent，按提示输入PC3密码。脚本会根据实际进程状态决定是否需要启动，成功后仍在PC2。问原生唤醒词和“现在几点”，确认原生大模型已停止问答。原生Agent应继续运行以提供VAD收音。

### 步骤6：PC2启动完整自研交互

```bash
cd /home/agi/eldercare-x2/eldercare_x2 && \
    bash scripts/start_robot_agent.sh --confirm-only-voice
```

机器人先稳定站立、留出手臂活动空间。此入口已包含完整语音、表情、动作、TLS1.2、麦流自动发现、食堂保存及日志。等待VAD提示时说“你好灵犀”，观察实际识别、回答及表现。缺少音频或接口时保留具体报错，按[常见问题](#常见问题)排查。

### 步骤7：电脑另开PowerShell打开反馈网页

```powershell
Set-Location -LiteralPath 'C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码' -ErrorAction Stop
.\open_dining_dashboard.cmd
```

先进入电脑项目目录再运行网页启动器。其他电脑改成实际路径。按提示输入当前IP、SSH密码；浏览器会打开脚本实际显示的本地地址，保持网页SSH窗口。

### 步骤8：逐项验收及停止

- 唤醒、连续对话及完整播音。
- 表情正常显示，挥手和比心等动作完整执行、收回，动作最小间隔8秒。
- 提交食堂意见并明确确认，网页增加对应记录。

完成后等播音结束，在Agent窗口按Ctrl+C停止，关闭网页窗口；继续执行下面的恢复命令。

## 恢复原生交互

旧自研Agent已停止时，在PC2执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2 && \
    bash scripts/robot_interaction_mode.sh normal
```

命令设置normal并通过SSH刷新PC3原生Agent。输入PC3密码，确认进程恢复后，说原生唤醒词并问“现在几点”，实际正常回答即完成。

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
