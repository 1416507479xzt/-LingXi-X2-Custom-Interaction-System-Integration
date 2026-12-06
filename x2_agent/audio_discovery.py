"""Bounded, in-memory discovery of actual VAD streams; no audio is saved."""
import time


class StreamDiscovery:
    def __init__(self, window=1.0, max_bytes=128000):
        self.window = window
        self.max_bytes = max_bytes
        self.first_seen = None
        self.frames = []
        self.streams = set()
        self.total_bytes = 0

    def feed(self, stream, state, data, now=None):
        if type(stream) is not int or stream < 0 or state not in (1, 2, 3):
            return
        if not data and stream not in self.streams:
            return
        if len(data) % 2:
            raise ValueError("音频字节数不是S16LE对齐，停止使用未知音频格式")
        now = time.monotonic() if now is None else now
        if self.first_seen is None:
            self.first_seen = now
        if data:
            self.streams.add(stream)
        if self.total_bytes + len(data) > self.max_bytes or len(self.frames) >= 256:
            raise ValueError("麦流发现缓存达到上限，请显式指定 --mic-stream-id")
        self.frames.append((stream, state, bytes(data)))
        self.total_bytes += len(data)

    def select(self, now=None):
        now = time.monotonic() if now is None else now
        if self.first_seen is None or now - self.first_seen < self.window:
            return None
        if len(self.streams) != 1:
            raise ValueError("发现多路VAD音频 %s；请指定 --mic-stream-id，不自动猜测" %
                             sorted(self.streams))
        return next(iter(self.streams))


def select_audio_topic(topics, explicit=None):
    if explicit:
        if not explicit.startswith("/"):
            raise ValueError("X2_AUDIO_INPUT_TOPIC 必须是绝对ROS话题名")
        return explicit
    matches = [name for name, types in topics
               if "aimdk_msgs/msg/ProcessedAudioOutput" in types]
    if "/agent/process_audio_output" in matches:
        return "/agent/process_audio_output"
    if len(matches) > 1:
        raise ValueError("存在多个ProcessedAudioOutput话题，请设置X2_AUDIO_INPUT_TOPIC")
    return matches[0] if matches else None
