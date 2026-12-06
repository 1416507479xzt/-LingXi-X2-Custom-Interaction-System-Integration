#!/usr/bin/env bash
# Explicit operator command. Never called automatically by the Agent.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
mode="${1:-}"
case "$mode" in only_voice|normal) ;; *) echo 'Use only_voice | normal'; exit 2 ;; esac
if pgrep -af 'start_robot_agent.py|run_robot_agent.py'; then
    echo 'Stop the custom Agent with Ctrl+C before changing native mode.' >&2
    exit 21
else
    status=$?
    [[ "$status" == 1 ]] || { echo 'Process query failed; no mode write.' >&2; exit 22; }
fi
bash scripts/set_robot_mode.sh "$mode"
echo 'Mode service returned; refreshing native Agent once on PC3.'
ssh -T -o ConnectTimeout=8 "agi@${X2_PC3_HOST:-10.0.1.42}" \
    'bash -s -- restart' < scripts/native_agent_control.sh
echo 'Check actual audio and native speech behavior on PC2; service response alone is not mode confirmation.'
