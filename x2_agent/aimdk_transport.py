"""Local AimDK transport exposing the existing Agent's gateway event contract.

The dialogue, ASR, TTS and stage logic stay in DoubaoAgent. This adapter
converts ROS VAD audio into start/append/commit frames (optionally live),
and routes the Agent's PCM output to the opt-in ROS player.
"""

import asyncio
import base64
from contextlib import suppress
import json
import logging
import os
import time
import uuid

from .aimdk_audio import VadAssembler
from .aimdk_playback import AimdkPcmPlayer
from .aimdk_runtime import verify_audio_interfaces, initialize_audio_ros
from .gateway import T
from .aimdk_streaming import StreamingVadInput
from .audio_discovery import StreamDiscovery, select_audio_topic

logger = logging.getLogger("x2_agent")


class AimdkLocalTransport:
    def __init__(self, *, stream_id="auto", idle_seconds=0, streaming=False):
        if idle_seconds != 0 and not 0.5 <= idle_seconds <= 5:
            raise ValueError("idle_seconds must be 0 or 0.5..5")
        try:
            import rclpy
            from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
            from aimdk_msgs.msg import ProcessedAudioOutput, AudioPlayback
            from aimdk_msgs.srv import RequestAudioFocus, AbandonAudioFocus
        except ImportError as exc:
            raise ValueError("AimDK 真机传输需要 PC2 的 rclpy 和机载 aimdk_msgs") from exc
        verify_audio_interfaces(ProcessedAudioOutput, AudioPlayback,
                                RequestAudioFocus, AbandonAudioFocus)
        self.ros = rclpy
        initialize_audio_ros(rclpy)
        self.node = rclpy.create_node("eldercare_vad_input")
        self.player = AimdkPcmPlayer()
        self._discovery = StreamDiscovery() if stream_id == "auto" else None
        initial_stream = 0 if stream_id == "auto" else stream_id
        self.collector = VadAssembler(stream_id=initial_stream)
        self.incoming = asyncio.Queue(maxsize=4)
        self._spin_task = None
        self._closed = False
        self._speaking = False
        self._playing = False
        self.idle_seconds = idle_seconds
        self._last_received = None
        self._live_frames = asyncio.Queue(maxsize=256)
        self._live = (StreamingVadInput(self._emit_live, stream_id=initial_stream,
                                       idle_seconds=idle_seconds) if streaming else None)
        qos = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT,
                         durability=DurabilityPolicy.VOLATILE)
        self._audio_type, self._audio_qos = ProcessedAudioOutput, qos
        self._explicit_topic = os.environ.get("X2_AUDIO_INPUT_TOPIC")
        self._audio_topic = select_audio_topic([], self._explicit_topic) or "/agent/process_audio_output"
        self._audio_subscription = self.node.create_subscription(
            ProcessedAudioOutput, self._audio_topic, self._on_audio, qos)
        self._first_input = False
        self._input_ready = False
        self._input_error = None
        self._started_at = time.monotonic()
        self._input_timeout = float(os.environ.get("X2_AUDIO_WAIT_SECONDS", "30"))
        if not 5 <= self._input_timeout <= 120:
            raise ValueError("X2_AUDIO_WAIT_SECONDS must be 5..120")
        logger.info("等待实际VAD音频；请说原生唤醒词和一句话；麦流=%s", stream_id)

    def _on_audio(self, msg):
        if msg.audio_data:
            self._first_input = True
        if getattr(self, "_discovery", None) is not None:
            self._discovery.feed(msg.stream_id, msg.audio_vad_state.value, msg.audio_data)
            return
        self._feed_audio(msg.stream_id, msg.audio_vad_state.value, msg.audio_data)

    def _feed_audio(self, stream_id, state, audio_data):
        target = self._live.stream_id if self._live is not None else self.collector.stream_id
        if stream_id == target and state in (1, 2, 3) and audio_data:
            self._input_ready = True
        if self._live is not None:
            if self._speaking:
                return
            try:
                self._live.feed(stream_id, state, audio_data)
            except asyncio.QueueFull:
                self._abort_live_overflow()
            return
        if self._speaking:
            self.collector.reset()
            self._last_received = None
            return
        if stream_id == self.collector.stream_id and state in (1, 2, 3):
            self._last_received = time.monotonic()
        utterance = self.collector.feed(stream_id, state, audio_data)
        self._queue_utterance(utterance)

    def _queue_utterance(self, utterance):
        if utterance is None or not utterance.pcm:
            return
        try:
            self.incoming.put_nowait(utterance.pcm)
        except asyncio.QueueFull:
            logger.warning("真机 VAD 队列已满，丢弃一段录音以免旧话延后播报")

    def _emit_live(self, frame):
        if self._live_frames.full():
            # Cancel the entire upload rather than recognizing a truncated turn.
            while not self._live_frames.empty():
                self._live_frames.get_nowait()
            self._live_frames.put_nowait({"type": T["a_cancel"]})
            raise asyncio.QueueFull
        self._live_frames.put_nowait(frame)
        if frame.get("boundary") == "idle_timeout":
            logger.warning("AimDK实时收音缺少END：停收%.1fs后提交%d字节",
                           self.idle_seconds, frame["pcmBytes"])

    def _abort_live_overflow(self):
        self._live.event_id = None
        self._live.cancel()
        self._live.blocked = True
        self._live.awaiting_reply = False
        logger.error("真机实时音频队列已满：取消本轮，等待新的BEGIN")

    def _check_idle(self, now=None):
        if getattr(self, "_live", None) is not None:
            try:
                self._live.check_idle(now)
            except asyncio.QueueFull:
                self._abort_live_overflow()
            return
        now = time.monotonic() if now is None else now
        if (not self.idle_seconds or self._speaking or self._last_received is None or
                now - self._last_received < self.idle_seconds):
            return
        self._last_received = None
        utterance = self.collector.take_pending(now)
        if utterance is not None:
            logger.warning("AimDK缺少VAD END：停收%.1fs，提交残留%.2fs PCM；"
                           "本轮边界为超时恢复，可能不完整",
                           self.idle_seconds, utterance.audio_seconds)
            self._queue_utterance(utterance)

    async def _spin(self):
        while not self._closed and self.ros.ok():
            try:
                observe = getattr(self.node, 'get_publishers_info_by_topic', None)
                if observe is not None and time.monotonic() >= getattr(self, '_next_publisher_check', 0):
                    self._next_publisher_check = time.monotonic() + 1
                    if len(observe(self._audio_topic)) > 1:
                        raise ValueError('VAD话题有多个发布端，停止接入；先核对设备DDS/ROS组网，避免混入其他机器人的音频')
                self.ros.spin_once(self.node, timeout_sec=0)
                if not self._first_input:
                    topic = select_audio_topic(self.node.get_topic_names_and_types(), self._explicit_topic)
                    if topic and topic != self._audio_topic:
                        self.node.destroy_subscription(self._audio_subscription)
                        self._audio_topic = topic
                        self._audio_subscription = self.node.create_subscription(
                            self._audio_type, topic, self._on_audio, self._audio_qos)
                        logger.info("自动选择VAD话题 %s", topic)
                if not self._input_ready and time.monotonic() - self._started_at > self._input_timeout:
                    raise ValueError("未收到所选麦流的VAD音频：检查麦流、PC3原生Agent真实进程、only_voice、唤醒词及ROS组网；配置/话题存在不代表有收音")
                if self._discovery is not None:
                    selected = self._discovery.select()
                    if selected is not None:
                        frames = self._discovery.frames
                        self._discovery = None
                        self.collector.stream_id = selected
                        if self._live is not None:
                            self._live.stream_id = selected
                        logger.info("实际麦流已确认 stream_id=%d（不是由SDK版本推断）", selected)
                        for frame in frames:
                            self._feed_audio(*frame)
                self._check_idle()
            except Exception as error:
                self._input_error = str(error)
                logger.error("音频输入未就绪：%s", error)
                if self._live is not None:
                    if self._live_frames.full():
                        self._live_frames.get_nowait()
                    self._live_frames.put_nowait({"_input_error": str(error)})
                else:
                    if self.incoming.full():
                        self.incoming.get_nowait()
                    self.incoming.put_nowait(None)
                return
            await asyncio.sleep(0.005)

    async def __aenter__(self):
        self._spin_task = asyncio.create_task(self._spin())
        return self

    async def __aexit__(self, *_):
        self._closed = True
        try:
            if self._spin_task is not None:
                self._spin_task.cancel()
                with suppress(asyncio.CancelledError):
                    await self._spin_task
            await self.player.end()
        finally:
            self.node.destroy_node()
            self.player.close()

    def __aiter__(self):
        return self._frames()

    async def _frames(self):
        yield json.dumps({"type": T["sync"], "robotCid": "aimdk-local",
                          "state": "online", "callbackType": "audio2tts",
                          "controlActive": True, "audioActive": True})
        while not self._closed:
            if getattr(self, "_live", None) is not None:
                frame = await self._live_frames.get()
                if "_input_error" in frame:
                    raise ValueError(frame["_input_error"])
                yield json.dumps(frame)
                continue
            pcm = await self.incoming.get()
            if pcm is None:
                raise ValueError(self._input_error)
            if self._speaking:
                continue
            event_id = "aimdk-" + uuid.uuid4().hex[:12]
            yield json.dumps({"type": T["a_start"], "eventId": event_id})
            for offset in range(0, len(pcm), 6400):
                chunk = pcm[offset:offset + 6400]
                yield json.dumps({"type": T["a_append"], "eventId": event_id,
                                  "audio": base64.b64encode(chunk).decode("ascii")})
            yield json.dumps({"type": T["a_commit"], "eventId": event_id})

    async def send(self, raw):
        frame = json.loads(raw)
        ftype = frame.get("type")
        if ftype == T["tts_delta"]:
            if not self._playing:
                await self.player.begin()
                self._playing = True
                self._speaking = True
            await self.player.write(base64.b64decode(frame["audio"], validate=True))
        elif ftype == T["tts_done"]:
            if self._playing:
                try:
                    await self.player.end()
                finally:
                    self._playing = False
                    self._speaking = False
            if getattr(self, "_live", None) is not None:
                self._live.resume()
        elif ftype == T["error"]:
            if getattr(self, "_live", None) is not None:
                self._live.resume()
            logger.error("真机轮次失败: %s %s", frame.get("errorCode"),
                         frame.get("errorMsg"))
