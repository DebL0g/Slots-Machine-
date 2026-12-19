"""Pure 7-bit ASCII art assets: banners, animated lever, playing cards, and coin rain."""

from __future__ import annotations

TITLE_BANNER = (
    r"  ___ ____   ___  _   _   ____  _____ _____ _     ____  ",
    r" |_ _|  _ \ / _ \| \ | | |  _ \| ____| ____| |   / ___| ",
    r"  | || |_) | | | |  \| | | |_) |  _| |  _| | |   \___ \ ",
    r"  | ||  _ <| |_| | |\  | |  _ <| |___| |___| |___ ___) |",
    r" |___|_| \_\\___/|_| \_| |_| \_\_____|_____|_____|____/ ",
)

BIG_WIN_BANNER = (
    r"  ____ ___ ____   __        _____ _   _ _ _ ",
    r" | __ )_ _/ ___|  \ \      / /_ _| \ | | | |",
    r" |  _ \| | |  _    \ \ /\ / / | ||  \| | | |",
    r" | |_) | | |_| |    \ V  V /  | || |\  |_|_|",
    r" |____/___\____|     \_/\_/  |___|_| \_(_|_)",
)

JACKPOT_BANNER = (
    r"      _   _    ____ _  ______   ___ _____ _ _ _ ",
    r"     | | / \  / ___| |/ /  _ \ / _ \_   _| | | |",
    r"  _  | |/ _ \| |   | ' /| |_) | | | || | | | | |",
    r" | |_| / ___ \ |___| . \|  __/| |_| || | |_|_|_|",
    r"  \___/_/   \_\____|_|\_\_|    \___/ |_| (_|_|_)",
)

FREE_SPINS_BANNER = (
    r"  _____ ____  _____ _____   ____  ____ ___ _   _ ____  _ ",
    r" |  ___|  _ \| ____| ____| / ___||  _ \_ _| \ | / ___|| |",
    r" | |_  | |_) |  _| |  _|   \___ \| |_) | ||  \| \___ \| |",
    r" |  _| |  _ <| |___| |___   ___) |  __/| || |\  |___) |_|",
    r" |_|   |_| \_\_____|_____| |____/|_|  |___|_| \_|____/(_)",
)

GAME_OVER_BANNER = (
    r"   ____    _    __  __ _____    _____     _______ ____  ",
    r"  / ___|  / \  |  \/  | ____|  / _ \ \   / / ____|  _ \ ",
    r" | |  _  / _ \ | |\/| |  _|   | | | \ \ / /|  _| | |_) |",
    r" | |_| |/ ___ \| |  | | |___  | |_| |\ V / | |___|  _ < ",
    r"  \____/_/   \_\_|  |_|_____|  \___/  \_/  |_____|_| \_\\",
)

# 17 rows matching the vertical body height of the 3x3 slot cabinet (3*5 + 2 separators)
LEVER_UP: tuple[str, ...] = (
    "    ___ ",
    "   ( O )",
    "    \\_/ ",
    "     || ",
    "     || ",
    "     || ",
    "     || ",
    "  ===++ ",
    "  ===++ ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
)

LEVER_MID: tuple[str, ...] = (
    "        ",
    "        ",
    "        ",
    "        ",
    "      _ ",
    "     (O)",
    "     // ",
    "  ==++  ",
    "  ==++  ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
)

LEVER_DOWN: tuple[str, ...] = (
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "        ",
    "  ===++ ",
    "  ===++ ",
    "     || ",
    "     || ",
    "     || ",
    "     || ",
    "    _||_",
    "   ( O )",
    "    \\_/ ",
    "        ",
)

LEVER_FRAMES: dict[str, tuple[str, ...]] = {
    "up": LEVER_UP,
    "mid": LEVER_MID,
    "down": LEVER_DOWN,
}


def ascii_card_back() -> tuple[str, ...]:
    """Return an ASCII art face-down playing card."""
    return (
        "+-----------+",
        "| * * * * * |",
        "|  * * * *  |",
        "| * [ ? ] * |",
        "|  * * * *  |",
        "| * * * * * |",
        "+-----------+",
    )


def ascii_card_front(rank: str, suit_name: str) -> tuple[str, ...]:
    """Return a pure-ASCII face-up playing card for the Double-or-Nothing game."""
    suit_art = {
        "HEARTS": ("/\\/\\", "\\  /", " \\/ "),
        "DIAMONDS": (" /\\ ", "/  \\", "\\  /"),
        "SPADES": (" /\\ ", "(__)", " /\\ "),
        "CLUBS": (" () ", "()()", " /\\ "),
    }
    tag = {
        "HEARTS": "H",
        "DIAMONDS": "D",
        "SPADES": "S",
        "CLUBS": "C",
    }[suit_name]
    s0, s1, s2 = suit_art[suit_name]
    left = f"{rank:<2}{tag}"
    right = f"{tag}{rank:>2}"
    return (
        "+-----------+",
        f"| {left}       |",
        f"|   {s0}    |",
        f"|   {s1}    |",
        f"|   {s2}    |",
        f"|       {right} |",
        "+-----------+",
    )


def marquee_strip(width: int, phase: int) -> str:
    """Alternating ASCII chase-lights for the top and bottom of the machine."""
    chars = []
    for i in range(width):
        if (i + phase) % 4 == 0:
            chars.append("*")
        elif (i + phase) % 4 == 2:
            chars.append("o")
        else:
            chars.append("-")
    return "".join(chars)


COIN_RAIN_FRAMES: tuple[tuple[str, ...], ...] = (
    (
        "   ($)        ($)       ($)         ($)   ",
        "        ($)        ($)        ($)         ",
        "  ($)        ($)        ($)        ($)    ",
    ),
    (
        "        ($)        ($)        ($)         ",
        "  ($)        ($)        ($)        ($)    ",
        "     ($)        ($)        ($)        ($) ",
    ),
    (
        "  ($)        ($)        ($)        ($)    ",
        "     ($)        ($)        ($)        ($) ",
        "   ($)        ($)       ($)         ($)   ",
    ),
)
