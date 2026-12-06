param([string]$RobotIp, [switch]$VoiceOnly)
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($RobotIp)) {
    $RobotIp = (Read-Host '输入机器人当前 PC2 Wi-Fi IP').Trim()
}
if ($RobotIp -notmatch '^[a-zA-Z0-9][a-zA-Z0-9.-]*$') { throw '机器人 IP 或主机名格式无效' }
Write-Host '请先按README完成only_voice设置并保持原生Agent运行；完整动作演示需稳定站立。'
$Remote = 'bash /home/agi/eldercare-x2/eldercare_x2/scripts/start_robot_agent.sh --confirm-only-voice'
if ($VoiceOnly) { $Remote += ' --voice-only' }
& ssh -t -o ServerAliveInterval=15 -o ServerAliveCountMax=3 "agi@$RobotIp" $Remote
if ($LASTEXITCODE -ne 0) { throw "机器人启动入口退出：$LASTEXITCODE；请保留前面的实际错误" }
