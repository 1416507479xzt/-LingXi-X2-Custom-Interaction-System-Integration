import asyncio
import json
import os
from pathlib import Path
import ssl
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from x2_agent.audio_discovery import StreamDiscovery, select_audio_topic
from x2_agent.deployment import environment_problems
from x2_agent.speech_connection import connection_options, connect_speech, speech_session
from x2_agent.aimdk_runtime import response_envelope, stamp_request, presentation_support
from scripts.start_robot_agent import build_arguments
from scripts.build_robot_bundle import target_abi
from x2_agent.aimdk_transport import AimdkLocalTransport
from x2_agent.aimdk_streaming import StreamingVadInput
from x2_agent.aimdk_audio import VadAssembler
from x2_agent.gateway import T
import time


class SpeechConnectionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop('DOUBAO_SPEECH_TLS', None)
        os.environ.pop('DOUBAO_SPEECH_CONNECT_RETRIES', None)

    def test_default_tls12_keeps_hostname_and_certificate_validation(self):
        context = connection_options('wss://example.com/asr')['ssl']
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertEqual(context.maximum_version, ssl.TLSVersion.TLSv1_2)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_auto_tls_does_not_enable_legacy_protocols(self):
        os.environ['DOUBAO_SPEECH_TLS'] = 'auto'
        context = connection_options('wss://example.com/asr')['ssl']
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertNotEqual(context.maximum_version, ssl.TLSVersion.TLSv1_2)

    def test_plaintext_only_allowed_for_local_simulators(self):
        self.assertEqual(connection_options('ws://127.0.0.1:1234'), {})
        for url in ['ws://example.com', 'ws://localhost.example.com', 'https://example.com']:
            with self.assertRaises(ValueError):
                connection_options(url)

    async def test_bounded_retry_only_opens_connection(self):
        expected = object()
        connect = AsyncMock(side_effect=[EOFError('closed'), OSError('offline'), expected])
        with patch('x2_agent.speech_connection.websockets.connect', connect), \
                patch('x2_agent.speech_connection.asyncio.sleep', new_callable=AsyncMock) as sleep:
            self.assertIs(await connect_speech('wss://example.com'), expected)
        self.assertEqual(connect.await_count, 3)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [.5, 1.0])

    async def test_authentication_and_certificate_errors_are_not_retried(self):
        unauthorized = RuntimeError('unauthorized')
        unauthorized.response = SimpleNamespace(status_code=401)
        for error in [unauthorized, ssl.SSLCertVerificationError('invalid certificate')]:
            connect = AsyncMock(side_effect=error)
            with patch('x2_agent.speech_connection.websockets.connect', connect):
                with self.assertRaises(type(error)):
                    await connect_speech('wss://example.com')
            self.assertEqual(connect.await_count, 1)

    async def test_error_after_upload_does_not_replay_audio(self):
        manager = SimpleNamespace(__aenter__=AsyncMock(return_value=object()),
                                  __aexit__=AsyncMock(return_value=False))
        connect = Mock(return_value=manager)
        with patch('x2_agent.speech_connection.websockets.connect', connect):
            with self.assertRaisesRegex(OSError, 'after upload'):
                async with speech_session('wss://example.com'):
                    raise OSError('after upload')
        self.assertEqual(connect.call_count, 1)
        manager.__aexit__.assert_awaited_once()

    async def test_cancelled_connection_is_not_retried(self):
        connect = AsyncMock(side_effect=asyncio.CancelledError)
        with patch('x2_agent.speech_connection.websockets.connect', connect):
            with self.assertRaises(asyncio.CancelledError):
                await connect_speech('wss://example.com')
        self.assertEqual(connect.await_count, 1)


class AudioDiscoveryTests(unittest.TestCase):
    def test_actual_stream_and_first_utterance_are_preserved(self):
        discovery = StreamDiscovery()
        discovery.feed(1, 1, b'12', 10)
        discovery.feed(1, 2, b'34', 10.1)
        discovery.feed(1, 3, b'56', 10.2)
        self.assertIsNone(discovery.select(10.5))
        self.assertEqual(discovery.select(11), 1)
        self.assertEqual(b''.join(f[2] for f in discovery.frames), b'123456')

    def test_multiple_streams_require_explicit_choice(self):
        d = StreamDiscovery()
        d.feed(0, 1, b'12', 0)
        d.feed(1, 1, b'34', .1)
        with self.assertRaisesRegex(ValueError, '多路'):
            d.select(2)

    def test_no_audio_is_not_mistaken_for_a_valid_stream(self):
        d = StreamDiscovery()
        d.feed(1, 3, b'', 0)
        self.assertIsNone(d.select(30))

    def test_buffer_and_alignment_limits_are_kept(self):
        for data in [b'1', b'123456']:
            with self.assertRaises(ValueError):
                StreamDiscovery(max_bytes=4).feed(1, 1, data)

    def test_renamed_topic_can_be_selected_by_exact_message_type(self):
        topics = [('/vendor/new_vad', ['aimdk_msgs/msg/ProcessedAudioOutput'])]
        self.assertEqual(select_audio_topic(topics), '/vendor/new_vad')
        with self.assertRaises(ValueError):
            select_audio_topic(topics + [('/other/vad', topics[0][1])])
        self.assertEqual(select_audio_topic(topics, '/manual/vad'), '/manual/vad')


class TransportDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    def transport(self):
        t = AimdkLocalTransport.__new__(AimdkLocalTransport)
        t._closed = False
        t._speaking = False
        t._first_input = False
        t._input_ready = False
        t._input_timeout = 30
        t._started_at = time.monotonic()
        t._discovery = StreamDiscovery(window=0)
        t.collector = VadAssembler(stream_id=0)
        t._live_frames = asyncio.Queue()
        t._live = StreamingVadInput(t._emit_live, stream_id=0)
        t.ros = SimpleNamespace(ok=Mock(side_effect=[True, False]), spin_once=Mock())
        t.node = object()
        t._explicit_topic = None
        return t

    async def test_first_utterance_reaches_asr_after_real_stream_selection(self):
        t = self.transport()
        for state, data in [(1, b'12'), (2, b'34'), (3, b'56')]:
            t._on_audio(SimpleNamespace(stream_id=1, audio_vad_state=SimpleNamespace(value=state), audio_data=data))
        await t._spin()
        self.assertTrue(t._input_ready)
        self.assertEqual(t._live.stream_id, 1)
        frames = list(t._live_frames._queue)
        self.assertEqual(frames[0]['type'], T['a_start'])
        self.assertEqual(frames[-1]['type'], T['a_commit'])
        self.assertEqual(frames[-1]['pcmBytes'], 6)

    async def test_ambiguous_streams_propagate_error_to_agent_without_upload(self):
        t = self.transport()
        for stream in (0, 1):
            t._on_audio(SimpleNamespace(stream_id=stream, audio_vad_state=SimpleNamespace(value=1), audio_data=b'12'))
        await t._spin()
        frame = t._live_frames.get_nowait()
        self.assertIn('_input_error', frame)
        self.assertTrue(t._live_frames.empty())

    async def test_multiple_publishers_are_not_mixed_even_with_same_stream_id(self):
        t = self.transport()
        t._audio_topic = '/agent/process_audio_output'
        t.node = SimpleNamespace(get_publishers_info_by_topic=lambda _: [object(), object()])
        await t._spin()
        self.assertIn('_input_error', t._live_frames.get_nowait())
        t.ros.spin_once.assert_not_called()

    async def test_unknown_callback_layout_error_is_propagated_not_left_waiting(self):
        t = self.transport()
        t.ros.spin_once.side_effect = AttributeError('unknown audio layout')
        await t._spin()
        self.assertIn('unknown audio layout', t._live_frames.get_nowait()['_input_error'])


class AdapterAndDeliveryTests(unittest.TestCase):
    def test_bundle_abi_is_checked_even_when_sdk_label_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'bundle_manifest.json').write_text(json.dumps({
                'python_version': '3.10', 'architecture': 'aarch64'}))
            self.assertEqual(environment_problems(root, 'Linux', 'arm64', (3, 10)), [])
            self.assertTrue(environment_problems(root, 'Linux', 'aarch64', (3, 11)))
            self.assertTrue(environment_problems(root, 'Linux', 'x86_64', (3, 10)))

    def test_source_deployment_is_not_artificially_pinned_to_python310(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(environment_problems(root, 'Linux', 'aarch64', (3, 12)), [])
            self.assertTrue(environment_problems(root, 'Linux', 'aarch64', (3, 9)))

    def test_corrected_and_historical_response_spelling(self):
        body = object()
        for spelling in ['response', 'reponse']:
            self.assertIs(response_envelope(SimpleNamespace(**{spelling: body})), body)

    def test_known_timestamp_layouts_and_unknown_layout_rejection(self):
        for request in [SimpleNamespace(header=SimpleNamespace(stamp=None)),
                        SimpleNamespace(request=SimpleNamespace(header=SimpleNamespace(stamp=None)))]:
            stamp_request(request, 'now')
            header = getattr(request, 'request', request).header
            self.assertEqual(header.stamp, 'now')
        with self.assertRaises(ValueError):
            stamp_request(SimpleNamespace(unknown=None), 'now')

    def test_missing_presentation_adapters_are_not_claimed_supported(self):
        self.assertEqual(presentation_support(SimpleNamespace()), {'emotion': False, 'motion': False})

    def test_single_entry_includes_complete_flags_and_explicit_voice_only(self):
        with tempfile.TemporaryDirectory() as root:
            args = build_arguments(state_dir=root)
            self.assertIn('--enable-robot-motion', args)
            self.assertIn('--enable-robot-presentation', args)
            self.assertEqual(args[args.index('--mic-stream-id') + 1], 'auto')
            voice = build_arguments(voice_only=True, state_dir=root)
            self.assertNotIn('--enable-robot-motion', voice)
            self.assertNotIn('--enable-robot-presentation', voice)

    def test_dependency_targets_have_explicit_abis(self):
        self.assertEqual(target_abi('3.11', 'aarch64'), 'cp311')
        with self.assertRaises(ValueError):
            target_abi('3.8', 'aarch64')


if __name__ == '__main__':
    unittest.main()
