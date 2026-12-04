# 灵犀 X2：复制命令部署与食堂反馈操作指南

本指南根据 2026-12-04 X2 Ultra 实际部署流程整理，公开版不包含该机器的内网地址、电脑个人路径或密钥。最终成果是：对机器人说食堂意见 → 机器人复述 → 用户确认 → 保存到 JSONL → 电脑网页反馈表显示新增记录。

已验证：AimDK v1.0.0-ga424add、Ubuntu 22.04.5、aarch64、Python 3.10.12；固定源码提交 `bf4c9d9c2f5163f673bea0f5c62925718e20c15e`。本指南不是将当前 main 重新打包后的验收证明。

## 先选路线

- **机器人已经部署完成：直接从第一部分开始，并统一使用实际部署目录。** 不重复上传、解压或填写 Key。
- 项目目录或配置已丢失：先完成第二部分，再回到第一部分。
- 其他电脑或机器人：替换 IP、电脑文件路径并核对设备兼容性；不能将这台机器的验收结果直接用于其他设备。

只复制代码框中的命令，不复制 `PS C:\...>`、`agi@agi:...$` 等提示符。每个代码框执行完成后再进行下一步。密码输入不显示字符是正常现象。

| 窗口 | 执行位置与识别 | 用途 |
|---|---|---|
| A | 电脑 PowerShell 登录 PC2 后，横幅 SoC1 | 运行自研 Agent，使用期间保持打开 |
| A 内层 | 从 PC2 SSH 到 PC3，横幅 SoC2 | 核对和重启原生 agent；完成后 exit 返回 PC2 |
| B | 电脑另开 PowerShell，提示符 PS | 网页服务与 SSH 转发，查看期间保持打开 |

两台机载电脑可能都显示 `agi@agi`，用登录横幅判断。本文新部署统一使用仓库 README 已公开的示例目录 `/home/agi/eldercare-x2/eldercare_x2`。已有部署可以使用其他目录，但 Agent 与网页必须指向同一项目。Wi-Fi IP 与 PC3 机内地址均在执行时输入，以设备信息页和设备方提供的信息为准。

## 第一部分：已部署后的日常启动

### 1. 电脑窗口 A：登录 PC2

作用：进入运行自研程序的 SoC1；保活参数帮助减少空闲断线。

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw 'IP 不能为空' }
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```

首次连接先核对机器人主机公钥，核对后接受。IP 改变时仍须核对同一台机器的身份，不关闭主机身份检查。

预期：显示 SoC1 横幅和机器人提示符。若仍为 `PS C:\...>`，后面的 Linux 命令不能执行。

### 2. PC2：进入项目、加载环境、检查进程

```bash
if [ -z "${X2_PROJECT:-}" ]; then
  read -rp '输入机器人项目完整路径（包含 eldercare_x2）：' X2_PROJECT
fi
cd "$X2_PROJECT" || return
source /home/agi/aimdk/install/local_setup.bash
pgrep -af '[r]un_robot_agent.py|[x]2_agent|[p]ython3 agent.py'
```

作用：设置工作目录、加载 AimDK，并避免重复启动。若已有部署位于其他目录，先在本机运行 `find /home/agi -maxdepth 4 -name bundle_manifest.json -print` 定位；日常启动和网页步骤会提示输入实际项目目录，填写该清单所在目录；不要为匹配示例而重复部署。预期进程查询无输出。若已有自研 Agent，使用原窗口；需要重新启动时，先在原窗口 Ctrl+C，确认停止后再继续。

### 3. PC2：设置 only_voice

本次开机已完成模式设置、PC3 重启和实际验证，且之后没有重启或恢复 normal 时，可以跳到第 6 步。新开机或状态不确定时按顺序完成本步骤至第 5 步。

```bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'only_voice'}]}}"
```

作用：暂停原生大模型问答，同时保留二开收音链路。等待 response；本次返回 code=0、status.value=0。服务响应不等于实际模式已经验证。

### 4. 从 PC2 进入 PC3，核对原生 agent

```bash
read -rp '输入设备方提供的 PC3 机内 IP：' PC3_IP
ssh "agi@${PC3_IP}"
```

输入密码，确认横幅 SoC2。以下命令才是在 PC3 执行。

先记录进程和启动时间：

```bash
ps -eo pid,ppid,lstart,etime,args | grep '[a]ima-agent-app'
```

只停止一次，等结果返回：

```bash
aima em stop-app agent
```

停止成功后，等待并检查：

```bash
sleep 5
pgrep -af '[a]ima-agent-app'
ps -eo pid,ppid,lstart,etime,args | grep '[a]ima-agent-app'
timeout 10s aima em get-app agent
printf '管理查询退出码：%s\n' "$?"
```

作用：本机曾在停止后约 2 秒出现新进程，随后手动启动报 already running。先核对能避免盲目重复启停。

- 新进程已出现、启动时间已更新且管理查询正常：不要再 start，继续返回 PC2。
- 进程未出现，管理查询正常且未报告正在启停：只执行一次下面的 start。
- 旧进程仍在、管理查询超时或报错：停在这里保留输出，不继续粘贴后续命令，不杀进程。

仅在上述需要启动的分支执行：

```bash
aima em start-app agent
```

若返回 already running，按上面的查询核对 PID、启动时间与管理状态，不反复 start；其他 500 错误不能都当作自动拉起。

确认状态后返回 PC2：

```bash
exit
```

预期回到项目目录提示符。不要再次 exit 退出整个 PC2 连接。

### 5. PC2：确认模式与收音

先不启动自研 Agent，运行：

```bash
python3 -u scripts/aimdk_mic_probe.py --duration 60
```

作用：验证原生大模型暂停后，麦克风仍能向自研接口供音频。

现场用原生唤醒词唤醒，问“现在几点”。通过标准：原生不回答时间，同时探针收到完整非空 PCM，统计 complete>0。仅没声音不能证明模式正常。等探针结束再启动 Agent。

需要肢体动作时，先通过原生控制方式使机器人稳定站立，并留出手臂活动空间。程序不会自动切换站姿。

### 6. PC2：启动自研 Agent，保持窗口 A 打开

```bash
if [ -z "${X2_PROJECT:-}" ]; then
  read -rp '输入机器人项目完整路径（包含 eldercare_x2）：' X2_PROJECT
fi
cd "$X2_PROJECT" || return
source /home/agi/aimdk/install/local_setup.bash
mkdir -p logs
SESSION_ID=$(date +%Y%m%d_%H%M%S)
export DOUBAO_ASR_HOTWORDS='["灵犀"]'
export X2_ONLY_VOICE_CONFIRMED=1
python3 -u scripts/run_robot_agent.py \
  --transport aimdk \
  --enable-robot-audio \
  --competition-mode \
  --health-semantic model \
  --llm-model doubao-seed-2-0-mini-260428 \
  --presentation-backend aimdk \
  --enable-robot-presentation \
  --enable-robot-motion \
  --vad-idle-seconds 1.5 \
  --aimdk-streaming-asr \
  --dining-feedback-records data/dining_feedback.jsonl \
  --log-file "logs/session_${SESSION_ID}.log" \
  --metrics-file "logs/session_${SESSION_ID}_metrics.json"
```

作用：运行收音、ASR、Mini 对话、TTS、表情、动作及食堂反馈保存。日志按时间独立保存；`X2_ONLY_VOICE_CONFIRMED` 是人工确认标志，本身不会切换模式。

预期出现“会话就绪”“等待语音唤醒”。程序持续运行、不返回提示符是正常的。**不要按 Ctrl+C，不要关闭这个窗口，也不要在它里面输入网页命令。** 若仅需语音与表情，可在启动前删除 `--enable-robot-motion` 那一行。

### 7. 电脑窗口 B：启动食堂反馈网页

另外打开电脑 PowerShell，整段复制。该窗口的变量不会从窗口 A 继承，所以重新输入 IP。

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
if ([string]::IsNullOrWhiteSpace($RobotIp)) { throw 'IP 不能为空' }
$RemoteProject = (Read-Host '输入与 Agent 相同的机器人项目完整路径').Trim()
if ($RemoteProject -notmatch '^/[A-Za-z0-9_./-]+
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

作用：同一个 SSH 同时启动网页和转发端口，读取与 Agent 完全相同的记录文件。输入密码后应显示“本地反馈表”。保持窗口 B 打开。

在电脑浏览器打开：**http://127.0.0.1:18767/** 。必须是 HTTP；不是机器人 IP，也不是旧的 18765/18766 地址。

### 8. 对机器人讲话，确认后刷新表格

以下是现场讲话，不是终端命令。每句话等机器人说完后再继续：

1. “你好灵犀。”
2. 等它开场后说：“这是一条测试反馈：今天食堂的青菜太咸，希望少放盐。”
3. 等它复述并问是否记入反馈表，再说：“确认保存。”
4. 听到保存答复后，刷新窗口 B 对应的网页。

最终通过标准：本次时间新增一条记录，类别为口味意见，对象青菜，问题太咸，期望少放盐（允许同义措辞）。不能用旧记录代替本轮结果，也不能只凭机器人说“已保存”认定成功。

2026-12-04 本轮实测：19:59:48 日志显示“食堂记录写入完成”，随后用户截图确认网页出现青菜、太咸、少放点盐的记录。语音、表情、挥手和比心也已现场确认。本轮没有验证全部动作、长时间运行或开机自启动。

表格状态 new 表示本地记录状态，不表示意见已发送给食堂工作人员。网页只查看，Agent 才负责保存；查看历史记录不要求 Agent 运行。

## 第二部分：首次或丢失项目后重新部署

已经完成部署时跳过本部分。下面使用现成的固定版本离线包，不需要机器人 pip 安装、Docker 或重新下载资源。

### 1. 电脑准备本地密钥文件（已有 robot.env 时跳过）

在电脑 PowerShell 执行。这里只在电脑用户 Documents 下保存，不放入 Git 仓库。若该目录由云盘同步，文件也可能同步。文件是私密明文配置，请妥善保管。

```powershell
& {
    $privateDir = Join-Path $env:USERPROFILE 'Documents\LingXi-private'
    $keyPath = Join-Path $privateDir 'robot.env'
    if (Test-Path -LiteralPath $keyPath) { throw '文件已存在，保留原 Key，不重复配置' }
    New-Item -ItemType Directory -Path $privateDir -Force | Out-Null
    $lines = @()
    try {
        foreach ($name in @('DOUBAO_SPEECH_API_KEY', 'ARK_API_KEY')) {
            $secret = Read-Host "输入 $name" -AsSecureString
            $buffer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
            try {
                $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($buffer).Trim()
                if ([string]::IsNullOrWhiteSpace($value) -or $value.Contains("`n") -or $value.Contains("`r")) { throw 'Key 不能为空或包含换行' }
                $lines += "$name=$value"
            } finally {
                [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($buffer)
                $secret.Dispose()
                $value = $null
            }
        }
        [IO.File]::WriteAllLines($keyPath, [string[]]$lines, [Text.UTF8Encoding]::new($false))
        Write-Host "保存成功：$keyPath"
    } finally {
        $lines = $null
    }
}
```

作用：隐藏输入语音 Key 和方舟 Key，保存为 UTF-8 无 BOM 配置。不要将真实 Key 直接写在命令、聊天或截图里。官网 Key 可见或已自行备份时复用；Key 不可恢复时再按官网流程更换。

### 2. 电脑：选择已有包与已有 Key 文件

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
$Delivery = (Read-Host '粘贴包含 ZIP 和 SHA256SUMS 的交付文件夹完整路径').Trim().Trim('"')
$KeyFile = (Read-Host '粘贴电脑上 robot.env 的完整路径').Trim().Trim('"')
$ZipFile = Join-Path $Delivery 'eldercare_x2_aarch64_py310.zip'
if (-not (Test-Path -LiteralPath $ZipFile -PathType Leaf)) { throw '找不到部署 ZIP' }
if (-not (Test-Path -LiteralPath $KeyFile -PathType Leaf)) { throw '找不到密钥文件' }
Get-Content -LiteralPath (Join-Path $Delivery 'source-commit.txt')
Get-FileHash -LiteralPath $ZipFile -Algorithm SHA256
```

作用：复用电脑资源并核对版本。此指南对应包的 SHA256 应为：

```text
17ac03372bd70d8d23d52be1cbaaea7226ec2a4171c09145072ec20100bd088d
```

source_revision 应为 bf4c9d9c2f5163f673bea0f5c62925718e20c15e，source_dirty=False。若包版本不同，不照搬此摘要认定通过，也不将它覆盖到本版本目录。

### 3. 电脑：确认机器人目录是否已有部署

```powershell
ssh "agi@${RobotIp}" 'ls -ld /home/agi/eldercare-x2/eldercare_x2'
```

作用：防止覆盖现有代码、私有配置和数据。若目录已存在，先检查已有部署；不要执行下面的重新解压。确需更新时先停 Agent 并备份配置及 data，不在运行时覆盖。

仅目录不存在的首次部署，逐行执行：

```powershell
ssh "agi@${RobotIp}" 'mkdir -p /home/agi/eldercare-x2'
scp -O "$ZipFile" "agi@${RobotIp}:/home/agi/eldercare-x2/"
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```


### 4. PC2：校验、解压和预检

先校验：

```bash
cd /home/agi/eldercare-x2
sha256sum eldercare_x2_aarch64_py310.zip
python3 -m zipfile -t eldercare_x2_aarch64_py310.zip
```

摘要须与上述固定包一致，ZIP 显示 Done testing。通过后再执行：

```bash
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
cd eldercare_x2
python3 -c 'import json; m=json.load(open("bundle_manifest.json")); print("source_revision =",m.get("source_revision")); print("source_dirty =",m.get("source_dirty"))'
source /home/agi/aimdk/install/local_setup.bash
python3 scripts/robot_preflight.py
```

作用：解压源码和离线依赖、核对打包版本、检查 SDK 与消息接口。预期版本匹配且“依赖和版本预检通过”。新 SSH 窗口必须重新 source。

### 5. 电脑 PowerShell：上传已有密钥配置

回到保留 $RobotIp、$KeyFile 的电脑窗口；新窗口需要重新输入这两个变量。不要在机器人终端执行 Windows 命令。

先确认机器人上没有现有 .env：

```powershell
ssh "agi@${RobotIp}" 'if test -f /home/agi/eldercare-x2/eldercare_x2/.env; then echo CONFIG_EXISTS_KEEP_IT; else echo CONFIG_MISSING; fi'
```

仅当显示 CONFIG_MISSING 时上传：

```powershell
scp -O "$KeyFile" "agi@${RobotIp}:/home/agi/eldercare-x2/eldercare_x2/.env"
```

作用：为机器人提供私有配置，电脑原文件保留。显示 100% 后，在 PC2 执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
chmod 600 .env
python3 - <<'PY'
import os
from x2_agent.config import load_env
load_env()
for key in ('DOUBAO_SPEECH_API_KEY', 'ARK_API_KEY'):
    print(key + ': ' + ('已配置' if os.environ.get(key) else '缺失'))
PY
```

预期两项已配置；不会打印 Key。然后回到第一部分第 2 步，完成模式、启动、语音确认和网页展示。

## 第三部分：本次遇到的问题及直接处理

| 现象 | 原因或判断 | 处理 |
|---|---|---|
| mkdir/chmod 没有输出 | 成功时通常静默 | 看是否有报错，不因静默重复部署 |
| 显示 PS 而不是机器人提示符 | 当前在电脑端，可能 SSH 已断开 | 按第一部分第 1 步重新登录 |
| 机器人不回答，日志最后是 Agent 已停止或 ^C | 自研程序未运行，only_voice 又暂停了原生问答 | 按第一部分第 6 步启动并保持运行 |
| ASR 把灵犀识别错 | 查看实际识别文字 | 清楚重说“你好灵犀”，等开场后再说意见 |
| 收音缺 END，但出现 idle_timeout 后继续回答 | 已使用 1.5 秒空闲收尾 | 本轮日志可继续核对；不要把它当作探针完整片段通过 |
| 3102 empty asr result | 音频没有得到识别文字 | 判断是否确实讲话；反复漏识别有效讲话才进一步排查 |
| 表情回执 accepted | 指令被接受 | 仍需现场看到表情；优先级冲突后 deferred 重试可能成功 |
| 网页 favicon.ico 404 | 缺少网页图标 | 不影响表格，主页 GET / 200 才是页面成功 |
| 网页没有新增记录 | 可能没确认、Agent 已停或读错文件 | 核对“食堂记录写入完成”和双方相同 JSONL 路径 |

### 网页端口占用、ERR_EMPTY_RESPONSE

端口被占用不等于旧服务健康，不要反复启动同一端口，也不要只改浏览器地址。

先在原网页窗口 Ctrl+C 结束该次连接。电脑 PowerShell 重新执行以下完整命令，改用 18768 同时启动服务和转发（只运行一次）：

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
$RemoteProject = (Read-Host '输入与 Agent 相同的机器人项目完整路径').Trim()
if ($RemoteProject -notmatch '^/[A-Za-z0-9_./-]+
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

看到服务启动后访问 **http://127.0.0.1:18768/**。若仍报错，保留完整输出，不再连续改端口碰运气。旧的健康网页窗口仍在运行时，直接使用那个窗口即可。

## 第四部分：停止与恢复原生问答

只想暂停自研程序：在窗口 A 按 Ctrl+C，等“Agent 已停止”和提示符。网页窗口 Ctrl+C 只结束网页，不会停止另一个窗口的 Agent。已保存记录不会被删除。

需要恢复机器人原生问答时，在自研 Agent 停止后，于 PC2 执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS
source /home/agi/aimdk/install/local_setup.bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等待 response，再执行第一部分第 4 步的 PC3 登录、单次停止、只读核对、按需启动和 exit 返回流程。此时不运行自研 Agent，现场用原生唤醒词问“现在几点”，听到原生回答才表示恢复完成。退出 SSH 或 unset 不会自动恢复 normal。Ctrl+C 不等同于机器人急停。

## 后续使用要点

日常只需第一部分；Key 自动读取，无需每次上传。IP 改变时输入当前 IP，PC3 内部地址仍按本机已核对值使用。重开 SSH 要重新加载环境；网页和 Agent 需要各自独立的运行窗口。本文是前台启动流程，不包含开机自启动或断线后持续运行配置。

不要上传 `.env`、`robot.env`、真实反馈 JSONL、日志或密钥截图到公开仓库。指南仅包含命令与本轮验收结论，没有真实 Key。

参考：[仓库主说明](../../README.md)、[食堂反馈原始说明](stage4-dining-feedback.md)。旧文档的纯语音参数与本轮完整表情动作参数用途不同；本文统一使用本次固定部署目录。) { throw '项目路径应为绝对 Linux 路径，不含空格' }
$WebPort = 18767
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

作用：同一个 SSH 同时启动网页和转发端口，读取与 Agent 完全相同的记录文件。输入密码后应显示“本地反馈表”。保持窗口 B 打开。

在电脑浏览器打开：**http://127.0.0.1:18767/** 。必须是 HTTP；不是机器人 IP，也不是旧的 18765/18766 地址。

### 8. 对机器人讲话，确认后刷新表格

以下是现场讲话，不是终端命令。每句话等机器人说完后再继续：

1. “你好灵犀。”
2. 等它开场后说：“这是一条测试反馈：今天食堂的青菜太咸，希望少放盐。”
3. 等它复述并问是否记入反馈表，再说：“确认保存。”
4. 听到保存答复后，刷新窗口 B 对应的网页。

最终通过标准：本次时间新增一条记录，类别为口味意见，对象青菜，问题太咸，期望少放盐（允许同义措辞）。不能用旧记录代替本轮结果，也不能只凭机器人说“已保存”认定成功。

2026-12-04 本轮实测：19:59:48 日志显示“食堂记录写入完成”，随后用户截图确认网页出现青菜、太咸、少放点盐的记录。语音、表情、挥手和比心也已现场确认。本轮没有验证全部动作、长时间运行或开机自启动。

表格状态 new 表示本地记录状态，不表示意见已发送给食堂工作人员。网页只查看，Agent 才负责保存；查看历史记录不要求 Agent 运行。

## 第二部分：首次或丢失项目后重新部署

已经完成部署时跳过本部分。下面使用现成的固定版本离线包，不需要机器人 pip 安装、Docker 或重新下载资源。

### 1. 电脑准备本地密钥文件（已有 robot.env 时跳过）

在电脑 PowerShell 执行。这里只在电脑用户 Documents 下保存，不放入 Git 仓库。若该目录由云盘同步，文件也可能同步。文件是私密明文配置，请妥善保管。

```powershell
& {
    $privateDir = Join-Path $env:USERPROFILE 'Documents\LingXi-private'
    $keyPath = Join-Path $privateDir 'robot.env'
    if (Test-Path -LiteralPath $keyPath) { throw '文件已存在，保留原 Key，不重复配置' }
    New-Item -ItemType Directory -Path $privateDir -Force | Out-Null
    $lines = @()
    try {
        foreach ($name in @('DOUBAO_SPEECH_API_KEY', 'ARK_API_KEY')) {
            $secret = Read-Host "输入 $name" -AsSecureString
            $buffer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
            try {
                $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($buffer).Trim()
                if ([string]::IsNullOrWhiteSpace($value) -or $value.Contains("`n") -or $value.Contains("`r")) { throw 'Key 不能为空或包含换行' }
                $lines += "$name=$value"
            } finally {
                [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($buffer)
                $secret.Dispose()
                $value = $null
            }
        }
        [IO.File]::WriteAllLines($keyPath, [string[]]$lines, [Text.UTF8Encoding]::new($false))
        Write-Host "保存成功：$keyPath"
    } finally {
        $lines = $null
    }
}
```

作用：隐藏输入语音 Key 和方舟 Key，保存为 UTF-8 无 BOM 配置。不要将真实 Key 直接写在命令、聊天或截图里。官网 Key 可见或已自行备份时复用；Key 不可恢复时再按官网流程更换。

### 2. 电脑：选择已有包与已有 Key 文件

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
$Delivery = (Read-Host '粘贴包含 ZIP 和 SHA256SUMS 的交付文件夹完整路径').Trim().Trim('"')
$KeyFile = (Read-Host '粘贴电脑上 robot.env 的完整路径').Trim().Trim('"')
$ZipFile = Join-Path $Delivery 'eldercare_x2_aarch64_py310.zip'
if (-not (Test-Path -LiteralPath $ZipFile -PathType Leaf)) { throw '找不到部署 ZIP' }
if (-not (Test-Path -LiteralPath $KeyFile -PathType Leaf)) { throw '找不到密钥文件' }
Get-Content -LiteralPath (Join-Path $Delivery 'source-commit.txt')
Get-FileHash -LiteralPath $ZipFile -Algorithm SHA256
```

作用：复用电脑资源并核对版本。此指南对应包的 SHA256 应为：

```text
17ac03372bd70d8d23d52be1cbaaea7226ec2a4171c09145072ec20100bd088d
```

source_revision 应为 bf4c9d9c2f5163f673bea0f5c62925718e20c15e，source_dirty=False。若包版本不同，不照搬此摘要认定通过，也不将它覆盖到本版本目录。

### 3. 电脑：确认机器人目录是否已有部署

```powershell
ssh "agi@${RobotIp}" 'ls -ld /home/agi/eldercare-x2/eldercare_x2'
```

作用：防止覆盖现有代码、私有配置和数据。若目录已存在，先检查已有部署；不要执行下面的重新解压。确需更新时先停 Agent 并备份配置及 data，不在运行时覆盖。

仅目录不存在的首次部署，逐行执行：

```powershell
ssh "agi@${RobotIp}" 'mkdir -p /home/agi/eldercare-x2'
scp -O "$ZipFile" "agi@${RobotIp}:/home/agi/eldercare-x2/"
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```


### 4. PC2：校验、解压和预检

先校验：

```bash
cd /home/agi/eldercare-x2
sha256sum eldercare_x2_aarch64_py310.zip
python3 -m zipfile -t eldercare_x2_aarch64_py310.zip
```

摘要须与上述固定包一致，ZIP 显示 Done testing。通过后再执行：

```bash
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
cd eldercare_x2
python3 -c 'import json; m=json.load(open("bundle_manifest.json")); print("source_revision =",m.get("source_revision")); print("source_dirty =",m.get("source_dirty"))'
source /home/agi/aimdk/install/local_setup.bash
python3 scripts/robot_preflight.py
```

作用：解压源码和离线依赖、核对打包版本、检查 SDK 与消息接口。预期版本匹配且“依赖和版本预检通过”。新 SSH 窗口必须重新 source。

### 5. 电脑 PowerShell：上传已有密钥配置

回到保留 $RobotIp、$KeyFile 的电脑窗口；新窗口需要重新输入这两个变量。不要在机器人终端执行 Windows 命令。

先确认机器人上没有现有 .env：

```powershell
ssh "agi@${RobotIp}" 'if test -f /home/agi/eldercare-x2/eldercare_x2/.env; then echo CONFIG_EXISTS_KEEP_IT; else echo CONFIG_MISSING; fi'
```

仅当显示 CONFIG_MISSING 时上传：

```powershell
scp -O "$KeyFile" "agi@${RobotIp}:/home/agi/eldercare-x2/eldercare_x2/.env"
```

作用：为机器人提供私有配置，电脑原文件保留。显示 100% 后，在 PC2 执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
chmod 600 .env
python3 - <<'PY'
import os
from x2_agent.config import load_env
load_env()
for key in ('DOUBAO_SPEECH_API_KEY', 'ARK_API_KEY'):
    print(key + ': ' + ('已配置' if os.environ.get(key) else '缺失'))
PY
```

预期两项已配置；不会打印 Key。然后回到第一部分第 2 步，完成模式、启动、语音确认和网页展示。

## 第三部分：本次遇到的问题及直接处理

| 现象 | 原因或判断 | 处理 |
|---|---|---|
| mkdir/chmod 没有输出 | 成功时通常静默 | 看是否有报错，不因静默重复部署 |
| 显示 PS 而不是机器人提示符 | 当前在电脑端，可能 SSH 已断开 | 按第一部分第 1 步重新登录 |
| 机器人不回答，日志最后是 Agent 已停止或 ^C | 自研程序未运行，only_voice 又暂停了原生问答 | 按第一部分第 6 步启动并保持运行 |
| ASR 把灵犀识别错 | 查看实际识别文字 | 清楚重说“你好灵犀”，等开场后再说意见 |
| 收音缺 END，但出现 idle_timeout 后继续回答 | 已使用 1.5 秒空闲收尾 | 本轮日志可继续核对；不要把它当作探针完整片段通过 |
| 3102 empty asr result | 音频没有得到识别文字 | 判断是否确实讲话；反复漏识别有效讲话才进一步排查 |
| 表情回执 accepted | 指令被接受 | 仍需现场看到表情；优先级冲突后 deferred 重试可能成功 |
| 网页 favicon.ico 404 | 缺少网页图标 | 不影响表格，主页 GET / 200 才是页面成功 |
| 网页没有新增记录 | 可能没确认、Agent 已停或读错文件 | 核对“食堂记录写入完成”和双方相同 JSONL 路径 |

### 网页端口占用、ERR_EMPTY_RESPONSE

端口被占用不等于旧服务健康，不要反复启动同一端口，也不要只改浏览器地址。

先在原网页窗口 Ctrl+C 结束该次连接。电脑 PowerShell 重新执行以下完整命令，改用 18768 同时启动服务和转发（只运行一次）：

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
$WebPort = 18768
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

看到服务启动后访问 **http://127.0.0.1:18768/**。若仍报错，保留完整输出，不再连续改端口碰运气。旧的健康网页窗口仍在运行时，直接使用那个窗口即可。

## 第四部分：停止与恢复原生问答

只想暂停自研程序：在窗口 A 按 Ctrl+C，等“Agent 已停止”和提示符。网页窗口 Ctrl+C 只结束网页，不会停止另一个窗口的 Agent。已保存记录不会被删除。

需要恢复机器人原生问答时，在自研 Agent 停止后，于 PC2 执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS
source /home/agi/aimdk/install/local_setup.bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等待 response，再执行第一部分第 4 步的 PC3 登录、单次停止、只读核对、按需启动和 exit 返回流程。此时不运行自研 Agent，现场用原生唤醒词问“现在几点”，听到原生回答才表示恢复完成。退出 SSH 或 unset 不会自动恢复 normal。Ctrl+C 不等同于机器人急停。

## 后续使用要点

日常只需第一部分；Key 自动读取，无需每次上传。IP 改变时输入当前 IP，PC3 内部地址仍按本机已核对值使用。重开 SSH 要重新加载环境；网页和 Agent 需要各自独立的运行窗口。本文是前台启动流程，不包含开机自启动或断线后持续运行配置。

不要上传 `.env`、`robot.env`、真实反馈 JSONL、日志或密钥截图到公开仓库。指南仅包含命令与本轮验收结论，没有真实 Key。

参考：[仓库主说明](../../README.md)、[食堂反馈原始说明](stage4-dining-feedback.md)。旧文档的纯语音参数与本轮完整表情动作参数用途不同；本文统一使用本次固定部署目录。) { throw '项目路径应为绝对 Linux 路径，不含空格' }
$WebPort = 18768
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

看到服务启动后访问 **http://127.0.0.1:18768/**。若仍报错，保留完整输出，不再连续改端口碰运气。旧的健康网页窗口仍在运行时，直接使用那个窗口即可。

## 第四部分：停止与恢复原生问答

只想暂停自研程序：在窗口 A 按 Ctrl+C，等“Agent 已停止”和提示符。网页窗口 Ctrl+C 只结束网页，不会停止另一个窗口的 Agent。已保存记录不会被删除。

需要恢复机器人原生问答时，在自研 Agent 停止后，于 PC2 执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS
source /home/agi/aimdk/install/local_setup.bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等待 response，再执行第一部分第 4 步的 PC3 登录、单次停止、只读核对、按需启动和 exit 返回流程。此时不运行自研 Agent，现场用原生唤醒词问“现在几点”，听到原生回答才表示恢复完成。退出 SSH 或 unset 不会自动恢复 normal。Ctrl+C 不等同于机器人急停。

## 后续使用要点

日常只需第一部分；Key 自动读取，无需每次上传。IP 改变时输入当前 IP，PC3 内部地址仍按本机已核对值使用。重开 SSH 要重新加载环境；网页和 Agent 需要各自独立的运行窗口。本文是前台启动流程，不包含开机自启动或断线后持续运行配置。

不要上传 `.env`、`robot.env`、真实反馈 JSONL、日志或密钥截图到公开仓库。指南仅包含命令与本轮验收结论，没有真实 Key。

参考：[仓库主说明](../../README.md)、[食堂反馈原始说明](stage4-dining-feedback.md)。旧文档的纯语音参数与本轮完整表情动作参数用途不同；本文统一使用本次固定部署目录。) { throw '项目路径应为绝对 Linux 路径，不含空格' }
$WebPort = 18767
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

作用：同一个 SSH 同时启动网页和转发端口，读取与 Agent 完全相同的记录文件。输入密码后应显示“本地反馈表”。保持窗口 B 打开。

在电脑浏览器打开：**http://127.0.0.1:18767/** 。必须是 HTTP；不是机器人 IP，也不是旧的 18765/18766 地址。

### 8. 对机器人讲话，确认后刷新表格

以下是现场讲话，不是终端命令。每句话等机器人说完后再继续：

1. “你好灵犀。”
2. 等它开场后说：“这是一条测试反馈：今天食堂的青菜太咸，希望少放盐。”
3. 等它复述并问是否记入反馈表，再说：“确认保存。”
4. 听到保存答复后，刷新窗口 B 对应的网页。

最终通过标准：本次时间新增一条记录，类别为口味意见，对象青菜，问题太咸，期望少放盐（允许同义措辞）。不能用旧记录代替本轮结果，也不能只凭机器人说“已保存”认定成功。

2026-12-04 本轮实测：19:59:48 日志显示“食堂记录写入完成”，随后用户截图确认网页出现青菜、太咸、少放点盐的记录。语音、表情、挥手和比心也已现场确认。本轮没有验证全部动作、长时间运行或开机自启动。

表格状态 new 表示本地记录状态，不表示意见已发送给食堂工作人员。网页只查看，Agent 才负责保存；查看历史记录不要求 Agent 运行。

## 第二部分：首次或丢失项目后重新部署

已经完成部署时跳过本部分。下面使用现成的固定版本离线包，不需要机器人 pip 安装、Docker 或重新下载资源。

### 1. 电脑准备本地密钥文件（已有 robot.env 时跳过）

在电脑 PowerShell 执行。这里只在电脑用户 Documents 下保存，不放入 Git 仓库。若该目录由云盘同步，文件也可能同步。文件是私密明文配置，请妥善保管。

```powershell
& {
    $privateDir = Join-Path $env:USERPROFILE 'Documents\LingXi-private'
    $keyPath = Join-Path $privateDir 'robot.env'
    if (Test-Path -LiteralPath $keyPath) { throw '文件已存在，保留原 Key，不重复配置' }
    New-Item -ItemType Directory -Path $privateDir -Force | Out-Null
    $lines = @()
    try {
        foreach ($name in @('DOUBAO_SPEECH_API_KEY', 'ARK_API_KEY')) {
            $secret = Read-Host "输入 $name" -AsSecureString
            $buffer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
            try {
                $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($buffer).Trim()
                if ([string]::IsNullOrWhiteSpace($value) -or $value.Contains("`n") -or $value.Contains("`r")) { throw 'Key 不能为空或包含换行' }
                $lines += "$name=$value"
            } finally {
                [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($buffer)
                $secret.Dispose()
                $value = $null
            }
        }
        [IO.File]::WriteAllLines($keyPath, [string[]]$lines, [Text.UTF8Encoding]::new($false))
        Write-Host "保存成功：$keyPath"
    } finally {
        $lines = $null
    }
}
```

作用：隐藏输入语音 Key 和方舟 Key，保存为 UTF-8 无 BOM 配置。不要将真实 Key 直接写在命令、聊天或截图里。官网 Key 可见或已自行备份时复用；Key 不可恢复时再按官网流程更换。

### 2. 电脑：选择已有包与已有 Key 文件

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
$Delivery = (Read-Host '粘贴包含 ZIP 和 SHA256SUMS 的交付文件夹完整路径').Trim().Trim('"')
$KeyFile = (Read-Host '粘贴电脑上 robot.env 的完整路径').Trim().Trim('"')
$ZipFile = Join-Path $Delivery 'eldercare_x2_aarch64_py310.zip'
if (-not (Test-Path -LiteralPath $ZipFile -PathType Leaf)) { throw '找不到部署 ZIP' }
if (-not (Test-Path -LiteralPath $KeyFile -PathType Leaf)) { throw '找不到密钥文件' }
Get-Content -LiteralPath (Join-Path $Delivery 'source-commit.txt')
Get-FileHash -LiteralPath $ZipFile -Algorithm SHA256
```

作用：复用电脑资源并核对版本。此指南对应包的 SHA256 应为：

```text
17ac03372bd70d8d23d52be1cbaaea7226ec2a4171c09145072ec20100bd088d
```

source_revision 应为 bf4c9d9c2f5163f673bea0f5c62925718e20c15e，source_dirty=False。若包版本不同，不照搬此摘要认定通过，也不将它覆盖到本版本目录。

### 3. 电脑：确认机器人目录是否已有部署

```powershell
ssh "agi@${RobotIp}" 'ls -ld /home/agi/eldercare-x2/eldercare_x2'
```

作用：防止覆盖现有代码、私有配置和数据。若目录已存在，先检查已有部署；不要执行下面的重新解压。确需更新时先停 Agent 并备份配置及 data，不在运行时覆盖。

仅目录不存在的首次部署，逐行执行：

```powershell
ssh "agi@${RobotIp}" 'mkdir -p /home/agi/eldercare-x2'
scp -O "$ZipFile" "agi@${RobotIp}:/home/agi/eldercare-x2/"
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=3 "agi@${RobotIp}"
```


### 4. PC2：校验、解压和预检

先校验：

```bash
cd /home/agi/eldercare-x2
sha256sum eldercare_x2_aarch64_py310.zip
python3 -m zipfile -t eldercare_x2_aarch64_py310.zip
```

摘要须与上述固定包一致，ZIP 显示 Done testing。通过后再执行：

```bash
python3 -m zipfile -e eldercare_x2_aarch64_py310.zip .
cd eldercare_x2
python3 -c 'import json; m=json.load(open("bundle_manifest.json")); print("source_revision =",m.get("source_revision")); print("source_dirty =",m.get("source_dirty"))'
source /home/agi/aimdk/install/local_setup.bash
python3 scripts/robot_preflight.py
```

作用：解压源码和离线依赖、核对打包版本、检查 SDK 与消息接口。预期版本匹配且“依赖和版本预检通过”。新 SSH 窗口必须重新 source。

### 5. 电脑 PowerShell：上传已有密钥配置

回到保留 $RobotIp、$KeyFile 的电脑窗口；新窗口需要重新输入这两个变量。不要在机器人终端执行 Windows 命令。

先确认机器人上没有现有 .env：

```powershell
ssh "agi@${RobotIp}" 'if test -f /home/agi/eldercare-x2/eldercare_x2/.env; then echo CONFIG_EXISTS_KEEP_IT; else echo CONFIG_MISSING; fi'
```

仅当显示 CONFIG_MISSING 时上传：

```powershell
scp -O "$KeyFile" "agi@${RobotIp}:/home/agi/eldercare-x2/eldercare_x2/.env"
```

作用：为机器人提供私有配置，电脑原文件保留。显示 100% 后，在 PC2 执行：

```bash
cd /home/agi/eldercare-x2/eldercare_x2
chmod 600 .env
python3 - <<'PY'
import os
from x2_agent.config import load_env
load_env()
for key in ('DOUBAO_SPEECH_API_KEY', 'ARK_API_KEY'):
    print(key + ': ' + ('已配置' if os.environ.get(key) else '缺失'))
PY
```

预期两项已配置；不会打印 Key。然后回到第一部分第 2 步，完成模式、启动、语音确认和网页展示。

## 第三部分：本次遇到的问题及直接处理

| 现象 | 原因或判断 | 处理 |
|---|---|---|
| mkdir/chmod 没有输出 | 成功时通常静默 | 看是否有报错，不因静默重复部署 |
| 显示 PS 而不是机器人提示符 | 当前在电脑端，可能 SSH 已断开 | 按第一部分第 1 步重新登录 |
| 机器人不回答，日志最后是 Agent 已停止或 ^C | 自研程序未运行，only_voice 又暂停了原生问答 | 按第一部分第 6 步启动并保持运行 |
| ASR 把灵犀识别错 | 查看实际识别文字 | 清楚重说“你好灵犀”，等开场后再说意见 |
| 收音缺 END，但出现 idle_timeout 后继续回答 | 已使用 1.5 秒空闲收尾 | 本轮日志可继续核对；不要把它当作探针完整片段通过 |
| 3102 empty asr result | 音频没有得到识别文字 | 判断是否确实讲话；反复漏识别有效讲话才进一步排查 |
| 表情回执 accepted | 指令被接受 | 仍需现场看到表情；优先级冲突后 deferred 重试可能成功 |
| 网页 favicon.ico 404 | 缺少网页图标 | 不影响表格，主页 GET / 200 才是页面成功 |
| 网页没有新增记录 | 可能没确认、Agent 已停或读错文件 | 核对“食堂记录写入完成”和双方相同 JSONL 路径 |

### 网页端口占用、ERR_EMPTY_RESPONSE

端口被占用不等于旧服务健康，不要反复启动同一端口，也不要只改浏览器地址。

先在原网页窗口 Ctrl+C 结束该次连接。电脑 PowerShell 重新执行以下完整命令，改用 18768 同时启动服务和转发（只运行一次）：

```powershell
$RobotIp = (Read-Host '输入机器人当前 Wi-Fi IP').Trim()
$RemoteProject = (Read-Host '输入与 Agent 相同的机器人项目完整路径').Trim()
if ($RemoteProject -notmatch '^/[A-Za-z0-9_./-]+
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

看到服务启动后访问 **http://127.0.0.1:18768/**。若仍报错，保留完整输出，不再连续改端口碰运气。旧的健康网页窗口仍在运行时，直接使用那个窗口即可。

## 第四部分：停止与恢复原生问答

只想暂停自研程序：在窗口 A 按 Ctrl+C，等“Agent 已停止”和提示符。网页窗口 Ctrl+C 只结束网页，不会停止另一个窗口的 Agent。已保存记录不会被删除。

需要恢复机器人原生问答时，在自研 Agent 停止后，于 PC2 执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS
source /home/agi/aimdk/install/local_setup.bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等待 response，再执行第一部分第 4 步的 PC3 登录、单次停止、只读核对、按需启动和 exit 返回流程。此时不运行自研 Agent，现场用原生唤醒词问“现在几点”，听到原生回答才表示恢复完成。退出 SSH 或 unset 不会自动恢复 normal。Ctrl+C 不等同于机器人急停。

## 后续使用要点

日常只需第一部分；Key 自动读取，无需每次上传。IP 改变时输入当前 IP，PC3 内部地址仍按本机已核对值使用。重开 SSH 要重新加载环境；网页和 Agent 需要各自独立的运行窗口。本文是前台启动流程，不包含开机自启动或断线后持续运行配置。

不要上传 `.env`、`robot.env`、真实反馈 JSONL、日志或密钥截图到公开仓库。指南仅包含命令与本轮验收结论，没有真实 Key。

参考：[仓库主说明](../../README.md)、[食堂反馈原始说明](stage4-dining-feedback.md)。旧文档的纯语音参数与本轮完整表情动作参数用途不同；本文统一使用本次固定部署目录。) { throw '项目路径应为绝对 Linux 路径，不含空格' }
$WebPort = 18768
ssh -t -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -o ExitOnForwardFailure=yes -L "127.0.0.1:${WebPort}:127.0.0.1:${WebPort}" "agi@${RobotIp}" "cd $RemoteProject && python3 -u feedback_dashboard.py --records data/dining_feedback.jsonl --port $WebPort"
```

看到服务启动后访问 **http://127.0.0.1:18768/**。若仍报错，保留完整输出，不再连续改端口碰运气。旧的健康网页窗口仍在运行时，直接使用那个窗口即可。

## 第四部分：停止与恢复原生问答

只想暂停自研程序：在窗口 A 按 Ctrl+C，等“Agent 已停止”和提示符。网页窗口 Ctrl+C 只结束网页，不会停止另一个窗口的 Agent。已保存记录不会被删除。

需要恢复机器人原生问答时，在自研 Agent 停止后，于 PC2 执行：

```bash
unset X2_ONLY_VOICE_CONFIRMED DOUBAO_ASR_HOTWORDS
source /home/agi/aimdk/install/local_setup.bash
ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest aimdk_msgs/srv/SetAgentPropertiesRequest "{contents: {properties: [{key: {value: 2}, value: 'normal'}]}}"
```

等待 response，再执行第一部分第 4 步的 PC3 登录、单次停止、只读核对、按需启动和 exit 返回流程。此时不运行自研 Agent，现场用原生唤醒词问“现在几点”，听到原生回答才表示恢复完成。退出 SSH 或 unset 不会自动恢复 normal。Ctrl+C 不等同于机器人急停。

## 后续使用要点

日常只需第一部分；Key 自动读取，无需每次上传。IP 改变时输入当前 IP，PC3 内部地址仍按本机已核对值使用。重开 SSH 要重新加载环境；网页和 Agent 需要各自独立的运行窗口。本文是前台启动流程，不包含开机自启动或断线后持续运行配置。

不要上传 `.env`、`robot.env`、真实反馈 JSONL、日志或密钥截图到公开仓库。指南仅包含命令与本轮验收结论，没有真实 Key。

参考：[仓库主说明](../../README.md)、[食堂反馈原始说明](stage4-dining-feedback.md)。旧文档的纯语音参数与本轮完整表情动作参数用途不同；本文统一使用本次固定部署目录。
