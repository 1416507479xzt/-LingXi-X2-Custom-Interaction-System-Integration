"""Exercise the field failure: Python imports succeed but native ROS support fails."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
BASH = ('C:/Program Files/Git/bin/bash.exe' if os.name == 'nt' else shutil.which('bash'))


@unittest.skipUnless(BASH and Path(BASH).is_file(), 'Bash unavailable')
class BootstrapTests(unittest.TestCase):
    def run_bootstrap(self, has_library):
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory) / 'sdk'
            packages = sdk / 'local/lib/python3.10/dist-packages'
            (packages / 'aimdk_msgs').mkdir(parents=True)
            (packages / 'aimdk_msgs/__init__.py').touch()
            (packages / 'rclpy.py').touch()
            lib = sdk / 'lib'
            lib.mkdir()
            if has_library:
                (lib / 'libaimdk_msgs__rosidl_generator_py.so').touch()
            # Stand-in for the native loader. No actual hardware or ROS writes.
            (packages / 'rosidl_generator_py.py').write_text(
                'import os\n'
                'from pathlib import Path\n'
                'def import_type_support(name):\n'
                '    expected = os.environ["TEST_LIBRARY_DIR"]\n'
                '    found = Path(expected) / "libaimdk_msgs__rosidl_generator_py.so"\n'
                '    paths = os.environ.get("LD_LIBRARY_PATH", "").split(os.pathsep)\n'
                '    if not found.is_file() or expected not in paths:\n'
                '        raise ImportError("native library missing")\n', encoding='utf-8')
            env = {**os.environ, 'X2_PYTHON': Path(sys.executable).as_posix(),
                   'X2_SDK_DIR': sdk.as_posix(), 'X2_ENV_SETUP': '', 'X2_AIMDK_SETUP': '',
                   'PYTHONPATH': packages.as_posix(), 'LD_LIBRARY_PATH': '',
                   'TEST_LIBRARY_DIR': str(lib), 'MSYS2_ENV_CONV_EXCL': 'PYTHONPATH;LD_LIBRARY_PATH;TEST_LIBRARY_DIR'}
            return subprocess.run([BASH, '-c', 'source "$1"', 'test',
                                   (ROOT / 'scripts/bootstrap_robot_env.sh').as_posix()],
                                  env=env, capture_output=True, text=True, timeout=20)

    def test_prebuilt_native_library_is_discovered_after_python_import(self):
        result = self.run_bootstrap(True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('AimDK native library path', result.stdout)

    def test_missing_native_library_stops_bootstrap(self):
        result = self.run_bootstrap(False)
        self.assertEqual(result.returncode, 20, result.stderr)
        self.assertIn('native type support unavailable', result.stderr)
