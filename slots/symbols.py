"""Pure ASCII art symbol definitions, weights, payouts, and ANSI color tokens."""

from __future__ import annotations

from dataclasses import dataclass

TILE_WIDTH = 13
TILE_HEIGHT = 5


@dataclass(frozen=True)
class Symbol:
    key: str
    name: str
    payout_3: int        # Multiplier for 3-of-a-kind on an active payline
    payout_2: int        # Multiplier for 2-of-a-kind (left-to-right or cherry pairs)
    weight: int          # Relative frequency in reel pool
    color: str           # Logical ANSI color name
    art: tuple[str, ...] # Exactly TILE_HEIGHT rows of TILE_WIDTH ASCII chars
    is_wild: bool = False
    is_scatter: bool = False
    is_jackpot: bool = False
    description: str = ""


def _tile(*rows: str) -> tuple[str, ...]:
    """Validate and pad/center tile lines to exact TILE_WIDTH x TILE_HEIGHT pure ASCII."""
    if len(rows) != TILE_HEIGHT:
        raise ValueError(f"Tile must have {TILE_HEIGHT} rows, got {len(rows)}")
    normalized = []
    for row in rows:
        if any(ord(ch) < 32 or ord(ch) > 126 for ch in row):
            raise ValueError(f"Non-ASCII character in tile row: {row!r}")
        if len(row) > TILE_WIDTH:
            raise ValueError(f"Tile row exceeds {TILE_WIDTH} chars ({len(row)}): {row!r}")
        normalized.append(row.ljust(TILE_WIDTH))
    return tuple(normalized)


SYMBOLS: dict[str, Symbol] = {
    "cherry": Symbol(
        key="cherry",
        name="CHERRY",
        payout_3=3,
        payout_2=1,
        weight=26,
        color="bright_red",
        art=_tile(
            r"      /\     ",
            r"    _/  \_   ",
            r"   (o)  (o)  ",
            r"   \_/  \_/  ",
            r"  [ CHERRY ] ",
        ),
        description="Pays even on 2-of-a-kind (1x) or 3-of-a-kind (3x).",
    ),
    "lemon": Symbol(
        key="lemon",
        name="LEMON",
        payout_3=5,
        payout_2=0,
        weight=25,
        color="bright_yellow",
        art=_tile(
            r"    .----.   ",
            r"  .' ~  ~ '. ",
            r"  :  LEMON : ",
            r"  '.______.' ",
            r"  [ LEMON  ] ",
        ),
        description="Classic citrus payout: 5x line bet.",
    ),
    "bell": Symbol(
        key="bell",
        name="BELL",
        payout_3=8,
        payout_2=0,
        weight=20,
        color="yellow",
        art=_tile(
            r"     .--.    ",
            r"    /    \   ",
            r"   /______\  ",
            r"     (())    ",
            r"  [  BELL  ] ",
        ),
        description="Liberty Bell classic: 8x line bet.",
    ),
    "bar": Symbol(
        key="bar",
        name="BAR",
        payout_3=14,
        payout_2=0,
        weight=16,
        color="bright_white",
        art=_tile(
            r"  +-------+  ",
            r"  | ==BAR |  ",
            r"  | ===== |  ",
            r"  +-------+  ",
            r"  [  BAR   ] ",
        ),
        description="Double-plated casino BAR: 14x line bet.",
    ),
    "clover": Symbol(
        key="clover",
        name="CLOVER",
        payout_3=20,
        payout_2=0,
        weight=11,
        color="bright_green",
        art=_tile(
            r"    () ()    ",
            r"   () + ()   ",
            r"     \|/     ",
            r"     _|_     ",
            r"  [ CLOVER ] ",
        ),
        description="Lucky four-leaf clover: 20x line bet.",
    ),
    "seven": Symbol(
        key="seven",
        name="SEVEN",
        payout_3=40,
        payout_2=0,
        weight=6,
        color="red",
        art=_tile(
            r"   _______   ",
            r"  |____   |  ",
            r"      /  /   ",
            r"     /__/    ",
            r"  [  777   ] ",
        ),
        description="Blazing Lucky Seven: 40x line bet.",
    ),
    "diamond": Symbol(
        key="diamond",
        name="DIAMOND",
        payout_3=75,
        payout_2=0,
        weight=3,
        color="bright_cyan",
        art=_tile(
            r"    .---.    ",
            r"   /\___/\   ",
            r"   \ \ / /   ",
            r"    \ V /    ",
            r"  [DIAMOND!] ",
        ),
        is_jackpot=True,
        description="75x line bet + PROGRESSIVE JACKPOT on 3-of-a-kind!",
    ),
    "wild": Symbol(
        key="wild",
        name="WILD",
        payout_3=50,
        payout_2=0,
        weight=4,
        color="bright_magenta",
        art=_tile(
            r"   *  /\  *  ",
            r"    \/  \/   ",
            r"    *WILD*   ",
            r"    /\  /\   ",
            r"  [  WILD  ] ",
        ),
        is_wild=True,
        description="Substitutes any non-scatter + 2x multiplier per WILD!",
    ),
    "scatter": Symbol(
        key="scatter",
        name="STAR",
        payout_3=0,
        payout_2=0,
        weight=4,
        color="cyan",
        art=_tile(
            r"      /\     ",
            r"  ---/  \--- ",
            r"    \    /   ",
            r"    /_\/_\   ",
            r"  [SCATTER!] ",
        ),
        is_scatter=True,
        description="Anywhere on board: 2=2x bet + 3 Free Spins, 3=10x + 8 Free Spins!",
    ),
}

SYMBOL_ORDER: tuple[str, ...] = (
    "cherry",
    "lemon",
    "bell",
    "bar",
    "clover",
    "seven",
    "wild",
    "diamond",
    "scatter",
)

# Motion-blur frames shown while a reel is actively spinning
BLUR_TILES: tuple[tuple[str, ...], ...] = (
    _tile(
        r"  |  /  |  / ",
        r"  :  |  :  | ",
        r"  /  |  /  | ",
        r"  |  :  |  : ",
        r"  [ ~~~~~~ ] ",
    ),
    _tile(
        r"  /  |  /  | ",
        r"  |  :  |  : ",
        r"  |  /  |  / ",
        r"  :  |  :  | ",
        r"  [ ====== ] ",
    ),
)
