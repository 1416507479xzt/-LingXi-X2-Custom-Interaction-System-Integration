# LingXi X2 Custom Interaction System Integration

灵犀 X2 自研交互系统接入。

将仿真中的长者陪护交互迁移到灵犀 X2 真机：AimDK 接入麦克风、扬声器、屏幕表情和预设动作；豆包语音负责 ASR/TTS，`doubao-seed-2-0-mini-260428` 负责回答、上下文及表情/动作选择。食堂意见经用户确认后保存，可在电脑网页查看。

**现在从哪里开始：**已部署的机器人从[日常启动](#每次启动自研交互与查看食堂反馈)开始；新电脑或首次部署先完成[首次部署](#首次部署与更新离线包)。当前电脑接入另一台新机器人，使用[新机器人完整复现步骤](#现场部署)；只想恢复机器人自带问答，直接看[恢复原生交互](#恢复原生交互)。

源码主线为 `main`，本次更新包含赛场音频配置覆盖，请从当前提交重建交付包，旧 `18f4a23` ZIP不包含此选项；[v0.3.0第三版标签](docs/zh-CN/releases/v0.3.0.md)保留此前纯语音基线，当前语音、表情、动作联动包含后续main提交，不能用第三版标签代替当前完整效果。版本变化见[CHANGELOG](CHANGELOG.md)和[版本管理](docs/zh-CN/version-management.md)。

## 导航

- [当前使用的模型与语音服务](#当前使用的模型与语音服务)
- [当前验证状态](#当前验证状态)
- [执行窗口与设备](#执行窗口与设备)
- [首次部署与更新离线包](#首次部署与更新离线包)（含[日常启动与反馈网页](#每次启动自研交互与查看食堂反馈)）
- [使用当前电脑部署到另一台X2（比赛现场配置）](#现场部署)
- [恢复原生交互](#恢复原生交互)
- [清理自研项目并重新部署](#清理自研项目并重新部署)
- [常见问题](#常见问题)
- [演示视频](#演示视频)
- [容器镜像交付](#容器镜像交付)
- [代码与开发文档](#代码与开发文档)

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

2026-12-05，已在比赛现场另一台 X2 Ultra 上部署，用户确认“现在功能全部正常”。当前部署以本轮现场配置为主；此前自有机器人的 V1.0.0 记录保留为历史依据。[现场接入原因与验收记录](docs/zh-CN/2026-12-05-onsite-integration.md)。

| 项目 | 本轮确认范围 |
|---|---|
| 现场环境 | X2 Ultra；登录横幅 Agi `v1.1.5`；Linux aarch64、Python 3.10.12、ROS 2 Humble |
| SDK 实际标记 | `/home/agi/aimdk/version` 为 `aimdk v0.0.0-g14fe2e8`；没有 `install/local_setup.bash`；ROS 和消息包已预加载 |
| 音频配置 | 手动指定 `X2_AUDIO_PROFILE_OVERRIDE=1.0.0`，实际收音 `stream_id=1`；不是把现场 SDK 认定为 V1.0.0 |
| 原生 Agent | PC3（SoC2）运行，提供 `/agent/process_audio_output`；设置 `only_voice` 后仍须保持原生进程运行 |
| 语音、表情、动作与食堂反馈 | 用户确认本轮功能全部正常；动作开关 `--enable-robot-motion` 必须启用 |
| 对话策略 | 继续使用 Mini 和原有完整回答策略，未重新引入已撤回的延迟实验 |

本轮不是对全部29项动作逐项验收，也不代表所有SDK/固件均兼容。SDK版本匹配覆盖是人工显式选项，默认仍拒绝未知版本；消息字段检查、音频焦点和稳定站立约束保留。Ctrl+C期间焦点释放曾报错，本次加入退出信号处理修正；此项只有本地回归，尚未现场重测。长期稳定性、完整延迟统计和容器真机运行仍未验收。

## 执行窗口与设备

| 位置 | 用来做什么 | 如何识别 |
|---|---|---|
| 电脑Windows PowerShell | Git、构建/上传离线包、SSH连接、打开反馈网页 | 提示符以 `PS C:\...>` 开头 |
| 机器人PC2 SSH | 加载AimDK、切换模式、预检、运行自研Agent | 手头机器登录横幅显示SoC1；项目在 `/home/agi/eldercare-x2/eldercare_x2` |
| PC3机内SSH | 重启原生交互agent | 从PC2再SSH进入；手头机器横幅显示SoC2 |

**二开程序在PC2运行，不进入PC1开发，也不修改或重启PC1运控。** PC2与PC3都可能显示 `agi@agi`，只看提示符无法区分。SSH的 `exit` 每次只返回上一层。

PC2的Wi-Fi IP会随网络变化，每次从机器人信息页确认。PC3使用固定机内地址 `10.0.1.42`，不随PC2的Wi-Fi IP变化；从PC2连接PC3时直接使用下面的固定命令。

## 首次部署与更新离线包

**当前比赛现场采用ZIP部署，不需要安装或启用Docker：**使用[固定ZIP交付与逐项验收](docs/zh-CN/v1-offline-handoff.md)。开发电脑执行 `python scripts/build_v1_handoff.py`，将生成的 `dist/x2_v1_handoff/` 整个文件夹交给新电脑；里面已有机器人程序/离线依赖、网页工具和与本README一致的START-HERE说明；Key单独准备，调用机器人已有ROS/SDK，不覆盖原生SDK。

新电脑或首次部署时完成本节；同一版本日常使用无需重新打包、上传或解压。

### A. 电脑PowerShell：取得当前源码并构建

安装Git及Python 3.10或更新版本，在PowerShell执行：

```powershell
git clone --depth 1 --filter=blob:none --sparse https://github.com/1416507479xzt/-LingXi-X2-Custom-Interaction-System-Integration.git
Set-Location .\-LingXi-X2-Custom-Interaction-System-Integration
git sparse-checkout set x2_agent scripts data tests docker .github docs/zh-CN docs/en docs/fr
python scripts/build_v1_handoff.py --download-wheels
python -m zipfile -t .\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip
```

轻量克隆保留部署所需源码与文档，不下载演示视频和完整历史；需要视频时另行执行 `git sparse-checkout add docs/media`。构建会生成完整交付目录 `dist/x2_v1_handoff/`，其中包含ZIP、网页工具及校验清单。只复现、不开发的新电脑可直接接收该目录，跳过Git、Python与pip构建。

现有仓库在确认本地修改已保存后更新main，再构建即可。构建在电脑上下载锁定的Linux aarch64/Python3.10依赖，机器人无需pip安装；运行云端ASR/LLM/TTS仍需要网络。容器是候选方案，当前实机流程使用ZIP，见[容器说明](docs/zh-CN/docker-reproduction.md)。

### B. 电脑PowerShell：上传并连接PC2

在电脑仓库根目录执行，每行执行完再进行下一行：

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
ssh "agi@${RobotIp}" 'mkdir -p /home/agi/eldercare-x2'
scp -O .\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip "agi@${RobotIp}:/home/agi/eldercare-x2/"
ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```

输入SSH密码时不显示字符是正常的。`scp`完成后仍是Windows窗口；`ssh`登录成功后才进入机器人。

### C. 机器人PC2 SSH：停止旧Agent、解压与预检

如果旧Agent在另一个SSH窗口运行，先在那里按 `Ctrl+C`，不要在它运行时覆盖源码。然后执行：

```bash
cd /home/agi/eldercare-x2
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
cd eldercare_x2
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
export X2_AUDIO_PROFILE_OVERRIDE=1.0.0
python3 scripts/robot_preflight.py
```

预检通过表示Python依赖和音频字段符合预期，不表示实际收音、播音或动作完成。现场显式选择音频配置后不再因SDK标记0.0.0而阻止启动；接口缺字段仍停止，不修改原生SDK。环境脚本不存在不等于消息包不可用；若无法导入rclpy/aimdk_msgs，需使用设备方提供的环境入口，不能靠版本覆盖解决。

### D. 首次配置两把Key（只做一次）

在电脑仓库根目录复制 `.env.example` 为 `.env`，填写自己的 `DOUBAO_SPEECH_API_KEY` 和 `ARK_API_KEY`。两把Key用途不同；已有 `.env` 时不要重新复制模板覆盖它。电脑PowerShell上传：

```powershell
scp -O .\.env "agi@${RobotIp}:/home/agi/eldercare-x2/eldercare_x2/.env"
```

机器人PC2 SSH设置文件权限：

```bash
chmod 600 /home/agi/eldercare-x2/eldercare_x2/.env
```

Key由Agent自动读取，后续不用反复粘贴。现有环境变量优先于文件；不要把 `X2_ONLY_VOICE_CONFIRMED` 写进 `.env`。配置、Key、录音及真实反馈不提交Git或放进离线包。更多逐层探针见[完整部署指南](docs/zh-CN/reproduce-on-x2.md)。

### 每次启动自研交互与查看食堂反馈

按以下顺序连接机器人、切换模式、启动自研交互并查看反馈表。动态地址与日志编号由运行时生成。

#### 1. 电脑PowerShell：SSH登录PC2

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```

已经在PC2 SSH窗口时跳过。若掉线回到 `PS C:\...>`，先重新连接，不继续输入Linux命令。

<a id="原生交互模块切换重启与恢复"></a>

#### 2. PC2 SSH：切换only_voice

先停止旧自研Agent和诊断脚本。若本次已经完成模式设置、原生agent重启和实际行为确认，可直接跳到第5步。新开机或状态不确定时重新核对。

```bash
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'only_voice'}]}}"
```

等服务返回 `response` 再继续。手头机器可返回 `code=0/status.value=0 (UNKNOWN)`，不能单凭此响应宣称切换成功。`only_voice`用于保留自研接入需要的原生语音链路，暂停原生大模型问答；不是把整个原生agent永远关掉。

#### 3. PC2进入PC3，逐条重启原生agent

从PC2连接固定地址的PC3：

```bash
ssh agi@10.0.1.42
```

输入密码并核对SoC2横幅后，在PC3执行：

先记录当前Agent的PID及启动时间：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

只执行一次停止命令：

```bash
aima em stop-app agent
```

停止返回成功后，等待5秒再做只读核对：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
timeout 10s aima em get-app agent
printf '查询退出码：%s\n' "$?"
```

- 若已出现新PID或新的启动时间，且管理查询正常，不再执行启动命令；返回PC2验证模式、收音及实际语音。
- 仅当Agent进程未出现、管理查询正常且未报告正在启停时，才执行下面的启动命令一次。
- 若旧进程仍在、管理查询超时或报错，先停在本步骤保留输出，不重复启停或杀进程。

```bash
aima em start-app agent
```

启动返回后必须再执行：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

必须有Agent进程行才继续；若只有表头，原生Agent未保持运行，不要启动自研程序。`get-app`只显示配置时不能代替进程确认。

如果启动返回 `already running`，不要再次启动；核对报错PID的启动时间和管理状态，再验证实际功能。独立500错误不能一概当作重复启动。上述检查也不能保证不存在并发启动，最终以进程状态和现场功能为准。

确认已出现新Agent且管理查询正常后，返回PC2：

```bash
exit
```

返回PC2。不要把两条aima命令当成PC2命令；不要用 `stop-all` 或修改运控模块。

若启动返回 `500 Server Error` 或 `Process "agent" already running`，先保留输出，通过 `aima em get-app agent` 只读核查PC3应用状态，结合现场行为判断；不将报错视为启动成功，不盲目重复重启或杀进程。

#### 4. PC2：确认实际模式与音频来源

原生Agent必须运行：only_voice暂停的是原生大模型问答，不是收音进程。回到PC2后执行：

```bash
ros2 topic info /agent/process_audio_output -v
timeout 20s ros2 topic echo /agent/process_audio_output --field stream_id --qos-reliability best_effort --qos-durability volatile
```

第二条运行时说原生唤醒词和一句话。赛场实测输出为1；发布端为BEST_EFFORT、TRANSIENT_LOCAL，订阅使用BEST_EFFORT、VOLATILE。自研Agent尚未启动时订阅数0正常。话题不存在先到PC3检查Agent；有话题但没有数据再查模式/收音；输出是1时不要仅凭Agi v1.1.5而切换到麦流0。


先不启动自研Agent，用原生唤醒词问“现在几点”，确认原生大模型不再回答，并结合原生agent启动结果和已验证的收音链路核对。仅仅没有声音不能证明模式成功。

需要动作时由操作者通过原生控制方式让机器人稳定站立，并留出动作空间。程序不会自动从零力矩切换成站立。

#### 5. PC2 SSH：启动自研语音、表情和动作

```bash
cd /home/agi/eldercare-x2/eldercare_x2
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
mkdir -p logs
SESSION_ID=$(date +%Y%m%d_%H%M%S)
export X2_AUDIO_PROFILE_OVERRIDE=1.0.0
export DOUBAO_ASR_HOTWORDS='["灵犀"]'
export X2_ONLY_VOICE_CONFIRMED=1
python3 scripts/run_robot_agent.py --transport aimdk --enable-robot-audio --competition-mode --health-semantic model --llm-model doubao-seed-2-0-mini-260428 --presentation-backend aimdk --enable-robot-presentation --enable-robot-motion --vad-idle-seconds 1.5 --aimdk-streaming-asr --dining-feedback-records data/dining_feedback.jsonl --log-file "logs/autonomy_${SESSION_ID}.log" --metrics-file "logs/autonomy_${SESSION_ID}_metrics.json"
```

保持这个窗口运行，等预检通过并显示等待唤醒/会话就绪，再说“你好灵犀”，等它询问状态后回答。终端会显示ASR、模型回答、TTS及表现服务日志；声音和物理动作是否完成需现场观察。

| 参数/命令 | 用途 |
|---|---|
| 条件加载 `local_setup.bash` | 脚本存在时加载；比赛现场没有该脚本，但已预加载ROS/消息包，因此跳过此行 |
| `X2_AUDIO_PROFILE_OVERRIDE=1.0.0` | 按现场已确认的麦流1选择音频配置，只覆盖版本匹配，不修改SDK；不是SDK版本声明 |
| `X2_ONLY_VOICE_CONFIRMED=1` | 人工确认标志；不会替你切模式 |
| `--presentation-backend aimdk`与两个enable开关 | 启用真机表情及动作；模型从目录选一项或null |
| `--vad-idle-seconds 1.5` | 收音停止但缺END时的有界片段收尾 |
| `--aimdk-streaming-asr` | 收音期间开始连接和上传ASR |
| `--dining-feedback-records` | 反馈保存位置，与下面网页入口一致 |
| `mkdir -p logs`、`SESSION_ID`、两个日志参数 | 目录已存在时复用，每次运行生成独立日志与耗时文件 |

日志落在机器人项目 `logs/` 内，不是录音文件。开发测试建议保留；若只需日常演示，可从启动命令删去 `--log-file`、`--metrics-file`及各自紧随的路径，终端仍显示信息，食堂保存不受影响。

#### 6. 电脑另开PowerShell：打开食堂反馈表

不要关闭运行Agent的SSH窗口，也不要在机器人终端输入Windows路径。电脑仓库根目录执行：

```powershell
.\open_dining_dashboard.cmd
```

使用现成交付包时，在电脑的 `x2_v1_handoff` 目录执行同一条命令。网页会自动查找机器人上的ZIP部署，兼容 `eldercare-x2` 和带提交号的目录；多套部署同时存在时，在新SSH窗口选择与本次Agent相同的目录，不会自动读取隔离备份。无需修改脚本中的路径。

按提示输入当前Wi-Fi IP，并在新SSH窗口自行输入密码，连通后浏览器自动打开。默认从本地18765–18775中选择可用端口，例如 `http://127.0.0.1:18765/`；以脚本实际打印的地址为准，保留网页SSH连接窗口。

**网页只负责查看，Agent负责保存。** 对机器人说食堂意见，等复述后明确确认，Agent才写入机器人上的 `data/dining_feedback.jsonl`。不开网页、关闭网页都不影响运行中的Agent保存；以后打开网页可查看历史记录。网页的 `new` 是记录状态，不代表已实际提交给食堂工作人员。

#### 7. 测试与停止

观察语音是否完整、表情是否可见、动作是否完整收回且站立稳定。可依次测试“今天感觉不错”“今天有什么注意事项”，以及挥手、间隔至少8秒后双手比心；再完成一条食堂反馈确认并核对网页。

结束时在Agent窗口按 `Ctrl+C`，退出后执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS X2_AUDIO_PROFILE_OVERRIDE
```

它只清理当前终端的临时标志，不删除 `.env`、日志和反馈，也不恢复原生问答。关闭反馈网页的SSH窗口只结束查看服务；恢复原生问答按下一节执行。

<a id="现场部署"></a>

## 使用当前电脑部署到另一台X2（比赛现场配置）

适用于当前电脑已有本仓库、私有 `.env` 和完整交付包。以2026-12-05赛场X2 Ultra成功接入为依据，部署语音、连续对话、表情、动作及食堂反馈，不安装Docker、不修改原生SDK。现场Agi为v1.1.5，SDK文件标记0.0.0，实际音频流为1，因此显式选择1.0.0音频配置。其他机器不能仅按Agi版本推定麦流；有差异时读取实际stream_id。

### 步骤1：准备新机器人和电脑窗口

机器人开机，与电脑连接同一个Wi-Fi，记录新机器人当前PC2的Wi-Fi IP；先确认原生语音能正常回答。需要测试动作时，通过原生控制方式让机器人稳定站立，周围留出动作空间。PC3固定机内地址为 `10.0.1.42`，与PC2的Wi-Fi IP区分。

电脑打开一个Windows PowerShell窗口。在文件资源管理器找到本仓库根目录、复制目录路径，运行以下命令并粘贴该路径（目录应包含 `README.md`、`scripts` 和 `dist`）：

```powershell
$ProjectDir = (Read-Host '输入电脑上的仓库根目录').Trim().Trim('"')
Set-Location -LiteralPath $ProjectDir
if (-not (Test-Path -LiteralPath '.\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip')) { throw '未找到完整交付包，请先完成上一节构建' }
if (-not (Test-Path -LiteralPath '.\.env')) { throw '未找到私有.env，请先完成上一节Key配置' }
Get-Content .\dist\x2_v1_handoff\source-commit.txt
```

执行上面第一行后，PowerShell会暂停并显示“输入电脑上的仓库根目录：”。此时只粘贴电脑上项目文件夹的完整路径，然后按回车；不要再次粘贴整条命令，也不要输入 `cd` 或添加引号。这是电脑路径，不是机器人的 `/home/agi/...` 路径。

当前开发电脑的填写示例（只复制下面一行）：

```text
C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码
```

其他电脑或项目位置已改变时，填写实际存放 `README.md`、`scripts` 和 `dist` 的仓库根目录，不照抄示例。输入路径后，继续执行代码块中的 `Set-Location`、交付包检查、配置文件检查及版本查看命令。

确认使用的是要复现的交付版本。已有交付包无需重新构建；如需把已更新的本地源码重新打包，在仓库根目录执行 `python scripts/build_v1_handoff.py`。私有Key、旧机器人日志和真实反馈不包含在交付ZIP中。

### 步骤2：电脑PowerShell上传程序

仍在同一个PowerShell窗口，逐行执行：

```powershell
$RobotIp = (Read-Host '输入新机器人当前 Wi-Fi IP').Trim()
if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw '机器人 IP 不能为空' }
ssh "agi@${RobotIp}" 'mkdir -p /home/agi/eldercare-x2'
scp -O .\dist\x2_v1_handoff\eldercare_x2_aarch64_py310.zip "agi@${RobotIp}:/home/agi/eldercare-x2/"
```

输入新机器人提供的SSH密码，输入时不显示字符是正常的。等上传显示100%且没有报错后继续；不要把下一条命令粘到上一条命令末尾。

### 步骤3：电脑PowerShell上传配置并登录PC2

仍在同一个电脑窗口，上传现有 `.env`，然后登录新机器人：

```powershell
scp -O .\.env "agi@${RobotIp}:/home/agi/eldercare-x2/.env"
ssh -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```

进入机器人登录横幅后，核对当前是PC2（已测设备横幅为SoC1）。如果仍显示 `PS C:\...>`，不要运行后面的Linux命令；先完成SSH连接。若后续连接断开，也要先重新登录。

### 步骤4：机器人PC2解压、配置与预检

新机器人上的自研Agent若已在运行，先到其窗口按Ctrl+C停止，再执行：

```bash
cd /home/agi/eldercare-x2
chmod 600 .env
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
mv -n .env eldercare_x2/.env
cd eldercare_x2
chmod 600 .env
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
export X2_AUDIO_PROFILE_OVERRIDE=1.0.0
python3 scripts/robot_preflight.py
```

`mv -n`只在目标配置不存在时移入配置；若机器人已经有项目 `.env`，保留原配置，不覆盖。出现“依赖和音频接口预检通过”后继续。预检不表示实际声音或动作已经通过；若报错，停在这一步保留输出，不替换原生SDK、不进入PC1开发或修改运控。

### 步骤5：机器人PC2设置only_voice并进入PC3

```bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'only_voice'}]}}"
```

等看到 `response` 后，再执行：

```bash
ssh agi@10.0.1.42
```

输入PC3密码并核对横幅（已测设备为SoC2）。此时才进入PC3；两层SSH的提示符都可能是 `agi@agi`。

### 步骤6：机器人PC3逐条重启原生agent

先记录当前Agent的PID及启动时间：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

只执行一次停止命令：

```bash
aima em stop-app agent
```

停止返回成功后，等待5秒再做只读核对：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
timeout 10s aima em get-app agent
printf '查询退出码：%s\n' "$?"
```

- 若已出现新PID或新的启动时间，且管理查询正常，不再执行启动命令；返回PC2验证模式、收音及实际语音。
- 仅当Agent进程未出现、管理查询正常且未报告正在启停时，才执行下面的启动命令一次。
- 若旧进程仍在、管理查询超时或报错，先停在本步骤保留输出，不重复启停或杀进程。

```bash
aima em start-app agent
```

启动返回后必须再执行：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

必须有Agent进程行才继续；若只有表头，原生Agent未保持运行，不要启动自研程序。`get-app`只显示配置时不能代替进程确认。

如果启动返回 `already running`，不要再次启动；核对报错PID的启动时间和管理状态，再验证实际功能。独立500错误不能一概当作重复启动。上述检查也不能保证不存在并发启动，最终以进程状态和现场功能为准。

确认已出现新Agent且管理查询正常后，返回PC2：

```bash
exit
```

现在返回PC2。若出现already running、500或其他错误，停在该步骤，通过 `aima em get-app agent` 只读核查，不盲目反复重启或杀进程。不要使用stop-all。

先不启动自研程序，说原生唤醒词并问“现在几点”，结合原生agent启动结果确认原生大模型已停止回答。没有声音本身不足以证明模式成功，下一步还要实际验证自研收音与回答。only_voice保留自研接入所需的原生语音链路，不是永久停止原生agent。

### 步骤7：机器人PC2启动完整自研交互

先执行下列只读命令，运行第二条时说唤醒词和一句话；应有发布端且输出1，再启动自研程序：

```bash
ros2 topic info /agent/process_audio_output -v
timeout 20s ros2 topic echo /agent/process_audio_output --field stream_id --qos-reliability best_effort --qos-durability volatile
```

话题不存在先恢复PC3原生Agent，不更改麦流碰运气。两个enable表现开关缺一项就不能达到完整表情动作效果。

需要动作时先确认机器人稳定站立。以下命令在PC2运行，保留窗口：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
mkdir -p logs
SESSION_ID=$(date +%Y%m%d_%H%M%S)
export X2_AUDIO_PROFILE_OVERRIDE=1.0.0
export DOUBAO_ASR_HOTWORDS='["灵犀"]'
export X2_ONLY_VOICE_CONFIRMED=1
python3 scripts/run_robot_agent.py --transport aimdk --enable-robot-audio --competition-mode --health-semantic model --llm-model doubao-seed-2-0-mini-260428 --presentation-backend aimdk --enable-robot-presentation --enable-robot-motion --vad-idle-seconds 1.5 --aimdk-streaming-asr --dining-feedback-records data/dining_feedback.jsonl --log-file "logs/autonomy_${SESSION_ID}.log" --metrics-file "logs/autonomy_${SESSION_ID}_metrics.json"
```

看到会话就绪、等待唤醒后，说“你好灵犀”，等它问候后再回答状态。本次启用Mini对话、ASR、TTS、屏幕表情、预设动作与食堂反馈保存。程序不会自行把零力矩切为站立。日志写在本次新机器人项目的 `logs/`，食堂数据写在 `data/dining_feedback.jsonl`。

### 步骤8：电脑另开PowerShell打开反馈网页

不要关闭Agent窗口。另开电脑PowerShell，只需复制以下两个代码框。

**第一步：整体复制并执行下面这段命令。** 它会暂停，等待你输入仓库根目录；输入后自动检查路径、进入交付目录并打开网页工具，无需再执行其他目录切换或启动命令。

```powershell
& {
    $ProjectDir = (Read-Host '输入电脑上的仓库根目录').Trim().Trim('"')
    if ([string]::IsNullOrWhiteSpace($ProjectDir)) { throw '仓库根目录不能为空，请重新执行本段命令并填写路径' }
    $HandoffDir = Join-Path $ProjectDir 'dist\x2_v1_handoff'
    if (-not (Test-Path -LiteralPath (Join-Path $HandoffDir 'open_dining_dashboard.cmd') -PathType Leaf)) { throw '未找到网页入口，请确认填写的是仓库根目录且交付包已准备好' }
    Set-Location -LiteralPath $HandoffDir -ErrorAction Stop
    & .\open_dining_dashboard.cmd
}
```

**第二步：出现“输入电脑上的仓库根目录：”后，只粘贴下面这一行，再按回车。** 不加 `cd`，不加引号，也不要留空。第二个代码框是路径输入值，不是独立执行的PowerShell命令。

```text
C:\Users\LENOVO\Desktop\2026浙江省数智【具身智能应用实践赛道】文件\智慧养老\智慧养老_参赛源码
```

这是电脑上的仓库根目录，不是机器人路径，也不是 `dist\x2_v1_handoff` 子目录。其他电脑填写实际仓库位置。按回车后会自动继续打开网页工具。

按提示输入新机器人当前PC2的Wi-Fi IP，在新开的SSH窗口输入密码；连通后浏览器自动打开。保留网页SSH窗口。若有多套部署，选择与当前Agent一致的 `/home/agi/eldercare-x2/eldercare_x2`。实际浏览地址以启动工具输出为准。

网页只负责查看，Agent在用户明确确认后负责保存。不开网页不影响保存；网页不会替代运行中的Agent，也不表示意见已实际发送给食堂工作人员。

### 步骤9：逐项验收新机器人

| 测试 | 操作与通过标准 |
|---|---|
| 语音与健康问答 | 唤醒后说“我今天感觉不错”，确认识别内容正确、回答承接、声音完整连续 |
| 日常安排 | 问“今天有什么注意事项”，核对日常安排和提醒内容 |
| 表情 | 现场观察开心、关切等表情，不能只凭accepted日志判定可见 |
| 动作 | 测试挥手及双手比心，间隔至少8秒；实际完整执行并收回、站立稳定 |
| 食堂闭环 | 说“今天食堂的汤有点咸，希望少放一点盐”，等复述后说“确认提交”；核对JSONL新增及网页新增记录 |

当前已有的实测效果不等于这台新机器人已通过。记录本次预检、源码版本、现场语音/表情/动作结果和食堂保存结果后，再确认复现成功。

### 步骤10：停止自研Agent并恢复原生交互

在Agent窗口按Ctrl+C，程序退出后在PC2执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS X2_AUDIO_PROFILE_OVERRIDE
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等返回响应后，仍在PC2执行：

```bash
ssh agi@10.0.1.42
```

进入PC3后，先记录当前Agent的PID及启动时间：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

只执行一次停止命令：

```bash
aima em stop-app agent
```

停止返回成功后，等待5秒再做只读核对：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
timeout 10s aima em get-app agent
printf '查询退出码：%s\n' "$?"
```

- 若已出现新PID或新的启动时间，且管理查询正常，不再执行启动命令；返回PC2验证模式、收音及实际语音。
- 仅当Agent进程未出现、管理查询正常且未报告正在启停时，才执行下面的启动命令一次。
- 若旧进程仍在、管理查询超时或报错，先停在本步骤保留输出，不重复启停或杀进程。

```bash
aima em start-app agent
```

启动返回后必须再执行：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

必须有Agent进程行才继续；若只有表头，原生Agent未保持运行，不要启动自研程序。`get-app`只显示配置时不能代替进程确认。

如果启动返回 `already running`，不要再次启动；核对报错PID的启动时间和管理状态，再验证实际功能。独立500错误不能一概当作重复启动。上述检查也不能保证不存在并发启动，最终以进程状态和现场功能为准。

确认已出现新Agent且管理查询正常后，返回PC2：

```bash
exit
```

此时不启动自研Agent，说原生唤醒词并问“现在几点”，实际听到原生回答才算恢复完成。关闭网页SSH窗口只停止查看服务，不删除反馈；清理环境变量或退出SSH不会自动恢复normal。

## 恢复原生交互

先在自研Agent窗口按 `Ctrl+C`，确认停止。PC2 SSH执行：

```bash
if [ -f /home/agi/aimdk/install/local_setup.bash ]; then
    source /home/agi/aimdk/install/local_setup.bash
fi
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等返回响应，仍在PC2执行：

```bash
ssh agi@10.0.1.42
```

进入已核对的PC3后，逐条执行、每步确认成功再继续：

先记录当前Agent的PID及启动时间：

```bash
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

只执行一次停止命令：

```bash
aima em stop-app agent
```

停止返回成功后，等待5秒再做只读核对：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
timeout 10s aima em get-app agent
printf '查询退出码：%s\n' "$?"
```

- 若已出现新PID或新的启动时间，且管理查询正常，不再执行启动命令；返回PC2验证模式、收音及实际语音。
- 仅当Agent进程未出现、管理查询正常且未报告正在启停时，才执行下面的启动命令一次。
- 若旧进程仍在、管理查询超时或报错，先停在本步骤保留输出，不重复启停或杀进程。

```bash
aima em start-app agent
```

启动返回后必须再执行：

```bash
sleep 5
ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
```

必须有Agent进程行才继续；若只有表头，原生Agent未保持运行，不要启动自研程序。`get-app`只显示配置时不能代替进程确认。

如果启动返回 `already running`，不要再次启动；核对报错PID的启动时间和管理状态，再验证实际功能。独立500错误不能一概当作重复启动。上述检查也不能保证不存在并发启动，最终以进程状态和现场功能为准。

确认已出现新Agent且管理查询正常后，返回PC2：

```bash
exit
```

返回PC2后，不运行自研Agent，说原生唤醒词并问“现在几点”，实际听到原生回答才算恢复。停止脚本、清理变量或退出SSH都不会自动恢复normal。出现报错先停在该步骤排查，不将服务请求返回等同于模式生效。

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
pgrep -af 'run_robot_agent.py|feedback_dashboard.py|aimdk_.*probe.py|aimdk_asr_diagnostic.py'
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
     'run_robot_agent.py|feedback_dashboard.py|aimdk_.*probe.py|aimdk_asr_diagnostic.py'],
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

2026-12-03日志已确认原生Agent停止等待10秒后被EM强制终止，随后EM在手动启动前启动了新进程。README的四处切换/恢复流程均改为先查状态、按需启动；不修改原生守护、系统服务或SDK。启动来源及退出超时根因仍待确认，详见[本次分析](docs/zh-CN/2026-12-03-native-agent-restart-analysis.md)。

| 现象 | 先检查什么 |
|---|---|
| SDK显示0.0.0、旧环境脚本不存在 | 现场已预加载ROS消息包；使用本文条件加载和显式音频配置，不改version文件、不覆盖SDK |
| `/agent/process_audio_output` 不存在 | 检查PC3原生Agent进程；仅停止而未启动会使收音链路消失 |
| 有音频话题但无法识别 | 读取实际stream_id；本轮为1，不能从Agi版本推定为0 |
| Windows提示source、python3或Linux路径不存在 | SSH是否断开了？先重新登录PC2 |
| Python找不到 `/home/agi/scripts/...` | 是否漏了 `cd /home/agi/eldercare-x2/eldercare_x2` |
| `The passed service type is invalid` | 在PC2重新source AimDK，再核对接口 |
| aima列表里没有agent | 是否在PC2执行？手头机器原生agent在PC3 |
| `already running / 500` | 已确认过旧Agent退出后EM先启动新Agent、随后手动启动重复的情况；查PID/启动时间、管理状态及实际功能，不重复启停。[日志分析](docs/zh-CN/2026-12-03-native-agent-restart-analysis.md) |
| 没表情或动作 | 是否开启对应参数？检查表现回执、冷却、控制权、站立；accepted不等于已完成 |
| 网页启动报Bash的compile语法错误 | 旧版网页工具在PowerShell 5.1传递引号时出错；电脑端更新 `scripts/open_dining_dashboard.ps1`，无需重传机器人程序或清空反馈。修正见2026-12-03的CHANGELOG |
| 网页打不开 | 是否在电脑运行入口、完成密码输入并保留SSH窗口？使用脚本打印的本地URL |
| 网页没有新记录 | Agent是否运行、意见是否明确确认、Agent与网页是否读取同一JSONL路径 |

## 演示视频

2026-11-19现场演示，分别记录电脑屏幕操作与机器人实机。点击预览图或下方链接进入视频文件页面播放；如果浏览器未显示播放器，可使用文件页面的下载入口观看。两段视频分别展示现场过程，不作为全部功能或全部动作验收证明。

| 电脑屏幕录制（约4分45秒） | 机器人实机（约2分51秒） |
|---|---|
| [![电脑屏幕演示预览](docs/media/x2-desktop-preview.jpg)](docs/media/x2-desktop-demo.mp4) | [![机器人实机演示预览](docs/media/x2-robot-preview.jpg)](docs/media/x2-robot-demo.mp4) |
| [播放／下载电脑屏幕视频](docs/media/x2-desktop-demo.mp4) | [播放／下载机器人实机视频](docs/media/x2-robot-demo.mp4) |

电脑录屏为适合仓库分发的H.264压缩副本，保留原分辨率、完整时长和声音；实机视频保留原文件。开发电脑上的两份原视频没有修改。视频仅用于项目展示，不包含在机器人运行所需的离线部署包中。


## 容器镜像交付

**以下为历史镜像交付记录，不包含2026-12-05现场适配与本次退出修正。当前已验证的是ZIP现场部署，旧镜像不会随Git更新自动改变。**

当前全部应用运行代码已纳入ARM64镜像构建，完整入口覆盖语音、表情、动作与食堂反馈。后续运行源码或依赖更新自动构建新镜像，并以Git提交号标记、校验源码一致性；旧镜像不会自行包含未来优化。Actions提供可复制导入的镜像及启动交付包，成功发布的GHCR镜像支持提交号回滚。

在官方允许的PC2容器环境中，交付目录运行 `bash run.sh load`、`bash run.sh preflight`；确认only_voice和稳定站立后运行 `X2_ONLY_VOICE_CONFIRMED=1 bash run.sh full-agent`。电脑查看网页使用 `open_container_feedback.cmd`，与ZIP部署的入口分开。Key、SDK/固件及DDS配置仍由目标设备提供。

2026-11-20完整ARM64镜像已构建并发布，234项云端离线回归及源码摘要校验通过，离线交付附件已生成。[本次镜像、digest与下载记录](docs/zh-CN/2026-11-20-full-container-build.md)。

**容器真机验收尚未完成，当前不要替换已验证的ZIP部署。** 官方路径使用Podman，适用范围与机载版本需要核对。[镜像交付和验证步骤](docs/zh-CN/docker-reproduction.md)、[随包操作指南](docker/CONTAINER-QUICKSTART.md)。

2026-11-20本机只读核对：PC2没有Podman，Docker客户端存在但系统服务被masked，不能直接导入运行。需设备方确认并提供获准容器环境；不自行解除禁用或重启当前运行的containerd。[查询结果及本地交付位置](docs/zh-CN/2026-11-20-full-container-build.md#本机交付与pc2只读核对)。

官方版本说明：v1.0.0的文件系统隔离沙盒暂不支持Docker；v1.1.0新增Podman容器开发，v1.2.0起要求容器内开发。当前机器如要使用镜像，需要设备方确认配套系统/固件及SDK环境，不能只换SDK或解除服务禁用。[官方更新记录](https://x2-aimdk.agibot.com/zh-cn/latest/changelog.html)。

## 代码与开发文档

| 主题 | 入口 |
|---|---|
| 首次部署、接口探针与兼容性 | [复现指南（v0.3.0语音基线）](docs/zh-CN/reproduce-on-x2.md)、[现场部署选择](docs/zh-CN/onsite-deployment.md)；当前完整联动按本README |
| 29项动作及表情 | [自主表现目录](docs/zh-CN/autonomous-presentation.md)、[11月19日联调](docs/zh-CN/2026-11-19-presentation-integration.md) |
| 食堂意见与网页 | [食堂反馈步骤](docs/zh-CN/stage4-dining-feedback.md) |
| PC2自研文件与磁盘占用 | [已核对的项目文件清单](docs/zh-CN/2026-11-20-pc2-project-inventory.md)，仅盘点自研目录，不修改原生代码 |
| 语音对照与历史问题 | [语音验收](docs/zh-CN/voice-dialogue-acceptance.md)、[ASR诊断](docs/zh-CN/2026-11-18-x2-asr-diagnosis.md)、[播音与保存路径](docs/zh-CN/2026-11-18-playback-and-feedback-path.md) |
| 模型比较与版本 | [四模型记录](docs/zh-CN/model-evaluation/2026-11-08/赛事评分对比.md)、[版本管理](docs/zh-CN/version-management.md)、[CHANGELOG](CHANGELOG.md) |
| Docker候选 | [构建记录](docs/zh-CN/2026-11-18-container-build.md)、[容器复现](docs/zh-CN/docker-reproduction.md)，尚未真机验收 |
| 主要代码 | `x2_agent/agent.py` 会话；`model_dialogue.py` 模型规划；`aimdk_*` 真机音频；`presentation.py` 表情动作；`dining_feedback.py` 保存；`scripts/run_robot_agent.py` 启动 |

仿真回归：准备Unity便携模拟器及依赖、私有 `.env` 后，在电脑仓库根目录执行 `python agent.py --competition-mode --health-semantic model`，详见[中文开发指南](docs/zh-CN/README.md)。本README的真机入口使用AimDK，不使用Unity连接。

`.gitignore` 排除私有配置、运行日志、录音、真实JSONL和生成ZIP。药品资料与提醒为演示配置，不能代替个人医嘱或真实预约。开源来源见[开源引用说明](开源引用说明.md)。
