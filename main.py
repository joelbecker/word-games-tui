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
    ("q", "quit"),
]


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
            
            stdscr.refresh()
            
            # Scenes change the input mode, so reset to blocking each time
            stdscr.timeout(-1)
            key = stdscr.getch()
            
            if key == curses.KEY_UP or key == ord('k'):
                current_option = (current_option - 1) % len(games)
            elif key == curses.KEY_DOWN or key == ord('j'):
                current_option = (current_option + 1) % len(games)
            elif key == info_panel.CONTROLS_KEY:
                info_panel.show_controls(stdscr, "Menu", MENU_CONTROLS, Palette.white())
                stdscr.clear()
            elif key == ord('q'):
                break
            elif key == ord('\n'):
                stdscr.clear()
                stdscr.refresh()
                games[current_option].func(stdscr)
    except KeyboardInterrupt:
        exit

curses.wrapper(main)
