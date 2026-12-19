```text
+=================================================================+
|*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*|
|                                                                 |
|       ___ ____   ___  _   _   ____  _____ _____ _     ____      |
|      |_ _|  _ \ / _ \| \ | | |  _ \| ____| ____| |   / ___|     |
|       | || |_) | | | |  \| | | |_) |  _| |  _| | |   \___ \     |
|       | ||  _ <| |_| | |\  | |  _ <| |___| |___| |___ ___) |    |
|      |___|_| \_\\___/|_| \_| |_| \_\_____|_____|_____|____/     |
|                                                                 |
| PURE ASCII ARCADE SLOT MACHINE  ::  5 PAYLINES  ::  WILD & BONUS|
|o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o|
+=================================================================+
```

# IRON REELS // Pure ASCII Art Arcade Slot Machine

A complete ground-up revamp of the original terminal slot machine into a full-featured, zero-dependency **Python 3** arcade cabinet rendered in **100% pure 7-bit ASCII art** (zero emojis, zero Unicode mojibake).

---

## Live Terminal Preview

```text
+=================================================================+
|*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*-o-*|
| IRON REELS // 777 ASCII SLOTS                   JACKPOT: $5,005 |
+=================================================================+
 [4]> +---------------+---------------+---------------+ <[5]
      |     .----.    |    *  /\  *   |      .--.     |         ___
      |   .' ~  ~ '.  |     \/  \/    |     /    \    |        ( O )
 [2]> |   :  LEMON :  |     *WILD*    |    /______\   | <[2]    \_/
      |   '.______.'  |     /\  /\    |      (())     |          ||
      |   [ LEMON  ]  |   [  WILD  ]  |   [  BELL  ]  |          ||
      +---------------+---------------+---------------+          ||
      |    _______    |    *  /\  *   |    _______    |          ||
      |   |____   |   |     \/  \/    |   |____   |   |       ===++
 [1]> |       /  /    |     *WILD*    |       /  /    | <[1]  ===++
      |      /__/     |     /\  /\    |      /__/     |
      |   [  777   ]  |   [  WILD  ]  |   [  777   ]  |
      +---------------+---------------+---------------+
      |       /\      |       /\      |   +-------+   |
      |     _/  \_    |     _/  \_    |   | ==BAR |   |
 [3]> |    (o)  (o)   |    (o)  (o)   |   | ===== |   | <[3]
      |    \_/  \_/   |    \_/  \_/   |   +-------+   |
      |   [ CHERRY ]  |   [ CHERRY ]  |   [  BAR   ]  |
 [5]> +---------------+---------------+---------------+ <[4]
+-----------------------------------------------------------------+
| BAL: $2,560       BANK: $0          BET: $100 (5L x $20)        |
| FREE SPINS: 0    STREAK: x1    SFX: OFF                         |
+-----------------------------------------------------------------+
 >>> BIG WIN! +$1,660 <<<
   * Line 1 (MID): 3x SEVEN (1x WILD!) -> $1,600
   * Line 3 (BOT): 2x CHERRY -> $20
   * Line 5 (D/): 2x CHERRY (1x WILD!) -> $40
   TIP: Press [G] to risk this win in DOUBLE-OR-NOTHING!
```

---

## Highlights & Features

- **100% Pure 7-Bit ASCII Art**: Every symbol tile, cabinet rail, mechanical pull-lever, chase-light marquee, celebration banner, coin-rain overlay, and playing card uses standard printable ASCII characters (`0x20` - `0x7E`) with zero emojis.
- **Flicker-Free Reel Animations**: Smooth ANSI cursor-home redraws with a 3-frame animated mechanical lever (`UP -> MID -> DOWN`), staggered left-to-right reel locks, and automatic suspense slowdown when Reels 1 and 2 line up.
- **Zero External Dependencies**: Runs out of the box on Python 3.10+ using only the Python standard library (including automatic Windows VT100 ANSI color enablement and optional `winsound` arcade chiptune effects).
- **Calibrated Casino Math (~94.6% RTP)**: Verified across 50,000 simulated spins (~39.7% hit rate) for lively, balanced arcade play.
- **Double-or-Nothing Card Gamble**: Risk any non-jackpot spin win on an ASCII RED/BLACK card draw (up to 3 consecutive doubles).
- **Progressive Diamond Jackpot**: Starts at `$5,000` and grows by 5% of every paid spin until someone lands three `DIAMOND` symbols on an active payline.
- **Persistent Profile & 10 Achievements**: Automatically saves balance, jackpot pool, lifetime stats, observed RTP, last 20 spin records, and unlocked achievements to `save_data.json`.

---

## Quick Start

### Requirements
- **Python 3.10+** (no packages to install)

### Run the Game
```bash
# Clone the repository
git clone https://github.com/DebL0g/Slots-Machine-.git
cd Slots-Machine-

# Play interactively
python main.py

# Watch an automated ASCII showcase demo (does not touch your save file)
python main.py --demo
```

### CLI Options
| Flag | Description |
|---|---|
| `--demo` | Run a non-interactive ASCII showcase of spins, bonuses, paytable, and stats |
| `--spins N` | Number of spins to run in `--demo` mode (default: `5`) |
| `--balance AMOUNT` | Override starting balance for the current session |
| `--no-color` | Disable ANSI colors for pure monochrome ASCII output |
| `--no-sound` | Disable retro arcade sound effects |
| `--fast` | Speed up reel spins and celebration animations |
| `--version` | Print version information and exit |

---

## Controls

| Key | Action |
|---|---|
| `SPACE` / `ENTER` | Pull the lever and spin the reels |
| `+` / `-` (or Arrow keys) | Increase / decrease bet per line |
| `L` | Cycle active paylines (`1` to `5`) |
| `A` | Auto-spin 5 rounds (pauses on big wins, jackpots, or any keypress) |
| `G` | Enter the Double-or-Nothing ASCII card gamble after a win |
| `P` | Open the Paytable & Symbol Rules screen |
| `T` | View Player Statistics, Achievements, and Recent Spin History |
| `B` | Open the Bank Vault (deposit/withdraw safe savings, emergency bailout at $0, or reset profile) |
| `S` | Toggle retro sound effects on/off |
| `Q` | Save profile and quit |

---

## Symbols, Payouts & Paylines

### Symbol Table

| Symbol | 3-of-a-Kind | Special Rule |
|---|---|---|
| `CHERRY` | `3x` line bet | Also pays `1x` line bet on 2-of-a-kind (left-to-right) |
| `LEMON` | `5x` line bet | Classic citrus payout |
| `BELL` | `8x` line bet | Liberty Bell mid-tier payout |
| `BAR` | `14x` line bet | Double-plated casino BAR |
| `CLOVER` | `20x` line bet | Lucky four-leaf clover |
| `SEVEN` | `40x` line bet | Blazing Lucky 777 |
| `WILD` | `50x` line bet | Substitutes any non-scatter + **2x multiplier per WILD** on the line |
| `DIAMOND` | `75x` line bet | 3 pure DIAMONDs also award the entire **Progressive Jackpot** |
| `STAR` (`SCATTER`) | Pays anywhere | `2` stars = `2x` total bet + **3 Free Spins**; `3` stars = `10x` total bet + **8 Free Spins** (all Free Spin wins get **2x**) |

### 5 Active Paylines

```text
  Line 1 (MID)      Line 2 (TOP)      Line 3 (BOT)      Line 4 (D\)       Line 5 (D/)
  [ .  .  . ]       [ X  X  X ]       [ .  .  . ]       [ X  .  . ]       [ .  .  X ]
  [ X  X  X ]       [ .  .  . ]       [ .  .  . ]       [ .  X  . ]       [ .  X  . ]
  [ .  .  . ]       [ .  .  . ]       [ X  X  X ]       [ .  .  X ]       [ X  .  . ]
```

---

## Achievements

| Badge | Title | Unlock Condition |
|---|---|---|
| `[X]` | `FIRST BLOOD` | Land your very first winning spin |
| `[X]` | `HIGH ROLLER` | Place a single spin wager of `$200` or more |
| `[X]` | `HOT STREAK` | Win 3 consecutive spins in a row |
| `[X]` | `WILD RIDE` | Win a payline boosted by a `WILD` symbol |
| `[X]` | `FREE RIDER` | Trigger a Free Spins bonus with `SCATTER` stars |
| `[X]` | `LUCKY 777` | Hit three `SEVEN` symbols on an active payline |
| `[X]` | `DOUBLE DOWN` | Win a Double-or-Nothing card gamble |
| `[X]` | `BIG WINNER` | Win at least `15x` your total bet on a single spin |
| `[X]` | `JACKPOT KING` | Hit the Progressive Diamond Jackpot |
| `[X]` | `ARCADE REGULAR` | Complete 25 total spins |

---

## Project Architecture

```text
Slots Machine/
|-- main.py              # CLI argument parser and program entry point
|-- pyproject.toml       # Project metadata and console script config
|-- README.md            # Documentation
|-- .gitignore           # Python & local save file ignores
|-- slots/
|   |-- __init__.py      # Package title & version
|   |-- symbols.py       # 9 pure-ASCII 5x13 symbol tiles, weights, and payouts
|   |-- art.py           # ASCII banners, animated lever, marquee, cards, coin rain
|   |-- engine.py        # 5-payline math engine, wilds, scatters, jackpot, gamble
|   |-- storage.py       # JSON save store, lifetime stats, history, achievements
|   |-- audio.py         # Non-blocking Windows arcade sound effects with safe fallback
|   |-- ui.py            # ANSI renderer, animation loops, paytable, stats & bank UI
|   +-- game.py          # Interactive single-key controller, auto-spin, and demo mode
+-- tests/
    +-- test_slots.py    # Unit tests, pure-ASCII audit, alignment & Monte Carlo RTP tests
```

---

## Testing

Run the full test suite (engine math, wild/scatter/jackpot/gamble logic, persistence round-trip, box-alignment verification, 5,000-spin Monte Carlo sanity check, and pure-ASCII purity audit):

```bash
python -m unittest discover -s tests -v
```

---

## Author & License

Revamped from the original Node.js slot machine project by **DebL0g**. Open source under the ISC license.
