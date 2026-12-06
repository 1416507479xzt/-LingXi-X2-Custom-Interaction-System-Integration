import unittest
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from x2_agent.aimdk_runtime import (profile_from_version, verify_audio_interfaces,
                                    detect_profile, initialize_audio_ros)
from x2_agent.agent_config import AgentConfig


class RuntimeProfileTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ)
        self.env.start()
        self.addCleanup(self.env.stop)
        os.environ.pop("X2_AUDIO_PROFILE_OVERRIDE", None)

    def test_field_override_uses_observed_stream_not_sdk_label(self):
        os.environ["X2_AUDIO_PROFILE_OVERRIDE"] = "1.0.0"
        with self.assertWarnsRegex(RuntimeWarning, "跳过 SDK"):
            profile = profile_from_version("aimdk v0.0.0-g14fe2e8")
        self.assertEqual(profile.built_in_mic_stream_id, 1)

    def test_explicit_profile_can_work_without_version_file(self):
        os.environ["X2_AUDIO_PROFILE_OVERRIDE"] = "1.0.0"
        with patch.object(Path, "read_text", side_effect=FileNotFoundError):
            with self.assertWarns(RuntimeWarning):
                self.assertEqual(detect_profile().built_in_mic_stream_id, 1)

    def test_missing_version_without_override_uses_capabilities(self):
        with patch.object(Path, "read_text", side_effect=FileNotFoundError):
            self.assertEqual(detect_profile().built_in_mic_stream_id, 'auto')

    def test_invalid_override_is_rejected_even_with_known_sdk(self):
        os.environ["X2_AUDIO_PROFILE_OVERRIDE"] = "0.0.0"
        with self.assertRaisesRegex(ValueError, "必须"):
            profile_from_version("aimdk v1.0.0-ga424add")

    def test_audio_init_leaves_sigint_to_asyncio_for_focus_cleanup(self):
        ros = Mock()
        ros.ok.return_value = False
        option = object()
        signals = SimpleNamespace(SignalHandlerOptions=SimpleNamespace(NO=option))
        with patch.dict("sys.modules", {"rclpy.signals": signals}):
            initialize_audio_ros(ros)
        ros.init.assert_called_once_with(signal_handler_options=option)

    def test_audio_init_does_not_reinitialize_existing_ros_context(self):
        ros = Mock()
        ros.ok.return_value = True
        initialize_audio_ros(ros)
        ros.init.assert_not_called()

    def test_known_versions_do_not_guess_actual_microphone(self):
        self.assertEqual(profile_from_version("aimdk v1.0.0-ga424add").built_in_mic_stream_id, 'auto')
        self.assertEqual(profile_from_version("aimdk v1.1.0-g1234567").built_in_mic_stream_id, 'auto')

    def test_unknown_version_is_metadata_not_startup_blocker(self):
        profile = profile_from_version("aimdk v1.2.0-g1234567")
        self.assertEqual(profile.version, '1.2.0')
        self.assertEqual(profile.built_in_mic_stream_id, 'auto')

    def test_missing_ros_audio_field_fails_closed(self):
        def fake_type(name, fields):
            return type(name, (), {"get_fields_and_field_types":
                       classmethod(lambda cls: {key: "type" for key in fields})})
        processed = fake_type("Processed", {"stream_id", "audio_vad_state"})
        playback = fake_type("Playback", {"stamps", "info", "data", "pkg_name", "token_id"})
        request = fake_type("Request", {"request", "focus_requester"})
        response = fake_type("Response", {"reponse", "focus_response"})
        service = type("Service", (), {"Request": request, "Response": response})
        with self.assertRaisesRegex(ValueError, "audio_data"):
            verify_audio_interfaces(processed, playback, service, service)

    def test_default_mic_is_auto(self):
        config = AgentConfig(speech_key="test", ark_key="test")
        self.assertEqual(config.mic_stream_id, "auto")


if __name__ == "__main__":
    unittest.main()
