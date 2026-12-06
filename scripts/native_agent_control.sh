#!/usr/bin/env bash
# Run on PC3, or pipe through SSH to PC3. No system service or SDK changes.
set -eo pipefail
mode="${1:-status}"
agent_pids() { ps -eo pid=,comm= | awk '$2=="Agent" {print $1}'; }
case "$mode" in
    status) ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'; exit 0 ;;
    ensure|restart) ;;
    *) echo 'Use status | ensure | restart'; exit 2 ;;
esac
before="$(agent_pids)"
old_alive() {
    local pid
    for pid in $before; do
        [[ "$(ps -p "$pid" -o comm=)" == Agent ]] && return 0
    done
    return 1
}
if [[ "$mode" == restart && -n "$before" ]]; then
    aima em stop-app agent || { echo 'Stop failed; no further writes.' >&2; exit 21; }
    for _ in {1..15}; do
        old_alive || break
        sleep 1
    done
    if old_alive; then echo 'Old PID remains; refusing duplicate start.' >&2; exit 22; fi
fi
if [[ -z "$(agent_pids)" ]]; then
    # Exactly one explicit start. A concurrent auto-start is resolved by PID,
    # not by assuming an HTTP500 or get-app configuration means success.
    aima em start-app agent || echo 'Start returned an error; checking real PID.' >&2
fi
for _ in {1..10}; do
    if [[ -n "$(agent_pids)" ]]; then
        sleep 2
        if [[ -n "$(agent_pids)" ]]; then
            ps -eo pid,ppid,lstart,etime,comm | awk 'NR==1 || $NF=="Agent"'
            echo 'Agent process exists; confirm audio on PC2. This is not an audio-readiness proof.'
            exit 0
        fi
    fi
    sleep 1
done
echo 'No Agent process; do not start the custom Agent.' >&2
exit 23
