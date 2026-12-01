import os
import curses
import curses.ascii

import info_panel
import store
import utils
from placeholder_scene import placeholder_scene, NO_PUZZLE_MESSAGE
from quordle.scrape import load_quordle_data

WORDLE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wordle")
BOARDS = 4
MAX_GUESSES = 9
CONTROLS = [
    ("letters", "type a guess"),
    ("enter", "guess"),
    ("backspace", "delete a letter"),
    ("0", "controls"),
    ("ctrl+c", "back to menu"),
]
KEY_ROWS = [(0, "qwertyuiop"), (0, "asdfghjkl"), (2, "zxcvbnm")]
# Each key is its letter followed by a braille "pip" whose dots show which
# boards still hold that letter, laid out like the boards: board 1 top left,
# 2 top right, 3 bottom left, 4 bottom right.
PIP_DOTS = [0x04, 0x20, 0x40, 0x80]


def clue(answer, guess):
    """Colour of each letter of guess against answer: 'g', 'y' or '-'."""
    marks = ["-"] * 5
    left = list(answer)
    for i in range(5):
        if guess[i] == answer[i]:
            marks[i] = "g"
            left.remove(guess[i])
    for i in range(5):
        if marks[i] == "-" and guess[i] in left:
            marks[i] = "y"
            left.remove(guess[i])
    return marks


def pip(boards):
    """The braille pip marking the given board indexes, or a space."""
    if not boards:
        return " "
    return chr(0x2800 + sum(PIP_DOTS[b] for b in boards))


class QuordleGame:
    def __init__(self, answers, guesses):
        self.answers = [a.lower() for a in answers]
        self.guesses = guesses
        self.message = "Welcome to Quordle!"
        with open(os.path.join(WORDLE_DIR, "words.txt")) as f:
            self.word_list = set(s.strip() for s in f)

    def solved_at(self, board):
        """Index of the guess that solved board, or None."""
        answer = self.answers[board]
        return self.guesses.index(answer) if answer in self.guesses else None

    def board_guesses(self, board):
        """The guesses shown on board: all of them, up to the one that solved it."""
        solved = self.solved_at(board)
        return self.guesses if solved is None else self.guesses[:solved + 1]

    def unsolved(self):
        return [b for b in range(BOARDS) if self.solved_at(b) is None]

    def is_win(self):
        return not self.unsolved()

    def is_lose(self):
        return not self.is_win() and len(self.guesses) >= MAX_GUESSES

    def is_over(self):
        return self.is_win() or self.is_lose()

    def check_invalid_guess(self, guess):
        if len(guess) != 5:
            return "Guesses must be five letters"
        if guess not in self.word_list:
            return "Not a valid word!"
        if guess in self.guesses:
            return "Already guessed that word!"
        return ""

    def end_message(self):
        if self.is_win():
            return "You win!"
        return "Answers: " + " ".join(self.answers[b].upper() for b in self.unsolved())

    def key_states(self):
        """letter -> (colour, boards) for every guessed letter.

        Only unsolved boards count while playing, so a letter that can't be
        in any answer still to find is gray. boards are the ones whose answer
        holds the letter; the colour is green if it's placed on any of them,
        yellow if only found, gray if on none.
        """
        boards = self.unsolved() if not self.is_over() else list(range(BOARDS))
        found = {}
        for b in boards:
            for guess in self.board_guesses(b):
                for letter, mark in zip(guess, clue(self.answers[b], guess)):
                    state = found.setdefault(letter, ["-", set()])
                    if mark != "-":
                        state[1].add(b)
                        if mark == "g" or state[0] == "-":
                            state[0] = mark
        for guess in self.guesses:
            for letter in guess:
                found.setdefault(letter, ["-", set()])
        return {letter: (mark, sorted(bs)) for letter, (mark, bs) in found.items()}

    def layout(self, stdscr):
        """(board origins, keyboard top, message row, keyboard left)."""
        rows, cols = utils.display_rows(stdscr), utils.display_cols(stdscr)
        two_by_two = rows >= 2 * MAX_GUESSES + 1 + 4
        if two_by_two:
            board_rows, board_cols = 2 * MAX_GUESSES + 1, 5 + 3 + 5
        else:
            board_rows, board_cols = MAX_GUESSES, 4 * 5 + 3 * 3
        content = board_rows + len(KEY_ROWS) + 1
        spare = max(0, rows - content)
        gap_keys, gap_message = (1 if spare >= 1 else 0), (1 if spare >= 2 else 0)
        top = max(0, (rows - content - gap_keys - gap_message) // 2)
        left = utils.horizontal_buffer(board_cols, cols)
        if two_by_two:
            origins = [(top + (b // 2) * (MAX_GUESSES + 1), left + (b % 2) * 8) for b in range(BOARDS)]
        else:
            origins = [(top, left + b * 8) for b in range(BOARDS)]
        keyboard_top = top + board_rows + gap_keys
        keyboard_left = utils.horizontal_buffer(2 * len(KEY_ROWS[0][1]), cols)
        message_row = keyboard_top + len(KEY_ROWS) + gap_message
        return origins, keyboard_top, message_row, keyboard_left

    def update_display(self, stdscr, buffer):
        stdscr.clear()
        origins, keyboard_top, message_row, keyboard_left = self.layout(stdscr)
        colours = {"g": utils.Palette.green(), "y": utils.Palette.yellow(), "-": utils.Palette.gray()}

        for b, (top, left) in enumerate(origins):
            shown = self.board_guesses(b)
            for i, guess in enumerate(shown):
                for j, (letter, mark) in enumerate(zip(guess, clue(self.answers[b], guess))):
                    stdscr.addstr(top + i, left + j, letter.upper(), colours[mark])
            if not self.is_over() and self.solved_at(b) is None:
                stdscr.addstr(top + len(shown), left, buffer.upper().ljust(5), utils.Palette.white())

        states = self.key_states()
        for r, (indent, letters) in enumerate(KEY_ROWS):
            for j, letter in enumerate(letters):
                mark, boards = states.get(letter, (None, []))
                colour = colours[mark] if mark else utils.Palette.white()
                x = keyboard_left + indent + 2 * j
                stdscr.addstr(keyboard_top + r, x, letter.upper(), colour)
                stdscr.addstr(keyboard_top + r, x + 1, pip(boards), colour)

        stdscr.addstr(message_row, 0, utils.center_text(stdscr, self.message), utils.Palette.white())
        stdscr.refresh()


def quordle_scene(stdscr):
    curses.curs_set(0)
    stdscr.clear()

    record = load_quordle_data(stdscr)
    if record is None:
        return placeholder_scene(stdscr, NO_PUZZLE_MESSAGE)

    game = QuordleGame(record["puzzle"]["answers"], list(record["progress"].get("guesses", [])))
    if game.is_over():
        game.message = game.end_message()

    input_buffer = ""
    game.update_display(stdscr, input_buffer)
    stdscr.timeout(-1)  # The loading screen leaves input non-blocking
    try:
        while True:
            key = stdscr.getch()
            if key == info_panel.CONTROLS_KEY:
                info_panel.show_controls(stdscr, "Quordle", CONTROLS, utils.Palette.orange())
            elif game.is_over():
                continue
            elif key == curses.KEY_BACKSPACE or key == 127:
                input_buffer = input_buffer[:-1]
            elif key == curses.KEY_ENTER or key in [10, 13]:
                error = game.check_invalid_guess(input_buffer)
                if error:
                    game.message = error
                else:
                    game.guesses.append(input_buffer)
                    input_buffer = ""
                    store.save_progress(record, {"guesses": game.guesses})
                    if game.is_over():
                        game.message = game.end_message()
                    else:
                        left = MAX_GUESSES - len(game.guesses)
                        game.message = f"{left} guess{'' if left == 1 else 'es'} left"
            elif curses.ascii.isalpha(key) and len(input_buffer) < 5:
                input_buffer += chr(key).lower()
            else:
                continue
            game.update_display(stdscr, input_buffer)
    except KeyboardInterrupt:
        stdscr.clear()
        stdscr.refresh()
        return
