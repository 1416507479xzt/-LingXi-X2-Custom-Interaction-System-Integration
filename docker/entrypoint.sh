#!/usr/bin/env bash
set -eo pipefail
umask 077

mode="${1:-preflight}"
if [[ $# -gt 0 ]]; then shift; fi
if [[ "$mode" == "help" || "$mode" == "--help" ]]; then
    printf '%s\n' 'Modes: dependencies | preflight | full-agent | mode-only-voice | mode-normal | agent | asr-diagnostic | asr-probe | tts-probe | mic-probe | motion-diagnostic | motion-probe | dashboard | sim'
    exit 0
fi
cd /opt/eldercare
ros_candidates=()
if [[ -n "${ROS_DISTRO:-}" && -r "/opt/ros/$ROS_DISTRO/setup.bash" ]]; then
    ros_candidates=("/opt/ros/$ROS_DISTRO/setup.bash")
else
    for setup in /opt/ros/*/setup.bash; do
        if [[ -r "$setup" ]]; then ros_candidates+=("$setup"); fi
    done
fi
if [[ ${#ros_candidates[@]} == 1 ]]; then source "${ros_candidates[0]}"; fi
# Optionally mount and source the approved robot DDS/environment script.
if [[ -n "${X2_ENV_SETUP:-}" ]]; then
    if [[ ! -r "$X2_ENV_SETUP" ]]; then
        printf '%s\n' 'Configured X2_ENV_SETUP is not readable.' >&2
        exit 21
    fi
    source "$X2_ENV_SETUP"
fi
if [[ "$mode" != "sim" && "$mode" != "dashboard" && "$mode" != "dependencies" ]]; then
    source scripts/bootstrap_robot_env.sh
fi
# Set paths last: robot environment scripts must not shadow bundled libraries.
export PYTHONPATH="/opt/eldercare/vendor:/opt/eldercare:${PYTHONPATH:-}"
case "$mode" in
    dependencies) exec /usr/bin/python3 -c "import sys,platform,rclpy,websockets,httpx,httpcore,anyio,sniffio,exceptiongroup,typing_extensions,yaml,pypinyin; import x2_agent.agent; assert sys.version_info[:2] >= (3,10); print('Python/ROS/application imports OK:',platform.machine())" ;;
    preflight) exec /usr/bin/python3 scripts/robot_preflight.py "$@" ;;
    agent) exec /usr/bin/python3 scripts/run_robot_agent.py "$@" ;;
    mode-only-voice|mode-normal)
        native_mode=only_voice
        if [[ "$mode" == mode-normal ]]; then native_mode=normal; fi
        exec bash scripts/set_robot_mode.sh "$native_mode"
        ;;
    full-agent)
        if [[ "${X2_ONLY_VOICE_CONFIRMED:-0}" != 1 ]]; then
            printf '%s\n' 'Confirm only_voice on this session before full-agent.' >&2
            exit 23
        fi
        mkdir -p /var/lib/eldercare/logs
        exec /usr/bin/python3 scripts/start_robot_agent.py \
            --state-dir /var/lib/eldercare \
            --dining-feedback-records /var/lib/eldercare/dining_feedback.jsonl "$@"
        ;;
    asr-diagnostic) exec /usr/bin/python3 scripts/aimdk_asr_diagnostic.py "$@" ;;
    asr-probe) exec /usr/bin/python3 scripts/aimdk_asr_probe.py "$@" ;;
    tts-probe) exec /usr/bin/python3 scripts/aimdk_tts_probe.py "$@" ;;
    mic-probe) exec /usr/bin/python3 scripts/aimdk_mic_probe.py "$@" ;;
    motion-diagnostic) exec /usr/bin/python3 scripts/aimdk_motion_diagnostic.py "$@" ;;
    motion-probe) exec /usr/bin/python3 scripts/aimdk_motion_probe.py "$@" ;;
    sim) exec /usr/bin/python3 agent.py "$@" ;;
    dashboard) exec /usr/bin/python3 feedback_dashboard.py --records /var/lib/eldercare/dining_feedback.jsonl "$@" ;;
    *) printf '%s\n' "Unknown mode: $mode. Use help." >&2; exit 2 ;;
esac
