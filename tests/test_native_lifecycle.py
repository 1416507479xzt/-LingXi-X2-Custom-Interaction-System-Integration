"""Exercise lifecycle decisions with fake processes/EM, never a robot."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from x2_agent.native_mode import response_accepted

ROOT = Path(__file__).resolve().parents[1]
BASH = (str(Path('C:/Program Files/Git/bin/bash.exe')) if os.name == 'nt'
        else shutil.which('bash'))


class ModeResponseTests(unittest.TestCase):
    def test_response_header_success_is_required(self):
        self.assertTrue(response_accepted('requester: making request\nresponse:\nResponse(header=CommonResponse(header=ResponseHeader(code=0)))'))
        self.assertFalse(response_accepted('requester: making request code=0'))
        self.assertFalse(response_accepted('response:\nResponse(header=ResponseHeader(code=1))'))

    def test_unknown_response_does_not_trigger_restart(self):
        self.assertFalse(response_accepted('response:\nResponse(success=True)'))
        self.assertFalse(response_accepted('response:\nResponse(code=0, nested=Header(code=2))'))


@unittest.skipUnless(BASH and Path(BASH).is_file(), 'Bash unavailable')
class NativeLifecycleTests(unittest.TestCase):
    def run_controller(self, mode, initial='11', **settings):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'state').write_text(initial)
            tools = {
                'ps': '''#!/usr/bin/env bash
if [[ "$1" == -p ]]; then
    for pid in $(cat "$STATE"); do [[ "$pid" == "$2" ]] && { echo Agent; exit 0; }; done
    exit 1
fi
if [[ "$*" == *pid,ppid* ]]; then echo 'PID PPID STARTED ELAPSED COMMAND'; fi
for pid in $(cat "$STATE"); do echo "$pid Agent"; done
''',
                'aima': '''#!/usr/bin/env bash
echo "$*" >> "$CALLS"
if [[ "$2" == stop-app ]]; then
    [[ "${FAIL_STOP:-0}" == 1 ]] && exit 1
    [[ "${KEEP_OLD:-0}" == 1 ]] && exit 0
    if [[ "${AUTO_START:-0}" == 1 ]]; then echo 22 > "$STATE"; else : > "$STATE"; fi
else
    echo 22 > "$STATE"
fi
exit 0
''',
                'sleep': '#!/usr/bin/env bash\nexit 0\n',
            }
            for name, text in tools.items():
                p = root / name
                p.write_text(text, encoding='utf-8', newline='\n')
                p.chmod(0o755)
            env = {**os.environ, 'FAKEBIN': root.as_posix(),
                   'STATE': (root / 'state').as_posix(),
                   'CALLS': (root / 'calls').as_posix(),
                   'SCRIPT': (ROOT / 'scripts/native_agent_control.sh').as_posix(),
                   **settings}
            command = 'if command -v cygpath >/dev/null; then FAKEBIN=$(cygpath -u "$FAKEBIN"); fi; export PATH="$FAKEBIN:$PATH"; bash "$SCRIPT" "$1"'
            result = subprocess.run([BASH, '-c', command, 'test', mode], env=env,
                                    capture_output=True, text=True, timeout=10)
            calls = (root / 'calls').read_text().splitlines() if (root / 'calls').exists() else []
            return result, calls

    def test_status_does_not_write(self):
        result, calls = self.run_controller('status')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, [])

    def test_ensure_existing_does_not_restart(self):
        result, calls = self.run_controller('ensure')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, [])

    def test_missing_agent_is_started_exactly_once(self):
        result, calls = self.run_controller('ensure', '')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ['em start-app agent'])

    def test_auto_start_after_stop_prevents_duplicate_start(self):
        result, calls = self.run_controller('restart', AUTO_START='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ['em stop-app agent'])

    def test_manual_start_after_confirmed_exit(self):
        result, calls = self.run_controller('restart')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ['em stop-app agent', 'em start-app agent'])

    def test_failed_stop_or_old_pid_never_triggers_start(self):
        for setting in ['FAIL_STOP', 'KEEP_OLD']:
            result, calls = self.run_controller('restart', **{setting: '1'})
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(calls, ['em stop-app agent'])


if __name__ == '__main__':
    unittest.main()
