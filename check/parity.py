#!/usr/bin/env python3
"""Check that a command tells people and agents the same thing.

Runs one command four ways (pipe, terminal, terminal as an agent, --json) and
compares the results. FAIL is a broken rule. "look" is something only a person
can judge. The command must be safe to run four times, have all its input,
finish within 20 seconds and show no live progress.

    parity.py [--ignore PATH]... -- COMMAND [ARG...]

--ignore skips one JSON path, such as durationMs or items[].id. Use it for a
value that is not a decision fact, or that you checked is only rounded or
written differently in the text.

Needs Python 3.9 or later on macOS or Linux, and nothing else.
"""
import argparse
import collections
import fcntl
import json
import os
import pty
import re
import signal
import struct
import subprocess
import sys
import termios
import threading

LIMIT = 20
ESCAPES = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[ -/]+[0-~]|[0-Z\\^-~])")
MOVES = re.compile(r"\x1b(?:\[[0-?]*[A-HJKSTfsu]|[78cDEM])|\r(?![\r\n])")
AGENT_VARIABLES = ("AI_AGENT", "CLAUDECODE", "CODEX_CI", "CODEX_THREAD_ID", "GEMINI_CLI", "CURSOR_AGENT", "CI", "NO_COLOR")


def start(command, streams, **extra):
    base = {name: value for name, value in os.environ.items() if name not in AGENT_VARIABLES}
    env = {**base, "TERM": "xterm-256color", **extra}
    try:
        return subprocess.Popen(command, env=env, start_new_session=True, **streams)
    except OSError as error:
        raise SystemExit(f"FAIL  cannot run {command[0]}: {error.strerror}")


def stop(child):
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def too_slow(where):
    raise SystemExit(f"FAIL  still running after {LIMIT}s {where}; it may be waiting for input")


def in_pipe(command, where="in a pipe"):
    child = start(command, {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE})
    try:
        out, err = child.communicate(timeout=LIMIT)
    except subprocess.TimeoutExpired:
        stop(child)
        too_slow(where)
    return child.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def in_terminal(command, **extra):
    ours, theirs = pty.openpty()
    fcntl.ioctl(theirs, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
    child = start(command, {"stdin": theirs, "stdout": theirs, "stderr": theirs}, **extra)
    os.close(theirs)
    expired = threading.Event()
    timer = threading.Timer(LIMIT, lambda: (expired.set(), stop(child)))
    timer.start()
    output = b""
    try:
        while chunk := os.read(ours, 65536):
            output += chunk
    except OSError:  # Linux reports the closed terminal this way
        pass
    code = child.wait()
    timer.cancel()
    os.close(ours)
    if expired.is_set():
        too_slow("in a terminal")
    return code, output.decode("utf-8", "replace")


def lines(text):
    plain = ESCAPES.sub("", text).replace("\r\n", "\n")
    return [line.rstrip() for line in plain.split("\n") if line.strip()]


def compare(piped, seen, name, problems, by_hand):
    """Compares two runs line by line. A line that differs only in its numbers may be a clock."""
    shape = lambda line: re.sub(r"\d+(?:\.\d+)?", "0", line)
    missing = list((collections.Counter(piped) - collections.Counter(seen)).elements())
    added = list((collections.Counter(seen) - collections.Counter(piped)).elements())
    for line in missing:
        twin = next((other for other in added if shape(other) == shape(line)), None)
        if twin is None:
            problems.append(f"rule 3: only in the pipe, not in the {name} run: {line}")
        else:
            added.remove(twin)
            by_hand.append(f"numbers differ between runs: {line} / {twin}")
    problems.extend(f"rule 3: only in the {name} run, not in the pipe: {line}" for line in added)


def facts(value, path=""):
    if isinstance(value, dict) and value:
        for key, item in value.items():
            yield from facts(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list) and value:
        for item in value:
            yield from facts(item, f"{path}[]")
    else:
        yield path, ESCAPES.sub("", value) if isinstance(value, str) else value


def shown(value, text):
    """Whether value stands in text as a whole word or number, in upper or lower case."""
    if re.fullmatch(r"-?\d+(?:\.\d+)?", value):
        before, after = r"(?<![\w.,-])" if value[0] == "-" else r"(?<![\w.,])", r"(?!\w|[.,]\d)"
    else:
        before = r"(?<![A-Za-z0-9_])" if re.match(r"[A-Za-z0-9_]", value) else ""
        after = r"(?![A-Za-z0-9_])" if re.search(r"[A-Za-z0-9_]\Z", value) else ""
    return re.search(before + re.escape(value) + after, text, re.IGNORECASE) is not None


def parse(text):
    try:
        return json.loads(text)
    except ValueError:
        return [json.loads(line) for line in text.splitlines() if line.strip()]


def read_json(code, out, err, problems, by_hand):
    """Returns the result of a --json run, or its error object if it failed."""
    try:
        if code == 0:
            if not out.strip():
                problems.append("rule 3: --json printed nothing on stdout")
            return parse(out)
        if out.strip():
            by_hand.append("--json wrote to stdout and then failed: is this a stream?")
        error = json.loads(err.strip().splitlines()[-1])["error"]
        for field in ("kind", "message"):
            if not isinstance(error.get(field), str) or not error[field].strip():
                problems.append(f"rule 6: the JSON error needs {field} as text")
        if error.get("changed") not in ("no", "yes", "unknown"):
            problems.append("rule 6: the JSON error needs changed as no, yes or unknown")
        return error
    except (ValueError, IndexError, KeyError, TypeError, AttributeError):
        problems.append("rule 3: --json did not print valid JSON where it belongs")
        return None


def main():
    argv = sys.argv[1:]
    cut = argv.index("--") if "--" in argv else len(argv)
    parser = argparse.ArgumentParser(usage="parity.py [--ignore PATH]... -- COMMAND [ARG...]", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ignore", action="append", default=[], metavar="PATH")
    ignore = parser.parse_args(argv[:cut]).ignore
    command = argv[cut + 1:]
    if not command:
        parser.error("give the command to check after --")
    end = command.index("--") if "--" in command else len(command)
    problems, by_hand = [], []

    code, out, err = in_pipe(command)
    terminal_code, terminal = in_terminal(command)
    agent_code, agent = in_terminal(command, AI_AGENT="parity-check")
    json_code, json_out, json_err = in_pipe([*command[:end], "--json", *command[end:]], "with --json")

    codes = {"pipe": code, "terminal": terminal_code, "agent": agent_code, "json": json_code}
    if len(set(codes.values())) > 1:
        problems.append(f"rule 3: exit codes differ: {codes}")
    if "\x1b" in out + err:
        problems.append("rule 3: terminal escape codes in piped output")
    if MOVES.search(terminal + agent):
        by_hand.append("the terminal run moves the cursor or erases text: does it hide anything from a person?")
    piped = lines(out + "\n" + err)
    compare(piped, lines(terminal), "terminal", problems, by_hand)
    compare(piped, lines(agent), "agent", problems, by_hand)

    data = read_json(json_code, json_out, json_err, problems, by_hand)
    text, values = "\n".join(piped), []
    for path, value in facts(data):
        if json_code != 0 and path == "changed":
            by_hand.append(f"changed = {value}: does the text say the same?")
            continue
        parts = [part.strip() for part in str(value).split("\n") if part.strip()]
        if value is None or isinstance(value, (bool, list, dict)) or not parts:
            if path and path not in ignore:
                by_hand.append(f"{path} = {json.dumps(value)}: does the text agree?")
            continue
        values += parts
        escaped = json.dumps(value, ensure_ascii=False)  # text may show line breaks as \n
        if path in ignore or all(shown(part, text) for part in parts) or (len(parts) > 1 and escaped in text):
            continue
        if isinstance(value, str):
            problems.append(f"rule 2: in JSON but not in the text: {path} = {value}")
        else:
            by_hand.append(f"{path} = {value}: not in the text as written; is it rounded there?")
    known = "\n".join(values)
    for line in piped:
        if not any(shown(value, line) for value in values):
            by_hand.append(f"only in the text? {line}")
            continue
        for word in re.findall(r"[\w./:-]*\d[\w./:-]*", line):
            if not shown(word.strip(".:"), known):
                by_hand.append(f"only in the text? {word} in: {line}")

    print(" ".join(command))
    for problem in dict.fromkeys(problems):
        print(f"FAIL  {problem}")
    for item in dict.fromkeys(by_hand):
        print(f"look  {item}")
    left = len(dict.fromkeys(by_hand))
    print("FAIL" if problems else f"PASS, with {left} to judge by hand" if left else "PASS")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
