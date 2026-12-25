"""Terminal chat client for /ws/talker. Run: python talker_tui.py alice [ws://localhost:12000]

Type and press Enter to send. Esc or /quit to leave. Everyone connected sees every message.
"""

import curses
import json
import queue
import sys
import textwrap
import threading
from urllib.parse import quote

from websockets.sync.client import connect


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


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("usage: python talker_tui.py NAME [ws://localhost:12000]")
    me = sys.argv[1]
    base = sys.argv[2] if len(sys.argv) > 2 else "ws://localhost:12000"
    with connect(f"{base}/ws/talker?name={quote(me)}") as ws:
        curses.wrapper(chat, ws, me)


if __name__ == "__main__":
    main()
