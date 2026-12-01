import os
import sys
import subprocess

import info_panel
import utils
import curses
from utils import Palette
from typing import Callable
from dataclasses import dataclass

from wordle.scene import wordle_scene
from quordle.scene import quordle_scene
from mini.scene import mini_scene
from connections.scene import connections_scene
from spellingbee.scene import spellingbee_scene
from strands.scene import strands_scene
from parseword.scene import parseword_scene

MENU_CONTROLS = [
    ("k / j", "move up / down"),
    ("enter", "open game"),
    ("0", "controls"),
    ("ctrl+u", "update and restart"),
    ("q", "quit"),
]
APP_DIR = os.path.dirname(os.path.abspath(__file__))
CTRL_U = 21


def _git(*args):
    return subprocess.run(
        ["git", *args], cwd=APP_DIR, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=60)


def pull_latest():
    """git pull the app. Returns (updated, message)."""
    try:
        before = _git("rev-parse", "HEAD").stdout.strip()
        result = _git("pull", "--ff-only")
        after = _git("rev-parse", "HEAD").stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"Update failed: {e.__class__.__name__}"
    if result.returncode != 0:
        lines = [l.strip() for l in (result.stderr or result.stdout).splitlines() if l.strip()]
        errors = [l.split(":", 1)[1].strip() for l in lines if l.startswith(("fatal:", "error:"))]
        reason = (errors or lines or [f"git exit {result.returncode}"])[0]
        return False, "Update failed: " + reason
    if before == after:
        return False, "Already up to date"
    return True, "Updated, restarting..."


def restart():
    """Replace this process with a fresh copy of the app, loading the new code."""
    curses.endwin()
    main_py = os.path.join(APP_DIR, "main.py")
    os.execv(sys.executable, [sys.executable, main_py])


@dataclass
class WordGame:
    name: str
    func: Callable
    color: int


def main(stdscr):
    stdscr = utils.SafeWindow(stdscr)

    curses.use_default_colors()
    for i in range(0, curses.COLORS-1):
            curses.init_pair(i + 1, i, -1)

    curses.curs_set(0)
    
    games = [
        WordGame("wordle", wordle_scene, Palette.green()),
        WordGame("quordle", quordle_scene, Palette.orange()),
        WordGame("connections", connections_scene, Palette.purple()),
        WordGame("mini", mini_scene, Palette.blue()),
        WordGame("strands", strands_scene, Palette.teal()),
        WordGame("spellingbee", spellingbee_scene, Palette.yellow()),
        WordGame("parseword", parseword_scene, Palette.red()),
    ]
    
    current_option = 0
    message = ""
    vbuffer = utils.vertical_buffer(len(games), utils.display_rows(stdscr))
    hbuffer = utils.horizontal_buffer(max(len(game.name) for game in games), utils.display_cols(stdscr))
    stdscr.clear()
    try:
        while True:
            for idx, option in enumerate(games):
                if idx == current_option:
                    stdscr.addstr(vbuffer+idx, hbuffer, f"> {option.name.upper()}\n", option.color | curses.A_BOLD)
                else:
                    stdscr.addstr(vbuffer+idx, hbuffer, f"  {option.name.upper()}\n", Palette.white())

            message_row = vbuffer + len(games) + 1
            stdscr.addstr(message_row, 0, " " * utils.display_cols(stdscr))
            if message:
                message = message[:utils.display_cols(stdscr)]
                stdscr.addstr(message_row, utils.horizontal_buffer(len(message), utils.display_cols(stdscr)), message, Palette.gray())
            
            stdscr.refresh()
            
            # Scenes change the input mode, so reset to blocking each time
            stdscr.timeout(-1)
            key = stdscr.getch()
            message = ""
            
            if key == curses.KEY_UP or key == ord('k'):
                current_option = (current_option - 1) % len(games)
            elif key == curses.KEY_DOWN or key == ord('j'):
                current_option = (current_option + 1) % len(games)
            elif key == info_panel.CONTROLS_KEY:
                info_panel.show_controls(stdscr, "Menu", MENU_CONTROLS, Palette.white())
                stdscr.clear()
            elif key == CTRL_U:
                stdscr.addstr(vbuffer + len(games) + 1, utils.horizontal_buffer(11, utils.display_cols(stdscr)), "Updating...", Palette.gray())
                stdscr.refresh()
                updated, message = pull_latest()
                if updated:
                    restart()
            elif key == ord('q'):
                break
            elif key == ord('\n'):
                stdscr.clear()
                stdscr.refresh()
                games[current_option].func(stdscr)
    except KeyboardInterrupt:
        exit

curses.wrapper(main)
