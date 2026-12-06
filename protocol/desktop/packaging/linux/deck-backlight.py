#!/usr/bin/env python3
"""Restore internal panel brightness even if the sandboxed Nightjar exits unexpectedly."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time


def target(maximum):
    return max(1, (maximum + 50) // 100)


def panel():
    for device in sorted(Path('/sys/class/backlight').glob('amdgpu_bl*')):
        if 'eDP-' in str(device.resolve()) and os.access(device / 'brightness', os.W_OK):
            return device
    return None


def run(command):
    device = panel()
    if device is None:
        return subprocess.call(command)
    brightness = device / 'brightness'
    with tempfile.TemporaryDirectory(dir=os.environ['XDG_RUNTIME_DIR'], prefix='nightjar-backlight-') as directory:
        marker = Path(directory) / 'pc-control'
        args = command[:3] + [f'--filesystem={directory}', f'--env=NIGHTJAR_PC_CONTROL_MARKER={marker}'] + command[3:]
        child = subprocess.Popen(args)
        saved = None
        dimmed = None

        def stop(signum, _frame):
            if child.poll() is None:
                child.send_signal(signum)

        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        try:
            while child.poll() is None:
                try:
                    current = int(brightness.read_text())
                    if marker.exists() and saved is None:
                        saved = current
                        dimmed = min(current, target(int((device / 'max_brightness').read_text())))
                        brightness.write_text(str(dimmed))
                    elif not marker.exists() and saved is not None:
                        if current == dimmed:
                            brightness.write_text(str(saved))
                        saved = dimmed = None
                except (OSError, ValueError) as exc:
                    print(f'Nightjar backlight: {exc}', file=sys.stderr)
                time.sleep(0.15)
        finally:
            if saved is not None:
                try:
                    if int(brightness.read_text()) == dimmed:
                        brightness.write_text(str(saved))
                except (OSError, ValueError) as exc:
                    print(f'Nightjar backlight restore: {exc}', file=sys.stderr)
        return child.returncode


if __name__ == '__main__':
    sys.exit(run(sys.argv[1:]))
