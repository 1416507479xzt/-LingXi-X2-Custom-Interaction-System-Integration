"""Read-only interface/graph report. No audio recording, mode or motion writes."""
import argparse
import importlib
import json
import os
import platform
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'vendor'), str(ROOT)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seconds', type=float, default=3)
    args = p.parse_args()
    if not 1 <= args.seconds <= 30:
        p.error('--seconds must be 1..30')
    from x2_agent.aimdk_runtime import detect_profile
    report = {'sdk_label': detect_profile().version,
              'python': platform.python_version(), 'architecture': platform.machine(),
              'interfaces': {}}
    for kind, names in {
        'msg': ['ProcessedAudioOutput', 'AudioPlayback', 'FocusResponse'],
        'srv': ['RequestAudioFocus', 'AbandonAudioFocus', 'PlayEmoji',
                'GetMcAction', 'SetMcPresetMotion', 'SetAgentPropertiesRequest'],
    }.items():
        module = importlib.import_module('aimdk_msgs.' + kind)
        for name in names:
            typ = getattr(module, name, None)
            if typ is None:
                report['interfaces'][name] = {'supported': False}
            else:
                ros_type = typ.Request if kind == 'srv' else typ
                report['interfaces'][name] = {
                    'supported': True, 'fields': ros_type.get_fields_and_field_types()}
    import rclpy
    from rclpy.context import Context
    from rclpy.node import Node
    from rclpy.signals import SignalHandlerOptions
    context = Context()
    rclpy.init(context=context, signal_handler_options=SignalHandlerOptions.NO)
    node = Node('eldercare_capabilities', context=context)
    try:
        until = time.monotonic() + args.seconds
        while time.monotonic() < until:
            rclpy.spin_once(node, timeout_sec=.1)
        report['audio_topics'] = [(n, t) for n, t in node.get_topic_names_and_types()
                                  if any('Audio' in typ or 'FaceEmoji' in typ for typ in t)]
        report['services'] = [(n, t) for n, t in node.get_service_names_and_types()
                               if any(word in n for word in ('AudioFocus', 'PlayEmoji', 'McAction', 'McPresetMotion', 'AgentProperties'))]
        report['note'] = 'Types and graph only; publisher presence is not actual audio readiness.'
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        node.destroy_node()
        rclpy.shutdown(context=context)


if __name__ == '__main__':
    main()
