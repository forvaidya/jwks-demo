"""Terminal chat client for /ws/talker. Run: python talker_tui.py   (asks who?)
or skip the question: python talker_tui.py mahesh [ws://localhost:12000]

Type and press Enter to send. Esc or /quit to leave. Everyone connected sees every message.
"""

import curses
import json
import queue
import re
import sys
import textwrap
import threading
from urllib.parse import quote

from websockets.sync.client import connect

NAME_RE = re.compile(r"^[\w-]{1,20}$")  # same rule the server enforces on ?name=


def receive(ws, inbox: queue.Queue) -> None:
    # background thread: the socket blocks here, the curses loop never waits on it
    try:
        for raw in ws:
            inbox.put(raw)
    finally:
        inbox.put(json.dumps({"error": "disconnected"}))


def render(raw: str) -> tuple[str, str | None]:
    m = json.loads(raw)
    if "error" in m:
        return f"!! {m['error']}", None
    return f"{m['ts'][11:19]} {m['name']}: {m['text']}", m["name"]


def chat(stdscr, ws, me: str) -> None:
    stdscr.timeout(100)  # getch waits at most 100 ms, so new messages appear while you're idle
    inbox: queue.Queue = queue.Queue()
    threading.Thread(target=receive, args=(ws, inbox), daemon=True).start()
    lines: list[tuple[str, str | None]] = []
    buf = ""
    while True:
        while not inbox.empty():
            lines.append(render(inbox.get()))
        h, w = stdscr.getmaxyx()
        stdscr.erase()
        wrapped = [(part, who) for text, who in lines for part in textwrap.wrap(text, w - 1) or [""]]
        for y, (part, who) in enumerate(wrapped[-(h - 2) :]):
            stdscr.addstr(y, 0, part, curses.A_BOLD if who == me else 0)
        stdscr.addstr(h - 2, 0, "─" * (w - 1), curses.A_DIM)
        prompt = f"{me}> "
        stdscr.addstr(h - 1, 0, (prompt + buf)[-(w - 1) :])
        stdscr.refresh()

        try:
            key = stdscr.get_wch()
        except curses.error:  # timeout, no key pressed
            continue
        if key in ("\n", "\r", curses.KEY_ENTER):
            if buf.strip() == "/quit":
                return
            if buf.strip():
                ws.send(buf)
            buf = ""
        elif key in (curses.KEY_BACKSPACE, "\x7f", "\b"):
            buf = buf[:-1]
        elif key == "\x1b":  # Esc
            return
        elif isinstance(key, str) and key.isprintable():
            buf += key


def ask_name() -> str:
    # a name is only a tag on each message (like unix wall): the same name may chat from many windows
    while True:
        try:
            me = input("who? ").strip()
        except EOFError:
            sys.exit()
        if NAME_RE.match(me):
            return me
        print("name: 1-20 letters, digits, _ or -")


def main() -> None:
    me = sys.argv[1] if len(sys.argv) > 1 else ask_name()
    if not NAME_RE.match(me):
        sys.exit("name: 1-20 letters, digits, _ or -")
    base = sys.argv[2] if len(sys.argv) > 2 else "ws://localhost:12000"
    with connect(f"{base}/ws/talker?name={quote(me)}") as ws:
        curses.wrapper(chat, ws, me)


if __name__ == "__main__":
    main()
