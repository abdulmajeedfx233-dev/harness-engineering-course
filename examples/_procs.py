"""Count our own server programs that are running. Only a number is returned, never a list.

This PC runs many other programs, so nothing but our own module names is looked at, and
nothing but the count leaves this file. On Windows the course's Python starts a second
process for every program (a launcher), so a server is counted once: a process whose parent
is not also one of ours."""
import os
import subprocess

OURS = ("agent.mcp.server_shop", "examples._bad_server", "examples._slow_server",
        "examples._warehouse_server", "examples._spy_server")
WINDOWS = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object "
           "{ \"$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.CommandLine)\" }")


def table():
    """(pid, parent, command line) of the Python programs on this PC. Never printed."""
    if os.name == "nt":
        words = ["powershell", "-NoProfile", "-Command", WINDOWS]
        sep = "\t"
    else:
        words, sep = ["ps", "-eo", "pid=,ppid=,args="], None
    out = subprocess.run(words, capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stdout
    rows = []
    for row in out.splitlines():
        parts = row.split(sep, 2) if sep else row.split(None, 2)
        if len(parts) == 3 and parts[0].strip().isdigit():
            rows.append((int(parts[0]), int(parts[1]), parts[2]))
    return rows


def running(needles=OURS):
    """How many of our server programs are running now."""
    ours = {pid: parent for pid, parent, command in table()
            if any(name in command for name in needles)}
    return sum(1 for parent in ours.values() if parent not in ours)
