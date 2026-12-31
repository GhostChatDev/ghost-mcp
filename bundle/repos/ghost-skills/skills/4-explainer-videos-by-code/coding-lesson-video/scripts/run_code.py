#!/usr/bin/env python3
"""Run the lesson's code, so that the video never shows a result that is not true.

  python3 run_code.py demo OUT_FOLDER       runs three small programs and checks what comes back
  from run_code import prints, values       prints("python", code)   values(code, 4, ["p", "total"])

Python with this Python, "js" with node; in an empty folder that is thrown away, 5 seconds at most. It is no safe cage:
run only code that you wrote or read.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile

COMMAND = {"python": [sys.executable, "-I", "-c"], "js": ["node", "-e"]}
TRACE = """import sys, json
want, names, src = int(sys.argv[1]), sys.argv[2].split(','), sys.argv[3]
rows, last = [], [0]
def trace(frame, event, arg):
    if frame.f_code.co_filename != 'lesson': return None
    if last[0] == want and event in ('line', 'return'):
        rows.append([repr(frame.f_locals.get(n, frame.f_globals.get(n))) for n in names])
    last[0] = frame.f_lineno if event == 'line' else 0
    return trace
code, screen = compile(src, 'lesson', 'exec'), sys.stdout
sys.stdout = open('printed', 'w')
sys.settrace(trace); exec(code, {}); sys.settrace(None)
screen.write(json.dumps(rows))"""


def _run(command):
    if not shutil.which(command[0]):
        sys.exit(f"WRONG: {command[0]} is not here, so the results cannot be proved")
    with tempfile.TemporaryDirectory() as empty:
        try:
            return subprocess.run(command, cwd=empty, capture_output=True, text=True, timeout=5)
        except subprocess.TimeoutExpired:
            sys.exit("WRONG: the lesson's code runs longer than 5 seconds")


def prints(language, code):
    """What the program prints; if it stops with an error, the line that names the error."""
    if language not in COMMAND:
        sys.exit(f"WRONG: \"{language}\" cannot be run here; use --no-run and tell the viewer's teacher that nobody checked it")
    r = _run(COMMAND[language] + [code])
    if r.returncode == 0:
        return r.stdout.strip()
    return next((line for line in reversed(r.stderr.splitlines()) if re.match(r"\w*(Error|Exception)", line)), r.stderr.strip()[-80:])


def values(code, line, names):
    """The values of these names each time that line has just run (Python only)."""
    r = _run(COMMAND["python"] + [TRACE, str(line), ",".join(names), code])
    if r.returncode:
        sys.exit("WRONG: " + r.stderr.strip()[-300:])
    return json.loads(r.stdout)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "demo":
        sys.exit(__doc__)
    loop = "t = 0\nfor p in [4, 7]:\n    t += p\nprint(t)"
    got = [prints("python", loop), prints("python", "print(1 / 0)"), values(loop, 3, ["p", "t"])]
    if got != ["11", "ZeroDivisionError: division by zero", [["4", "4"], ["7", "11"]]]:
        sys.exit(f"WRONG: {got}")
    print("GOOD: result, error and watched values are right:", got)
