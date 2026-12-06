"""Bounded presentation adapters. No model-supplied numeric SDK parameters.

AimDK 1.1 docs: Interface/interactor/screen.html and
Interface/control_mod/preset_motion.html. Unity's love is only a visual
approximation of X2 sympathy, not an assertion that SDK has a 'love' enum.
"""
import asyncio
import time

EMOJI_IDS = {"blink": 1, "neutral": 10, "calm_alternate": 11,
             "playful": 20, "cute": 30, "eyes_closed": 40, "eyes_open": 50,
             "bored": 60, "sleepy": 80, "happy": 90, "delighted": 100,
             "sad": 110, "sympathy": 120, "confused": 130, "surprised": 140,
             "coquettish": 150, "serious": 160, "thinking": 170,
             "angry": 180, "admiration": 200}
MOTIONS = {"wave_hands": (1002, 2), "wave_left": (1002, 1),
           "raise_right": (1001, 2), "raise_left": (1001, 1),
           "clap": (3017, 11), "salute_right": (1013, 2),
           "salute_left": (1013, 1), "heart_both": (1007, 3),
           "heart_right": (1007, 2), "heart_left": (1007, 1),
           "open_arms": (3008, 11), "encourage": (3011, 11),
           "arms_level": (1010, 3), "arm_level_right": (1010, 2),
           "arm_level_left": (1010, 1), "bye": (3031, 11),
           "cross_arms": (3009, 11), "wave_chest": (1011, 2),
           "bow": (3001, 11), "scratch_head": (3024, 11),
           "shake_right": (1003, 2), "shake_left": (1003, 1),
           "air_kiss_right": (1004, 2), "air_kiss_left": (1004, 1),
           "lightwave": (3007, 11), "high_five_right": (1008, 2),
           "high_five_left": (1008, 1), "wave_chest_left": (1011, 1),
           "scratch_hip": (3025, 11)}
EMOTION_MEANINGS = dict(zip(EMOJI_IDS, [
    "眨眼", "平静和自然倾听，可主动恢复", "平静眼睛变化2", "游戏",
    "卖萌", "闭眼", "睁眼", "无聊，不用于对长者表达不耐烦",
    "睡着，不用于正在倾听", "快乐和友好", "加倍开心，避免夸张",
    "悲伤，仅在语境确实合适时，不能把身体疲劳等同悲伤", "同情和关怀，不应每轮重复",
    "疑惑", "震惊，不夸大健康风险", "撒娇，谨慎使用", "严肃", "思考",
    "愤怒，不对长者发怒", "崇拜和赞赏，不等于同情"]))
# Catalog inclusion is not a claim of physical validation on every firmware.
PHYSICALLY_VERIFIED_MOTIONS = frozenset({"wave_hands", "heart_both"})
MOTION_SOURCE = "https://x2-aimdk.agibot.com/zh-cn/v0.9.0/Interface/control_mod/preset_motion.html"
MOTION_SOURCE_CURRENT = "https://x2-aimdk.agibot.com/zh-cn/latest/Interface/control_mod/preset_motion.html"
GESTURE_MEANINGS = dict(zip(MOTIONS, [
    "右手挥手，问候或告别", "左手挥手", "右手举手", "左手举手",
    "鼓掌，祝贺或鼓励", "右手敬礼", "左手敬礼", "双手比心，表达关怀",
    "右手比心", "左手比心",
    "拥抱姿态；Unity仅张开双臂的近似展示，无接触；真机须保持安全距离",
    "加油，鼓励", "双手平举", "右手平举", "左手平举", "拜拜",
    "双手打叉", "胸前右手挥手", "鞠躬", "挠头",
    "右手握手的预设伸手姿态，需要对方配合", "左手握手的预设伸手姿态，需要对方配合",
    "右手飞吻", "左手飞吻", "动感光波，夸张表演动作", "右手击掌的预设姿态，需要对方配合",
    "左手击掌的预设姿态，需要对方配合", "胸前左手挥手", "抓屁股，滑稽表演动作，不作为普通关怀动作"]))
UNITY_EMOTIONS = {"neutral": "neutral", "happy": "happy", "sad": "sad",
                  "sympathy": "love", "surprised": "surprised",
                  "angry": "angry", "admiration": "love"}
UNITY_GESTURES = {"wave_hands", "open_arms"}
MOTION_COOLDOWN_SECONDS = 8.0

SERVICES = {
    "emoji": "/aimdk_5Fmsgs/srv/PlayEmoji",
    "motion": "/aimdk_5Fmsgs/srv/SetMcPresetMotion",
    "mode": "/aimdk_5Fmsgs/srv/GetMcAction",
}


def capabilities(control=True, backend="unity", *, enable_motion=False):
    if backend == "none":
        return {"emotions": [], "gestures": [], "explanation_gestures": [],
                "explanation_note": "当前只测试语音链路，不执行表情和动作。",
                "emotion_meanings": {}, "gesture_meanings": {},
                "backend": "none", "visual_limit": ""}
    emotions = list(EMOJI_IDS if backend == "aimdk" else UNITY_EMOTIONS) if control else []
    gestures = list((MOTIONS if enable_motion else {}) if backend == "aimdk" else
                    [name for name in MOTIONS if name in UNITY_GESTURES]) if control else []
    explanation_candidates = (["raise_right", "raise_left"] if backend == "aimdk" else ["open_arms"])
    return {"emotions": emotions, "gestures": gestures,
            "explanation_gestures": [name for name in explanation_candidates if name in gestures],
            "explanation_note": (
                "肢体动作未开启；只可选择屏幕表情，gesture必须为null。"
                if backend == "aimdk" and not enable_motion else
                "可选举手配合一次讲解，但不是治疗或康复示范；其他动作按语义选择，不必每轮动作。"
                if backend == "aimdk" else
                "open_arms是已有的双臂展开动画，可近似配合一次友善说明，不是专门的摊掌讲解动画。"
                "wave_hands只用于招呼/告别，不用来反复解释健康建议。"),
            "emotion_meanings": {k: EMOTION_MEANINGS[k] for k in emotions},
            "gesture_meanings": {k: GESTURE_MEANINGS[k] for k in gestures},
            "motion_validation": {name: ("physically_verified" if name in PHYSICALLY_VERIFIED_MOTIONS
                                         else "documented_not_physically_verified") for name in gestures},
            "partner_gestures": [name for name in gestures if name in
                                 {"shake_right", "shake_left", "high_five_right", "high_five_left", "open_arms"}],
            "autonomy_note": "结合用户原话和上下文自主选择回答、表情和一个动作或null；目录不代表动作已完成。",
            "backend": backend,
            "visual_limit": "Unity的sympathy和admiration都近似显示爱心；不同于真机素材" if backend == "unity" else ""}


def unity_plan(emotion, gesture, text):
    if emotion not in (None, *UNITY_EMOTIONS) or gesture not in (None, *UNITY_GESTURES):
        raise ValueError("Unsupported presentation")
    plan = []
    if emotion:
        plan.append(("emotion", UNITY_EMOTIONS[emotion],
                     {} if emotion == "neutral" else
                     {"durationMs": min(12000, max(3000, len(text) * 230))}))
    if gesture:
        plan.append(("gesture", gesture, {}))
    return plan


def _priority_rejected(response):
    if response is None or response.success:
        return False
    message = str(getattr(response, "message", ""))
    return "优先级低于当前播放" in message and "Current priority:" in message


class AimdkPresentation:
    """One persistent ROS node. No service writes until dispatch.

    Explicit deployment opt-in is required. Check stable stand immediately
    before motion, never switch robot mode. No retries of uncertain writes:
    timeout is NOT evidence that an action failed to execute.
    """
    def __init__(self, *, enable_motion=False):
        self.enable_motion = enable_motion
        try:
            import rclpy
            from rclpy.context import Context
            from rclpy.node import Node
            from aimdk_msgs.srv import PlayEmoji
            if enable_motion:
                from aimdk_msgs.srv import SetMcPresetMotion, GetMcAction
        except ImportError as exc:
            raise ValueError("AimDK表现后端需要PC2上的rclpy及匹配固件的aimdk_msgs") from exc
        self.ros = rclpy
        self.context = Context()
        rclpy.init(context=self.context)
        self.node = Node("eldercare_presentation", context=self.context)
        self.types = {"emoji": PlayEmoji}
        if enable_motion:
            self.types.update(motion=SetMcPresetMotion, mode=GetMcAction)
        self.clients = {k: self.node.create_client(v, SERVICES[k]) for k, v in self.types.items()}
        self.lock = asyncio.Lock()
        self.last_motion = float("-inf")
        self.face_state = None
        self.face_subscription = None
        try:
            from aimdk_msgs.msg import FaceEmojiStatus
            from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
        except ImportError:
            pass  # Missing observer never permits an uncertain retry.
        else:
            qos = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT,
                             durability=DurabilityPolicy.VOLATILE)
            self.face_subscription = self.node.create_subscription(
                FaceEmojiStatus, "/face_ui_proxy/status", self._on_face_status, qos)

    def _on_face_status(self, msg):
        stamp = msg.header.stamp
        self.face_state = {"priority": msg.priority, "e_id": msg.e_id,
                           "published_ns": stamp.sec * 1_000_000_000 + stamp.nanosec,
                           "seen_at": time.monotonic()}

    async def _wait_display_clear(self, allowed, *, since, timeout=6):
        if getattr(self, "face_subscription", None) is None:
            return False
        deadline = time.monotonic() + timeout
        since_ns = self.node.get_clock().now().nanoseconds
        while time.monotonic() < deadline and allowed():
            self.ros.spin_once(self.node, timeout_sec=0)
            state = self.face_state
            # A fresh event after the explicit rejection is required. Never
            # interpret silence or old volatile status as proof of an idle face.
            if (state and state["seen_at"] >= since
                    and state.get("published_ns", -1) >= since_ns
                    and state["priority"] <= 1):
                return True
            await asyncio.sleep(.01)
        return False

    async def _call(self, kind, req, timeout=None):
        if timeout is None:
            timeout = {"motion": 8, "mode": 3}.get(kind, .6)
        client = self.clients[kind]
        if not client.service_is_ready():
            return None
        future = client.call_async(req)
        deadline = time.monotonic() + timeout
        try:
            while not future.done() and time.monotonic() < deadline:
                self.ros.spin_once(self.node, timeout_sec=0)
                await asyncio.sleep(.005)
            return future.result() if future.done() else None
        finally:
            if not future.done():
                client.remove_pending_request(future)
                future.cancel()

    async def dispatch(self, emotion, gesture, allowed):
        if emotion not in (None, *EMOJI_IDS) or gesture not in (None, *MOTIONS):
            raise ValueError("Unsupported presentation")
        results = []
        pending_emoji = None
        async with self.lock:
            if emotion and allowed():
                req = self.types["emoji"].Request()
                req.emotion_id = EMOJI_IDS[emotion]
                req.mode = 1  # once, never indefinite loop
                req.priority = 1  # never raise priority to cover system display items
                response = await self._call("emoji", req)
                attempts, wait_ms, first_message = 1, 0, ""
                # Only an explicit priority rejection proves no display write
                # was accepted. A timeout or other rejection is never retried.
                message = str(getattr(response, "message", "")) if response is not None else ""
                if gesture is None and _priority_rejected(response):
                    first_message = message[:240]
                    wait_start = time.monotonic()
                    clear = await self._wait_display_clear(allowed, since=wait_start)
                    wait_ms = round((time.monotonic() - wait_start) * 1000)
                    if clear and allowed():
                        attempts = 2
                        response = await self._call("emoji", req)
                receipt = {"kind": "emotion", "name": emotion,
                           "emotion_id": req.emotion_id,
                           "mode": req.mode, "priority": req.priority,
                           "attempts": attempts, "wait_ms": wait_ms,
                           "status": "unknown" if response is None else
                           ("accepted" if response.success else "rejected")}
                if first_message:
                    receipt["initial_message"] = first_message
                    receipt["deferred"] = True
                if response is not None:
                    # This SDK's CommonResponse header is not the success flag.
                    # Keep the actual rejection explanation, not only a boolean.
                    receipt["message"] = str(getattr(response, "message", ""))[:240]
                else:
                    receipt["reason"] = "service_unavailable_or_response_timeout"
                results.append(receipt)
                if gesture is not None and _priority_rejected(response):
                    # Send/check the body plan before waiting for a display slot.
                    # Keep this exact emotion request; never repeat the motion.
                    pending_emoji = (req, receipt, time.monotonic(), message[:240])
            if gesture:
                if not self.enable_motion:
                    results.append({"kind": "gesture", "name": gesture,
                                    "status": "blocked", "reason": "motion_not_enabled"})
                    return results
                status = "blocked"
                if allowed() and time.monotonic() - self.last_motion >= MOTION_COOLDOWN_SECONDS:
                    mode_request = self.types["mode"].Request()
                    from .aimdk_runtime import stamp_request, response_envelope
                    stamp_request(mode_request, self.node.get_clock().now().to_msg())
                    state = await self._call("mode", mode_request)
                    if (state is not None and state.header.code == 0
                            and state.info.action_desc == "STAND_DEFAULT"
                            and state.info.status.value == 100 and allowed()):
                        req = self.types["motion"].Request()
                        req.motion.value, req.area.value = MOTIONS[gesture]
                        req.interrupt = False
                        # Match the installed v1.0 example and the physically
                        # verified one-shot probe. Do not use a future schedule.
                        stamp_request(req, self.node.get_clock().now().to_msg())
                        if hasattr(req, 'play_timestamp'):
                            req.play_timestamp = 0
                        self.last_motion = time.monotonic()
                        response = await self._call("motion", req)
                        status = "unknown" if response is None else (
                            "accepted" if response_envelope(response).header.code == 0 else "rejected")
                receipt = {"kind": "gesture", "name": gesture, "status": status}
                if status in {"accepted", "rejected"}:
                    body = response_envelope(response)
                    receipt.update(code=body.header.code,
                                   task_id=body.task_id,
                                   state=getattr(getattr(body, "state", None), "value", None))
                results.append(receipt)
            if pending_emoji is not None:
                emoji_req, emoji_receipt, since, original_message = pending_emoji
                remaining = 6 - (time.monotonic() - since)
                clear = False
                if remaining > 0 and allowed():
                    clear = await self._wait_display_clear(allowed, since=since, timeout=remaining)
                emoji_receipt.update(deferred=True, initial_message=original_message,
                    wait_ms=round((time.monotonic() - since) * 1000),
                    coordination_phase="after_motion")
                if clear and allowed():
                    response = await self._call("emoji", emoji_req)
                    emoji_receipt.update(attempts=2, status="unknown" if response is None else
                                         ("accepted" if response.success else "rejected"))
                    if response is not None:
                        emoji_receipt["message"] = str(getattr(response, "message", ""))[:240]
                    else:
                        emoji_receipt.pop("message", None)
                        emoji_receipt["reason"] = "service_unavailable_or_response_timeout"
                elif remaining <= 0:
                    emoji_receipt["reason"] = "display_deadline_elapsed_after_motion"
        return results

    def close(self):
        self.node.destroy_node()
        if self.context.ok():
            self.ros.shutdown(context=self.context)
