#!/usr/bin/env bash
# Source this file; use installed SDK/ROS only, never install or modify them.
x2_python="${X2_PYTHON:-python3}"
x2_sdk="${X2_SDK_DIR:-/home/agi/aimdk}"
for x2_setup in "${X2_ENV_SETUP:-}" "${X2_AIMDK_SETUP:-}"; do
    if [[ -n "$x2_setup" ]]; then
        [[ -r "$x2_setup" ]] || { echo 'Explicit device setup script is not readable.' >&2; return 20; }
        source "$x2_setup"
    fi
done
if ! "$x2_python" -c 'import rclpy, aimdk_msgs' >/dev/null 2>&1; then
    x2_ros_candidates=()
    if [[ -n "${ROS_DISTRO:-}" && -r "/opt/ros/$ROS_DISTRO/setup.bash" ]]; then
        x2_ros_candidates=("/opt/ros/$ROS_DISTRO/setup.bash")
    else
        for x2_setup in /opt/ros/*/setup.bash; do
            [[ -r "$x2_setup" ]] && x2_ros_candidates+=("$x2_setup")
        done
    fi
    if [[ ${#x2_ros_candidates[@]} == 1 ]]; then source "${x2_ros_candidates[0]}"; fi
    for x2_setup in "$x2_sdk/install/local_setup.bash" \
        "$x2_sdk/install/setup.bash" "$x2_sdk/setup.bash"; do
        if [[ -n "$x2_setup" && -r "$x2_setup" ]]; then
            # SDK setup scripts may reference variables unset by the caller.
            source "$x2_setup"
        fi
    done
    # Some official images ship the prebuilt messages without an install tree.
    x2_python_minor="$("$x2_python" -c 'import sys;print("python%d.%d" % sys.version_info[:2])')"
    x2_arch="$("$x2_python" -c 'import platform;print(platform.machine().replace("arm64", "aarch64"))')"
    for x2_packages in "$x2_sdk"/src/aimdk_msgs/prebuilt_"$x2_arch"/local/lib/"$x2_python_minor"/dist-packages; do
        if [[ -d "$x2_packages" ]]; then
            export PYTHONPATH="$x2_packages${PYTHONPATH:+:$PYTHONPATH}"
        fi
    done
fi
if ! "$x2_python" -c 'import rclpy, aimdk_msgs' >/dev/null 2>&1; then
    printf '%s\n' 'ROS/aimdk_msgs unavailable. Set X2_ENV_SETUP or X2_AIMDK_SETUP to the device-provided setup script; no SDK files were modified.' >&2
    return 20
fi
