"""Validate the application's dependency ABI, independently of SDK labels."""
import json
from pathlib import Path
import platform
import sys


def environment_problems(root, system=None, machine=None, python=None):
    system = platform.system() if system is None else system
    machine = platform.machine() if machine is None else machine
    python = sys.version_info[:2] if python is None else python
    machine = {"arm64": "aarch64", "AMD64": "x86_64"}.get(machine, machine)
    errors = []
    if system != "Linux":
        errors.append("robot ROS adapter requires Linux")
    if python < (3, 10):
        errors.append("application requires Python >=3.10")
    manifest = Path(root) / 'bundle_manifest.json'
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding='utf-8'))
        # Old bundles were always CPython3.10/aarch64. They remain pinned.
        target_python = data.get('python_version', '3.10')
        target_arch = data.get('architecture', 'aarch64')
        if '.'.join(map(str, python)) != target_python or machine != target_arch:
            errors.append('bundle ABI mismatch: built for Python %s/%s; rebuild matching wheels' %
                          (target_python, target_arch))
    return errors
