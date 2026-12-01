import os
import random

import providers
from loading_scene import run_loading_animation

WORDLE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wordle")


class RandomQuordleProvider(providers.Provider):
    """Four different Wordle answers per day, seeded by the date."""
    name = "random"

    def fetch(self, game, date):
        with open(os.path.join(WORDLE_DIR, "answers.txt")) as f:
            answers = sorted(w.strip() for w in f if len(w.strip()) == 5)
        return {"answers": random.Random(f"quordle:{date}").sample(answers, 4)}


def load_quordle_data(stdscr):
    stdscr.clear()
    return run_loading_animation(stdscr, lambda: providers.get_puzzle("quordle"), "Fetching Quordle answers...")
