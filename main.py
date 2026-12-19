#!/usr/bin/env python3
"""Entry point for IRON REELS // Pure ASCII Art Arcade Slot Machine."""

from __future__ import annotations

import argparse
import sys

from slots import __title__, __version__
from slots.audio import SoundEngine
from slots.game import SlotGame
from slots.ui import TerminalUI


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iron-reels",
        description=f"{__title__} v{__version__} - Pure ASCII-art terminal slot machine.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run an automated multi-spin ASCII showcase (non-interactive).",
    )
    parser.add_argument(
        "--spins",
        type=int,
        default=5,
        help="Number of spins to run in --demo mode (default: 5).",
    )
    parser.add_argument(
        "--balance",
        type=int,
        default=None,
        help="Override starting balance for this session.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI color codes (pure monochrome ASCII).",
    )
    parser.add_argument(
        "--no-sound",
        action="store_true",
        help="Disable retro sound effects.",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Speed up reel spin and celebration animations.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{__title__} v{__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    ui = TerminalUI(use_color=not args.no_color, fast_mode=args.fast or args.demo)
    sound = SoundEngine(enabled=(not args.no_sound) and (not args.demo))
    game = SlotGame(
        ui=ui,
        sound=sound,
        starting_balance_override=args.balance,
    )

    if args.demo:
        game.run_demo(spins=max(1, args.spins))
    else:
        game.run_interactive()
    return 0


if __name__ == "__main__":
    sys.exit(main())
