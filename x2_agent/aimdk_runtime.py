"""AimDK audio profiles, with an explicit operator-selected field override."""

from dataclasses import dataclass
from pathlib import Path
import os
import re
import warnings


VERSION_FILE = Path("/home/agi/aimdk/version")


@dataclass(frozen=True)
class AudioProfile:
    version: str
    built_in_mic_stream_id: object = "auto"


PROFILES = {
    "1.0.0": AudioProfile("1.0.0", 1),
    "1.1.0": AudioProfile("1.1.0", 0),
}


def profile_from_version(version_text):
    override = os.environ.get("X2_AUDIO_PROFILE_OVERRIDE", "").strip()
    if override:
        if override not in PROFILES:
            raise ValueError("X2_AUDIO_PROFILE_OVERRIDE 必须为 1.0.0 或 1.1.0")
        warnings.warn(
            "现场手动指定音频配置 %s；已跳过 SDK 版本匹配，未证明现场兼容" % override,
            RuntimeWarning,
        )
        return PROFILES[override]
    match = re.search(r"\baimdk\s+v(\d+\.\d+\.\d+)\b", version_text, re.I)
    version = match.group(1) if match else "unknown"
    # A version label is diagnostic metadata, not a capability contract.
    # Never infer a microphone from it. Keep old explicit profiles available.
    return AudioProfile(version)


def detect_profile(version_file=None):
    if version_file is None:
        version_file = Path(os.environ.get("X2_SDK_DIR", "/home/agi/aimdk")) / 'version'
    try:
        text = Path(version_file).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        if os.environ.get("X2_AUDIO_PROFILE_OVERRIDE", "").strip():
            return profile_from_version("")
        return AudioProfile("unknown")
    return profile_from_version(text)


def initialize_audio_ros(ros):
    """Let asyncio own Ctrl+C so ROS stays usable while focus is released."""
    if not ros.ok():
        from rclpy.signals import SignalHandlerOptions
        ros.init(signal_handler_options=SignalHandlerOptions.NO)


def response_envelope(response):
    """Support the SDK's historical 'reponse' typo and corrected spelling."""
    for name in ("reponse", "response"):
        if hasattr(response, name):
            return getattr(response, name)
    raise ValueError("音频响应没有 reponse/response 包装字段")


def stamp_request(request, stamp):
    """Known SDK header layouts; never send an unstamped motion by guessing."""
    pending = [request]
    for _ in range(3):
        following = []
        for holder in pending:
            if hasattr(holder, 'stamp'):
                holder.stamp = stamp
                return
            for name in ('header', 'request'):
                value = getattr(holder, name, None)
                if value is not None:
                    following.append(value)
        pending = following
    raise ValueError('不支持的请求时间戳结构，未发送请求')


def presentation_support(services):
    def supports(name, side, fields):
        typ = getattr(services, name, None)
        if typ is None:
            return False
        return fields <= set(getattr(typ, side).get_fields_and_field_types())
    face = supports('PlayEmoji', 'Request', {'emotion_id', 'mode', 'priority'})
    face = face and supports('PlayEmoji', 'Response', {'success'})
    motion = supports('GetMcAction', 'Response', {'header', 'info'})
    motion = motion and supports('SetMcPresetMotion', 'Request', {'area', 'motion', 'interrupt'})
    return {'emotion': bool(face), 'motion': bool(motion)}


def verify_audio_interfaces(processed_audio_type, playback_type,
                            request_focus_type, abandon_focus_type):
    """Read-only message shape check before making a ROS publisher or client."""
    checks = [
        (processed_audio_type, {"stream_id", "audio_vad_state", "audio_data"}),
        (playback_type, {"stamps", "info", "data", "pkg_name", "token_id"}),
        (request_focus_type.Request, {"request", "focus_requester"}),
        (request_focus_type.Response, {"focus_response"}),
        (abandon_focus_type.Request, {"request", "focus_requester"}),
        (abandon_focus_type.Response, {"focus_response"}),
    ]
    for ros_type, required in checks:
        actual = set(ros_type.get_fields_and_field_types())
        missing = required - actual
        if missing:
            raise ValueError("ROS 接口 %s 缺字段：%s" %
                             (ros_type.__name__, ", ".join(sorted(missing))))
    for service in (request_focus_type, abandon_focus_type):
        if not {"reponse", "response"} & set(service.Response.get_fields_and_field_types()):
            raise ValueError("音频响应缺少 reponse/response 字段")
