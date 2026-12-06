#!/usr/bin/env bash
# Explicit service write only. Does not restart anything or claim actual mode.
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
mode="${1:-}"
case "$mode" in only_voice|normal) ;; *) echo 'Use only_voice | normal'; exit 2 ;; esac
source scripts/bootstrap_robot_env.sh
if response="$(timeout 15s ros2 service call /aimdk_5Fmsgs/srv/SetAgentPropertiesRequest \
    aimdk_msgs/srv/SetAgentPropertiesRequest \
    "{contents: {properties: [{key: {value: 2}, value: '$mode'}]}}")"; then
    printf '%s\n' "$response"
else
    printf '%s\n' "$response"
    echo 'Mode service failed/timed out; no restart should follow.' >&2
    exit 23
fi
if ! printf '%s\n' "$response" | "${X2_PYTHON:-python3}" -c \
    'import sys; from x2_agent.native_mode import response_accepted; sys.exit(0 if response_accepted(sys.stdin.read()) else 1)'; then
    echo 'Mode response code not confirmed successful; no restart should follow.' >&2
    exit 24
fi
