"""Read-only compatibility check for a competition-provided X2 PC2."""

import importlib
import os
import platform
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vendor"))
sys.path.insert(0, str(ROOT))


def main():
    from x2_agent.deployment import environment_problems
    from x2_agent.speech_connection import connection_options
    problems = environment_problems(ROOT)
    version_path = Path(os.environ.get("X2_SDK_DIR", "/home/agi/aimdk")) / 'version'
    try:
        version = version_path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        version = 'unavailable'
    try:
        from x2_agent.aimdk_runtime import profile_from_version, verify_audio_interfaces
        profile = profile_from_version(version)
        print("SDK label=%s, input stream=%s (auto means observe real VAD)" %
              (version, profile.built_in_mic_stream_id))
    except ValueError as exc:
        problems.append(str(exc))
    print("OS=%s machine=%s Python=%s AimDK=%s" %
          (platform.system(), platform.machine(), platform.python_version(), version))
    for module in ("rclpy", "aimdk_msgs", "websockets", "httpx", "httpcore",
                   "anyio", "sniffio", "exceptiongroup", "typing_extensions",
                   "yaml", "pypinyin"):
        try:
            imported = importlib.import_module(module)
            print(module, getattr(imported, "__version__", "import OK"))
        except Exception as exc:
            problems.append(module + ": " + type(exc).__name__ + ": " + str(exc))
    if not problems:
        try:
            from aimdk_msgs.msg import ProcessedAudioOutput, AudioPlayback, FocusResponse
            from aimdk_msgs.srv import RequestAudioFocus, AbandonAudioFocus
            from rclpy.type_support import check_for_type_support
            for ros_type in (ProcessedAudioOutput, AudioPlayback, FocusResponse,
                             RequestAudioFocus, AbandonAudioFocus):
                check_for_type_support(ros_type)
            verify_audio_interfaces(ProcessedAudioOutput, AudioPlayback,
                                    RequestAudioFocus, AbandonAudioFocus)
            focus_fields = set(FocusResponse.get_fields_and_field_types())
            if not {"pkg_name", "focus_gain"} <= focus_fields:
                raise ValueError("ROS FocusResponse 缺少 pkg_name 或 focus_gain")
            print("ROS audio message/service fields and native type support OK")
        except Exception as exc:
            problems.append("ROS audio interface: " + str(exc))
    if problems:
        print("不兼容：" + "; ".join(problems))
        return 1
    try:
        connection_options(os.environ.get('ASR_WS_URL', 'wss://openspeech.bytedance.com/api/v3/sauc/bigmodel_nostream'))
    except ValueError as error:
        print('连接配置错误：' + str(error))
        return 1
    print("依赖、ABI及音频字段预检通过；版本号不再阻止启动；实际收音和云端连通性须在运行中确认。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
