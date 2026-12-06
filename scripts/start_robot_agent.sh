#!/usr/bin/env bash
set -eo pipefail
umask 077
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source scripts/bootstrap_robot_env.sh
exec "${X2_PYTHON:-python3}" scripts/start_robot_agent.py "$@"
