"""Load bundled Linux dependencies and start the shared Agent on X2 PC2.

Requires deliberate confirmation that native interaction has been switched
to only_voice. This file never changes that mode itself.
"""

import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vendor"))
sys.path.insert(0, str(ROOT))


def main():
    if os.environ.get("X2_ONLY_VOICE_CONFIRMED") != "1":
        raise SystemExit("未确认机器人已按官方流程切换到 only_voice；拒绝启动真机语音输出")
    transport_values = [sys.argv[index + 1] for index, value in enumerate(sys.argv[:-1])
                        if value == "--transport"]
    transport_values += [value.split("=", 1)[1] for value in sys.argv[1:]
                         if value.startswith("--transport=")]
    if transport_values != ["aimdk"]:
        raise SystemExit("此入口只用于 --transport aimdk")
    from robot_preflight import main as preflight
    if preflight() != 0:
        raise SystemExit("真机预检未通过；Agent 未启动")
    if '--enable-robot-presentation' in sys.argv or '--enable-robot-motion' in sys.argv:
        import aimdk_msgs.srv as services
        from x2_agent.aimdk_runtime import presentation_support
        support = presentation_support(services)
        if '--enable-robot-presentation' in sys.argv and not support['emotion']:
            raise SystemExit('此SDK的表情接口尚未适配；使用统一入口 --allow-partial 或 --voice-only')
        if '--enable-robot-motion' in sys.argv and not support['motion']:
            raise SystemExit('此SDK的动作接口尚未适配；使用统一入口 --allow-partial 或 --voice-only')
    from x2_agent.agent import main as agent_main
    agent_main()


if __name__ == "__main__":
    main()
