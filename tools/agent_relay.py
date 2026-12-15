"""Runs one Studio agent command and streams its output line by line into the agent log.
Agent CLIs (OpenCode...) only print live when their stdout is a pipe, not a file — this relay holds the pipe, so the
Studio window can be closed or updated without killing the agent.

  pythonw agent_relay.py <log file> <command file>      (the command file holds one full command line)
Exit code = the agent's exit code; the log ends with '===== exit N at HH:MM:SS ====='."""
import os
import subprocess
import sys
import time

log, cmdfile = sys.argv[1], sys.argv[2]
inner = open(cmdfile, encoding="utf-8-sig").read().strip()


def write(text: str):
    for _ in range(5):
        try:
            with open(log, "a", encoding="utf-8", newline="") as f: f.write(text)
            return
        except OSError: time.sleep(0.2)


p = subprocess.Popen('cmd.exe /d /s /c "' + inner + '"', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                     cwd=os.getcwd(), creationflags=0x08000000)
for raw in iter(p.stdout.readline, b""):
    write(raw.decode("utf-8", "replace").rstrip("\r\n") + "\r\n")
rc = p.wait()
write(f"===== exit {rc} at {time.strftime('%H:%M:%S')} =====\r\n")
sys.exit(rc)
