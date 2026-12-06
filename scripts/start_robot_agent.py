"""Single full Agent entry; no native mode changes and no implicit motion writes."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'vendor'), str(ROOT), str(ROOT / 'scripts')]


def build_arguments(voice_only=False, stream='auto', extra=(), state_dir=None, motion=True):
    state = Path(state_dir) if state_dir else ROOT
    logs = state / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    session = datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + str(os.getpid())
    args = ['--transport', 'aimdk', '--enable-robot-audio', '--competition-mode',
            '--health-semantic', 'model', '--llm-model', 'doubao-seed-2-0-mini-260428',
            '--presentation-backend', 'none' if voice_only else 'aimdk',
            '--mic-stream-id', str(stream), '--vad-idle-seconds', '1.5',
            '--aimdk-streaming-asr', '--dining-feedback-records',
            str(state / 'data/dining_feedback.jsonl'),
            '--log-file', str(logs / ('autonomy_' + session + '.log')),
            '--metrics-file', str(logs / ('autonomy_' + session + '_metrics.json'))]
    if not voice_only:
        args += ['--enable-robot-presentation']
        if motion:
            args += ['--enable-robot-motion']
    return args + list(extra)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--confirm-only-voice', action='store_true',
                   help='Operator confirms actual only_voice setup; does not set robot mode')
    p.add_argument('--voice-only', action='store_true', help='Run audio without face or body outputs')
    p.add_argument('--allow-partial', action='store_true', help='Explicitly permit missing face/motion adapters; report degraded features')
    p.add_argument('--mic-stream-id', default='auto')
    p.add_argument('--state-dir', type=Path, help='Persistent logs and feedback directory')
    args, extra = p.parse_known_args(argv)
    if args.confirm_only_voice:
        os.environ['X2_ONLY_VOICE_CONFIRMED'] = '1'
    if os.environ.get('X2_ONLY_VOICE_CONFIRMED') != '1':
        p.error('先完成only_voice设置和原生Agent恢复，再加 --confirm-only-voice')
    from x2_agent.config import load_env
    load_env()
    if args.mic_stream_id == 'auto':
        # The new launcher explicitly requests real discovery, even if an old
        # session still exports the 2026-12-05 profile override.
        os.environ.pop('X2_AUDIO_PROFILE_OVERRIDE', None)
    motion = True
    if args.allow_partial and not args.voice_only:
        import aimdk_msgs.srv as services
        from x2_agent.aimdk_runtime import presentation_support
        support = presentation_support(services)
        args.voice_only = not support['emotion']
        motion = support['motion']
        print('允许部分能力运行：' + str(support), flush=True)
    os.environ.setdefault('DOUBAO_ASR_HOTWORDS', '["灵犀"]')
    os.environ.setdefault('DOUBAO_SPEECH_TLS', '1.2')
    os.chdir(ROOT)
    sys.argv = ['scripts/run_robot_agent.py'] + build_arguments(
        args.voice_only, args.mic_stream_id, extra, args.state_dir, motion=motion)
    print('完整启动入口：TLS=' + os.environ['DOUBAO_SPEECH_TLS'] +
          '；麦流=' + args.mic_stream_id + '；原生Agent需保持运行', flush=True)
    runpy.run_path(str(ROOT / 'scripts/run_robot_agent.py'), run_name='__main__')


if __name__ == '__main__':
    main()
