"""Conservative check of ros2 CLI's mode-service response, not actual mode proof."""
import re


def response_accepted(output):
    sections = re.split(r'(?m)^\s*response:\s*', output, maxsplit=1)
    if len(sections) != 2:
        return False
    codes = re.findall(r'\bcode\s*[:=]\s*(-?\d+)', sections[1])
    return bool(codes) and all(int(code) == 0 for code in codes)
