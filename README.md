# LingXi X2 Custom Interaction System Integration

灵犀X2自研交互系统：语音唤醒、连续对话、屏幕表情、预设动作，以及经用户确认后保存、网页查看的食堂反馈。

**当前主线以2026-12-05/06赛场问题为依据更新。** 默认使用TLS 1.2、按实际VAD发现麦流、自动加载可用ROS环境，不再按SDK版本号拒绝启动。未知接口仍须适配，不能据此宣称所有历史及未来SDK均已验证。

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

当前版本 **v0.5.0**；比赛前快照保存为 **v0.4.0**。[两个版本对比](https://github.com/1416507479xzt/-LingXi-X2-Custom-Interaction-System-Integration/compare/v0.4.0...v0.5.0)、[版本管理与回退](docs/zh-CN/version-management.md)。源码主线main；版本变更见[CHANGELOG](CHANGELOG.md)。历史v0.3.0标签和旧18f4a23交付包不包含后续表情动作及现场连接适配。Git更新后必须重新构建交付包；现存ZIP和镜像不会自动更新。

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
| 当前新实现 | 已将TLS方案正式集成，增加实际麦流发现、环境加载、接口适配、统一启动与原生Agent管理；本次新组合尚未完成新的整包真机验收 |
| 未扩展的结论 | 未逐项验证全部29动作、所有SDK、长期运行或容器真机运行；不承诺固定响应时延 |

[12月5日记录](docs/zh-CN/2026-12-05-onsite-integration.md)、[本次优化与兼容边界](docs/zh-CN/cross-version-integration.md)。业务对话继续使用Mini和原有完整回答策略，不重新引入已撤回的延迟实验。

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

```powershell
Set-Location .\-LingXi-X2-Custom-Interaction-System-Integration
git sparse-checkout set x2_agent scripts data tests docker .github docs/zh-CN docs/en docs/fr
python scripts/build_v1_handoff.py --download-wheels
```

现有电脑保留私有配置并确认本地修改已保存，再更新main、重建：

```powershell
git pull --ff-only
python scripts/build_v1_handoff.py
```

默认交付目录dist/x2_v1_handoff包含Linux aarch64/Python3.10 ZIP、统一启动工具、反馈网页工具、START-HERE.md、源码提交号及SHA256SUMS；机器人不需要pip下载依赖。START-HERE与本README同步。首次缺wheel时加--download-wheels。其他Python/CPU目标见[依赖构建](docs/zh-CN/cross-version-integration.md#依赖与容器)，不能将cp310包强行用于其他ABI。新版本仍需目标真机验收。

### B. 电脑PowerShell：准备Key

仅首次在仓库根目录复制.env.example为.env，填写DOUBAO_SPEECH_API_KEY和ARK_API_KEY。已有.env不要覆盖。Key、真实反馈、日志和录音不入Git、不进交付ZIP。云端服务仍需联网，TLS1.2和证书校验默认开启。

### C. 电脑PowerShell：上传并登录PC2

每次只复制一个代码框，执行完再继续。先整体运行：

```powershell
& {
    $RobotIp = (Read-Host '输入机器人当前 PC2 Wi-Fi IP').Trim()
    if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
    ssh "agi@${RobotIp}" 'mkdir -p /home/agi/eldercare-x2'
    if ($LASTEXITCODE -ne 0) { throw '创建项目目录失败' }
    scp -O .\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip "agi@${RobotIp}:/home/agi/eldercare-x2/"
    if ($LASTEXITCODE -ne 0) { throw '程序上传失败' }
    scp -O .\.env "agi@${RobotIp}:/home/agi/eldercare-x2/.env"
    if ($LASTEXITCODE -ne 0) { throw '配置上传失败' }
    ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@${RobotIp}"
}
```

逐次自行输入SSH密码。登录横幅应为PC2/SoC1。若回到PS提示符，应重新SSH，不能在那里继续输入Linux命令。只有已核对属于本项目的目录才可用于更新，不覆盖其他人的目录。

### D. 机器人PC2：解压

先停止旧自研Agent和网页服务，再执行：

```bash
cd /home/agi/eldercare-x2
chmod 600 .env
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
mv -n .env eldercare_x2/.env
cd eldercare_x2
chmod 600 .env
```

mv -n保留已有项目.env；要更换Key时明确修改目标配置，不将上传成功误认为旧配置已覆盖。下面命令自动识别已加载环境或设备现有环境脚本，旧install路径不存在时不再强行source：

```bash
source scripts/bootstrap_robot_env.sh
python3 scripts/robot_preflight.py
```

预检核对依赖、包ABI和必要音频字段。SDK版本号仅作记录；没有匹配ABI、缺消息类型/字段或未加载ROS仍会报错。需要设备方的其他入口时先export X2_ENV_SETUP或X2_AIMDK_SETUP；不会修改原生文件。

### 每次启动自研交互与查看食堂反馈

#### 1. PC2：设置only_voice并恢复原生收音

停止旧自研Agent后执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
bash scripts/robot_interaction_mode.sh only_voice
```

该命令明确设置only_voice，再通过SSH在PC3刷新原生Agent，需要输入PC3密码。它不会由Agent自行调用。停止失败/旧PID仍存在时停止流程；旧进程退出后若已自动恢复，不重复启动，否则只启动一次并确认真实进程。get-app只返回配置不能证明进程运行。

**原生Agent须保持运行，它提供收音；only_voice暂停原生大模型问答。** 服务返回和进程存在仍不等于已确认实际模式。先问原生唤醒词“现在几点”，结合下一步实际收音确认，不能只因没有声音判定成功。若本次已完成这些步骤，可跳过重复切换。需要手工处理时见[原生状态与错误](docs/zh-CN/cross-version-integration.md#原生agent状态)。

#### 2. PC2：启动完整自研交互

由操作者通过原生控制方式让机器人稳定站立并留出手臂空间，然后执行：

```bash
bash scripts/start_robot_agent.sh --confirm-only-voice
```

--confirm-only-voice是人工确认标志，不会替你切模式。统一入口默认启用Mini对话、语音、表情、动作、实时ASR、1.5秒缺END收尾、食堂记录与运行日志，默认TLS1.2；无需临时Python补丁或长参数。

**看到等待实际VAD音频后，在30秒内说“灵犀灵犀”或“你好灵犀”，再说一句话。** 程序观察实际麦流并保留第一句话；版本号不参与猜测。单一路径选择后显示实际stream_id，未收到音频、多路歧义或同话题存在多个发布端时会明确停止，不把“会话连接建立”当作全部功能就绪。需要更长准备时间可设置X2_AUDIO_WAIT_SECONDS（5到120秒）。

已知实际麦流时也可显式指定：

```bash
bash scripts/start_robot_agent.sh --confirm-only-voice --mic-stream-id 1
```

只测试语音时加--voice-only；希望缺少表情/动作接口时明确降级运行则加--allow-partial。默认完整模式缺必要适配会停止，不悄悄省略功能。动作始终保留稳定站立、控制状态、8秒间隔和不确定请求不重发的约束。

电脑也可在仓库根目录或交付目录运行start_robot_agent.cmd，输入PC2 IP并登录；前提同样是已完成only_voice和站立准备。它调用同一个机器人启动入口。

#### 3. 电脑另开PowerShell：打开食堂反馈网页

保留Agent窗口。若在仓库根目录，执行：

```powershell
.\open_dining_dashboard.cmd
```

若从现成交付目录启动，执行同名文件。输入当前机器人IP，在新SSH窗口自行输入密码并保留窗口；浏览器会打开脚本实际打印的localhost地址（通常http://127.0.0.1:18765/）。多套部署并存时选择本轮Agent所在目录。

网页只负责查看，Agent负责保存：食堂描述→复述→用户明确确认→data/dining_feedback.jsonl。不开网页也会保存，打开网页可查历史，网页new不代表已通知食堂工作人员。

#### 4. 联测与停止

依次测试唤醒、环节一状态问询、环节二生活安排、挥手/间隔8秒后比心、表情，以及食堂反馈确认和网页新增记录。观察完整播音、动作收回与站立。服务accepted只代表受理。

机器人播完后按Ctrl+C停止Agent，关闭网页SSH窗口。临时标志可清理：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS X2_AUDIO_PROFILE_OVERRIDE
```

这不会恢复原生问答，不删除配置/记录。日志保存在项目logs中；不保存录音，配置与日志都不自动上传GitHub。

<a id="现场部署"></a>

## 使用当前电脑部署到另一台X2

本节与首次部署并列，适用于电脑已有源码、私有.env和交付包。机器人与电脑同网，确认PC2当前IP和原生问答正常。

电脑另开PowerShell，先整体执行：

```powershell
& {
    $ProjectDir = (Read-Host '输入电脑上的仓库根目录').Trim().Trim('"')
    if ([string]::IsNullOrWhiteSpace($ProjectDir)) { throw '仓库根目录不能为空' }
    Set-Location -LiteralPath $ProjectDir -ErrorAction Stop
    if (-not (Test-Path -LiteralPath '.\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip')) { throw '先构建当前交付包' }
    if (-not (Test-Path -LiteralPath '.\.env')) { throw '先准备私有.env' }
    Get-Content -LiteralPath '.\dist\x2_v1_handoff\source-commit.txt'
}
```

出现输入提示后只粘贴仓库目录路径，不加cd、不加引号。当前开发电脑示例：

```text
C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码
```

其他电脑填写自己的实际路径。确认交付提交为本次构建后，依次执行上面的[C上传](#c-电脑powershell上传并登录pc2)、[D解压](#d-机器人pc2解压)、only_voice、统一启动和反馈网页步骤。不复用旧机器人IP，不重新下载依赖到机器人，不复制旧反馈作为新机验收。

## 恢复原生交互

先Ctrl+C停止自研Agent，在PC2项目目录执行：

```bash
bash scripts/robot_interaction_mode.sh normal
```

输入PC3密码，确认真实Agent进程恢复，再说原生唤醒词、问“现在几点”，以正常回答为准。此命令只调用交互模式服务和原生Agent管理，不修改SDK、系统或运控。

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
| Agent连接建立但没声音 | 看是否收到实际VAD；音频话题不存在先查PC3原生进程，存在但无数据再查唤醒/麦流/ROS组网 |
| 多路麦流/话题 | 使用--mic-stream-id或X2_AUDIO_INPUT_TOPIC明确指定，不靠版本猜测 |
| ASR EOF/BAD_RECORD_MAC | 默认TLS1.2；保留证书校验，握手最多2次重试、总等待15秒；持续失败需排查网络/服务，不能保证自动恢复 |
| 401/403/429或证书校验失败 | 不自动重复请求；核对Key、资源权限/额度或证书，不关闭证书校验 |
| 没动作 | 完整入口已包含开关；检查站立、控制权、8秒间隔、接口适配及回执 |
| already running/500 | 检查真实进程和音频，不能把所有500当作成功；不反复杀进程或重启 |
| Python/CPU不匹配 | 重建对应依赖包或使用匹配的官方容器；不移除ABI检查强行加载 |
| 网页没新增 | Agent运行、明确确认、网页与Agent的JSONL路径相同；网页本身不负责保存 |
| Windows提示source/python3不存在 | 当前是电脑PowerShell；先SSH进入PC2，再执行Linux命令 |

完整只读接口报告：PC2项目目录执行source scripts/bootstrap_robot_env.sh，再运行python3 scripts/robot_capabilities.py。报告不录音、不读Key、不下发动作。接口新增且不影响必需字段时可兼容；改名/语义变化未有适配器时仍需实现和真机验收。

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
