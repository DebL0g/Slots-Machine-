"""Pure ASCII-art ANSI terminal renderer for IRON REELS slot machine."""

from __future__ import annotations

import os
import re
import sys
import time

from slots.art import (
    BIG_WIN_BANNER,
    COIN_RAIN_FRAMES,
    FREE_SPINS_BANNER,
    GAME_OVER_BANNER,
    JACKPOT_BANNER,
    LEVER_FRAMES,
    TITLE_BANNER,
    ascii_card_back,
    ascii_card_front,
    marquee_strip,
)
from slots.engine import COLS, PAYLINES, ROWS, GambleCard, SpinResult
from slots.storage import ACHIEVEMENT_CATALOG, PlayerProfile
from slots.symbols import BLUR_TILES, SYMBOL_ORDER, SYMBOLS, TILE_HEIGHT, TILE_WIDTH

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

COLORS: dict[str, str] = {
    "reset": "\x1b[0m",
    "bold": "\x1b[1m",
    "dim": "\x1b[2m",
    "invert": "\x1b[7m",
    "black": "\x1b[30m",
    "red": "\x1b[31m",
    "green": "\x1b[32m",
    "yellow": "\x1b[33m",
    "blue": "\x1b[34m",
    "magenta": "\x1b[35m",
    "cyan": "\x1b[36m",
    "white": "\x1b[37m",
    "bright_black": "\x1b[90m",
    "bright_red": "\x1b[91m",
    "bright_green": "\x1b[92m",
    "bright_yellow": "\x1b[93m",
    "bright_blue": "\x1b[94m",
    "bright_magenta": "\x1b[95m",
    "bright_cyan": "\x1b[96m",
    "bright_white": "\x1b[97m",
    "bg_red": "\x1b[41m",
    "bg_green": "\x1b[42m",
    "bg_yellow": "\x1b[43m",
    "bg_blue": "\x1b[44m",
    "bg_magenta": "\x1b[45m",
    "bg_cyan": "\x1b[46m",
}


def enable_windows_ansi() -> bool:
    """Enable VT100 escape processing on Windows consoles."""
    if os.name != "nt":
        return True
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
            return True
    except Exception:
        pass
    os.system("")
    return True


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def pad_visible(text: str, width: int) -> str:
    """Right-pad text to visible width, ignoring ANSI escape codes."""
    vis_len = len(strip_ansi(text))
    if vis_len >= width:
        return text
    return text + " " * (width - vis_len)


def truncate_visible(text: str, max_width: int) -> str:
    """Truncate styled text to at most max_width visible characters, preserving ANSI reset."""
    if len(strip_ansi(text)) <= max_width:
        return text
    out: list[str] = []
    vis = 0
    i = 0
    has_ansi = False
    while i < len(text) and vis < max_width:
        m = ANSI_RE.match(text, i)
        if m:
            out.append(m.group(0))
            has_ansi = True
            i = m.end()
        else:
            out.append(text[i])
            vis += 1
            i += 1
    if has_ansi:
        out.append(COLORS["reset"])
    return "".join(out)


def box_line(inner: str, total_width: int) -> str:
    """Wrap styled inner content inside |...| with exact total visible width."""
    max_inner = total_width - 2
    clipped = truncate_visible(inner, max_inner)
    return "|" + pad_visible(clipped, max_inner) + "|"


def money(amount: int) -> str:
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,}"


class TerminalUI:
    """Double-buffered pure-ASCII terminal renderer with optional ANSI colors."""

    CABINET_INNER_WIDTH = 49  # "| " + 13 + " | " + 13 + " | " + 13 + " |"
    FRAME_WIDTH = 67

    def __init__(
        self,
        use_color: bool = True,
        fast_mode: bool = False,
        stream=None,
    ) -> None:
        self.stream = stream if stream is not None else sys.stdout
        self.is_tty = bool(getattr(self.stream, "isatty", lambda: False)())
        if use_color and os.environ.get("NO_COLOR") is None:
            enable_windows_ansi()
            self.use_color = True
        else:
            self.use_color = False
        self.fast_mode = fast_mode
        self._marquee_phase = 0

    def c(self, text: str, *styles: str) -> str:
        if not self.use_color or not styles:
            return text
        codes = "".join(COLORS.get(s, "") for s in styles)
        return f"{codes}{text}{COLORS['reset']}"

    def clear(self) -> None:
        if self.is_tty:
            self.stream.write("\x1b[2J\x1b[H")
            self.stream.flush()

    def hide_cursor(self) -> None:
        if self.is_tty:
            self.stream.write("\x1b[?25l")
            self.stream.flush()

    def show_cursor(self) -> None:
        if self.is_tty:
            self.stream.write("\x1b[?25h")
            self.stream.flush()

    def write_frame(self, text: str, redraw: bool = False) -> None:
        if self.is_tty:
            prefix = "\x1b[H" if redraw else "\x1b[2J\x1b[H"
            # Pad lines with clear-to-EOL so shorter updates never leave artifacts
            lines = [line + "\x1b[K" for line in text.splitlines()]
            self.stream.write(prefix + "\n".join(lines) + "\x1b[J\n")
        else:
            self.stream.write(text + "\n")
        self.stream.flush()

    def sleep(self, seconds: float) -> None:
        if self.fast_mode:
            time.sleep(min(seconds * 0.15, 0.02))
        else:
            time.sleep(seconds)

    # ------------------------------------------------------------------
    # Title / Splash screen
    # ------------------------------------------------------------------
    def render_splash(self, profile: PlayerProfile) -> str:
        w = self.FRAME_WIDTH
        border = "+" + "=" * (w - 2) + "+"
        lines: list[str] = [
            self.c(border, "bright_yellow", "bold"),
            self.c("|" + marquee_strip(w - 2, self._marquee_phase) + "|", "yellow"),
            self.c("|" + " " * (w - 2) + "|", "bright_yellow"),
        ]
        for row in TITLE_BANNER:
            padded = row.center(w - 2)
            lines.append(
                self.c("|", "bright_yellow")
                + self.c(padded, "bright_cyan", "bold")
                + self.c("|", "bright_yellow")
            )
        lines.extend([
            self.c("|" + " " * (w - 2) + "|", "bright_yellow"),
            self.c("|", "bright_yellow")
            + self.c("PURE ASCII ARCADE SLOT MACHINE  ::  5 PAYLINES  ::  WILD & BONUS".center(w - 2), "bright_white", "bold")
            + self.c("|", "bright_yellow"),
            self.c("|" + marquee_strip(w - 2, self._marquee_phase + 2) + "|", "yellow"),
            self.c(border, "bright_yellow", "bold"),
            "",
            "   FEATURE HIGHLIGHTS:",
            "     [*] 9 Custom Pure-ASCII Art Symbols (Zero Emojis!)",
            "     [*] 5 Active Paylines (Top, Mid, Bot, Diagonal \\ and /)",
            "     [*] WILD 2x Multiplier + SCATTER Free Spins (2x Bonus Mode)",
            f"     [*] Progressive Diamond Jackpot: {self.c(money(profile.jackpot), 'bright_cyan', 'bold')}",
            "     [*] Double-or-Nothing ASCII Card Gamble Mini-Game",
            "     [*] Persistent Profile, Stats, History & 10 Achievements",
            "",
            f"   Balance: {self.c(money(profile.balance), 'bright_green', 'bold')}   "
            f"Bank: {self.c(money(profile.bank_balance), 'bright_cyan', 'bold')}   "
            f"Spins: {profile.total_spins}   "
            f"Badges: {len(profile.achievements)}/{len(ACHIEVEMENT_CATALOG)}",
            "",
            self.c("   Press [ENTER] or [SPACE] to step up to the cabinet...", "bright_yellow", "bold"),
        ])
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Main Cabinet Renderer
    # ------------------------------------------------------------------
    def render_cabinet(
        self,
        grid: list[list[str]],
        profile: PlayerProfile,
        *,
        lever: str = "up",
        spinning_cols: set[int] | None = None,
        blur_frame: int = 0,
        last_result: SpinResult | None = None,
        status_message: str = "Press [SPACE] to pull the lever!",
        sound_enabled: bool = False,
        can_gamble: bool = False,
        auto_remaining: int = 0,
        marquee_phase: int | None = None,
    ) -> str:
        phase = self._marquee_phase if marquee_phase is None else marquee_phase
        spinning_cols = spinning_cols or set()
        winning_coords = last_result.winning_coords if last_result else set()
        winning_lines = last_result.winning_lines if last_result else set()

        w = self.FRAME_WIDTH
        lines: list[str] = []

        # Top marquee header
        top_border = "+" + "=" * (w - 2) + "+"
        lines.append(self.c(top_border, "bright_yellow", "bold"))
        lines.append(
            self.c("|", "bright_yellow")
            + self.c(marquee_strip(w - 2, phase), "yellow")
            + self.c("|", "bright_yellow")
        )

        # Title + Progressive Jackpot line
        jp_text = f"JACKPOT: {money(profile.jackpot)}"
        header_left = " IRON REELS // 777 ASCII SLOTS"
        if profile.free_spins > 0:
            header_left = f" *** FREE SPINS (2x): {profile.free_spins} LEFT ***"
        max_left = max(1, (w - 2) - len(jp_text) - 2)
        if len(header_left) > max_left:
            header_left = header_left[:max_left]
        gap = max(1, (w - 2) - len(header_left) - len(jp_text) - 1)
        header_style = ("bright_magenta", "bold") if profile.free_spins > 0 else ("bright_white", "bold")
        header_inner = (
            self.c(header_left, *header_style)
            + " " * gap
            + self.c(jp_text, "bright_cyan", "bold")
            + " "
        )
        lines.append(
            self.c("|", "bright_yellow")
            + pad_visible(truncate_visible(header_inner, w - 2), w - 2)
            + self.c("|", "bright_yellow")
        )
        lines.append(self.c(top_border, "bright_yellow", "bold"))

        # Top cabinet rail with diagonal indicators [4]\ and /[5]
        l4_tag = self._line_tag(4, r"[4]>", profile.active_lines, winning_lines)
        l5_tag = self._line_tag(5, r"<[5]", profile.active_lines, winning_lines)
        top_rail = "+" + ("-" * (TILE_WIDTH + 2) + "+") * COLS
        lines.append(f" {l4_tag} {self.c(top_rail, 'white', 'bold')} {l5_tag}        ")

        # 3 rows of 5-line ASCII symbol tiles + side payline markers + animated lever
        lever_rows = LEVER_FRAMES.get(lever, LEVER_FRAMES["up"])
        body_row_idx = 0

        row_line_map = {0: 2, 1: 1, 2: 3}  # Grid row -> horizontal payline number

        for r in range(ROWS):
            horiz_line_num = row_line_map[r]
            for sub_r in range(TILE_HEIGHT):
                # Left & right payline badges sit centered on sub_r == 2
                if sub_r == 2:
                    left_badge = self._line_tag(
                        horiz_line_num,
                        f"[{horiz_line_num}]>",
                        profile.active_lines,
                        winning_lines,
                    )
                    right_badge = self._line_tag(
                        horiz_line_num,
                        f"<[{horiz_line_num}]",
                        profile.active_lines,
                        winning_lines,
                    )
                else:
                    left_badge = "    "
                    right_badge = "    "

                cells: list[str] = []
                for col in range(COLS):
                    if col in spinning_cols:
                        tile_line = BLUR_TILES[(blur_frame + col + r) % len(BLUR_TILES)][sub_r]
                        styled = self.c(tile_line, "bright_black")
                    else:
                        sym = SYMBOLS[grid[r][col]]
                        tile_line = sym.art[sub_r]
                        if (r, col) in winning_coords:
                            # Highlight winning cells with bold + inverted or bright highlight
                            if sub_r == TILE_HEIGHT - 1:
                                styled = self.c(tile_line, sym.color, "bold", "invert")
                            else:
                                styled = self.c(tile_line, sym.color, "bold")
                        else:
                            styled = self.c(tile_line, sym.color)
                    cells.append(f" {styled} ")

                pipe = self.c("|", "white", "bold")
                reel_str = pipe + pipe.join(cells) + pipe
                lever_part = self.c(lever_rows[body_row_idx], "bright_red" if lever != "up" else "yellow", "bold")
                lines.append(f" {left_badge} {reel_str} {right_badge}{lever_part}")
                body_row_idx += 1

            # Separator between tile rows
            if r < ROWS - 1:
                sep = "+" + ("-" * (TILE_WIDTH + 2) + "+") * COLS
                lever_part = self.c(lever_rows[body_row_idx], "bright_red" if lever != "up" else "yellow", "bold")
                lines.append(f"      {self.c(sep, 'bright_black')}     {lever_part}")
                body_row_idx += 1

        # Bottom cabinet rail with diagonal indicators [5]/ and \[4]
        l5_bot = self._line_tag(5, r"[5]>", profile.active_lines, winning_lines)
        l4_bot = self._line_tag(4, r"<[4]", profile.active_lines, winning_lines)
        lines.append(f" {l5_bot} {self.c(top_rail, 'white', 'bold')} {l4_bot}        ")

        # HUD Status Bar
        total_bet = profile.active_lines * profile.bet_per_line
        bal_str = self.c(f"{money(profile.balance)}", "bright_green", "bold")
        bank_str = self.c(f"{money(profile.bank_balance)}", "bright_cyan", "bold")
        bet_str = self.c(
            f"{money(total_bet)} ({profile.active_lines}L x {money(profile.bet_per_line)})",
            "bright_yellow",
            "bold",
        )
        sfx_tag = "ON" if sound_enabled else "OFF"
        fs_str = self.c(str(profile.free_spins), "bright_magenta", "bold") if profile.free_spins > 0 else "0"
        streak_str = self.c(f"x{profile.current_streak}", "bright_cyan", "bold") if profile.current_streak > 0 else "0"

        lines.append(self.c("+" + "-" * (w - 2) + "+", "white"))
        hud1_inner = f" BAL: {pad_visible(bal_str, 11)} BANK: {pad_visible(bank_str, 11)} BET: {bet_str}"
        lines.append(box_line(hud1_inner, w))
        auto_str = f"  AUTO: {auto_remaining}" if auto_remaining > 0 else ""
        hud2_inner = (
            f" FREE SPINS: {pad_visible(fs_str, 4)} "
            f"STREAK: {pad_visible(streak_str, 5)} "
            f"SFX: {sfx_tag:<3}{auto_str}"
        )
        lines.append(box_line(hud2_inner, w))
        lines.append(self.c("+" + "-" * (w - 2) + "+", "white"))

        # Message & Win Breakdown Box
        lines.extend(self._render_status_panel(last_result, status_message, can_gamble))

        # Controls Bar
        gamble_hint = self.c("[G]GAMBLE ", "bright_magenta", "bold") if can_gamble else self.c("[G]GAMBLE ", "bright_black")
        lines.append(
            " "
            + self.c("[SPACE]", "bright_yellow", "bold") + "SPIN "
            + self.c("[+/-]", "bright_cyan") + "BET "
            + self.c("[L]", "bright_cyan") + "LINES "
            + self.c("[A]", "bright_cyan") + "AUTO "
            + gamble_hint
            + self.c("[P]", "white") + "PAY "
            + self.c("[T]", "white") + "STATS "
            + self.c("[B]", "white") + "BANK "
            + self.c("[S]", "white") + "SFX "
            + self.c("[Q]", "bright_red") + "QUIT"
        )
        return "\n".join(lines)

    def _line_tag(
        self,
        line_num: int,
        text: str,
        active_lines: int,
        winning_lines: set[int],
    ) -> str:
        if line_num in winning_lines:
            return self.c(text, "bright_green", "bold", "invert")
        if line_num <= active_lines:
            return self.c(text, "bright_yellow")
        return self.c(text, "bright_black")

    def _render_status_panel(
        self,
        last_result: SpinResult | None,
        status_message: str,
        can_gamble: bool,
    ) -> list[str]:
        out: list[str] = []
        if last_result is not None and last_result.total_payout > 0:
            header_color = "bright_cyan" if last_result.is_jackpot else (
                "bright_yellow" if last_result.is_big_win else "bright_green"
            )
            tag = "JACKPOT WIN!!" if last_result.is_jackpot else (
                "BIG WIN!" if last_result.is_big_win else "WINNER!"
            )
            fs_tag = " [2x FREE SPIN BONUS]" if last_result.is_free_spin else ""
            out.append(
                " " + self.c(f">>> {tag} +{money(last_result.total_payout)}{fs_tag} <<<", header_color, "bold")
            )
            for lw in last_result.line_wins[:3]:
                sym_name = SYMBOLS[lw.symbol_key].name
                wild_note = f" ({lw.wild_count}x WILD!)" if lw.wild_count > 0 and lw.symbol_key != "wild" else ""
                jp_note = " + JACKPOT!" if lw.triggered_jackpot else ""
                out.append(
                    f"   * Line {lw.line_number} ({lw.line_label.strip()}): "
                    f"{lw.match_count}x {sym_name}{wild_note} -> {self.c(money(lw.payout), 'bright_green', 'bold')}{jp_note}"
                )
            if len(last_result.line_wins) > 3:
                out.append(f"   * ... plus {len(last_result.line_wins) - 3} more winning payline(s)!")
            if last_result.scatter_count >= 2:
                out.append(
                    f"   * SCATTER x{last_result.scatter_count}: "
                    f"{self.c(money(last_result.scatter_payout), 'bright_cyan', 'bold')} "
                    f"+ {self.c(f'{last_result.awarded_free_spins} FREE SPINS!', 'bright_magenta', 'bold')}"
                )
            if can_gamble:
                out.append(
                    "   " + self.c("TIP: Press [G] to risk this win in DOUBLE-OR-NOTHING!", "bright_magenta")
                )
        else:
            out.append(f" >> {self.c(status_message, 'bright_white')}")

        if last_result and last_result.new_achievements:
            names = [ACHIEVEMENT_CATALOG[a][0] for a in last_result.new_achievements]
            out.append(
                " " + self.c(f"[ACHIEVEMENT UNLOCKED] {', '.join(names)}", "bright_yellow", "bold")
            )
        out.append("")
        return out

    # ------------------------------------------------------------------
    # Celebration Banner Overlay
    # ------------------------------------------------------------------
    def play_celebration(self, kind: str, amount: int, extra_text: str = "") -> None:
        banner = {
            "jackpot": JACKPOT_BANNER,
            "big_win": BIG_WIN_BANNER,
            "free_spins": FREE_SPINS_BANNER,
            "game_over": GAME_OVER_BANNER,
        }[kind]
        color = {
            "jackpot": "bright_cyan",
            "big_win": "bright_yellow",
            "free_spins": "bright_magenta",
            "game_over": "bright_red",
        }[kind]

        frames = 6 if (self.is_tty and not self.fast_mode) else 1
        for i in range(frames):
            w = self.FRAME_WIDTH
            border = "+" + "=" * (w - 2) + "+"
            lines = [
                self.c(border, color, "bold"),
                self.c("|" + marquee_strip(w - 2, i) + "|", "bright_yellow"),
                "",
            ]
            if kind in ("jackpot", "big_win"):
                for rain_row in COIN_RAIN_FRAMES[i % len(COIN_RAIN_FRAMES)]:
                    lines.append(self.c(rain_row.center(w), "yellow", "bold"))
                lines.append("")
            for row in banner:
                lines.append(self.c(row.center(w), color, "bold"))
            lines.append("")
            if amount > 0:
                lines.append(self.c(f"TOTAL PAYOUT: {money(amount)}".center(w), "bright_green", "bold"))
            if extra_text:
                lines.append(self.c(extra_text.center(w), "bright_white", "bold"))
            lines.extend([
                "",
                self.c("|" + marquee_strip(w - 2, i + 2) + "|", "bright_yellow"),
                self.c(border, color, "bold"),
            ])
            self.write_frame("\n".join(lines), redraw=(i > 0))
            if frames > 1:
                self.sleep(0.22)

    # ------------------------------------------------------------------
    # Paytable & ASCII Symbol Gallery
    # ------------------------------------------------------------------
    def render_paytable(self, jackpot: int) -> str:
        w = self.FRAME_WIDTH
        lines = [
            self.c("+" + "=" * (w - 2) + "+", "bright_yellow", "bold"),
            self.c("|" + "PAYTABLE & PURE ASCII SYMBOL GALLERY".center(w - 2) + "|", "bright_cyan", "bold"),
            self.c("+" + "=" * (w - 2) + "+", "bright_yellow", "bold"),
            "",
            " SYMBOL    | 3-OF-A-KIND | SPECIAL / RULES",
            " ----------+-------------+----------------------------------------",
        ]
        for key in SYMBOL_ORDER:
            sym = SYMBOLS[key]
            if sym.is_scatter:
                pay_str = "2=2x 3=10x"
            elif sym.is_jackpot:
                pay_str = f"{sym.payout_3}x + JP!"
            elif sym.payout_2 > 0:
                pay_str = f"{sym.payout_3}x (2={sym.payout_2}x)"
            else:
                pay_str = f"{sym.payout_3}x line"
            name_col = self.c(f"{sym.name:<9}", sym.color, "bold")
            lines.append(f" {name_col} | {pay_str:<11} | {sym.description}")

        lines.extend([
            "",
            self.c(" PAYLINE MAP (5 ACTIVE LINES):", "bright_yellow", "bold"),
            "   Line 1 (MID): [ . . . ] / [ X X X ] / [ . . . ]",
            "   Line 2 (TOP): [ X X X ] / [ . . . ] / [ . . . ]",
            "   Line 3 (BOT): [ . . . ] / [ . . . ] / [ X X X ]",
            "   Line 4 (D\\ ): [ X . . ] / [ . X . ] / [ . . X ]",
            "   Line 5 (D/ ): [ . . X ] / [ . X . ] / [ X . . ]",
            "",
            f" Current Progressive Jackpot: {self.c(money(jackpot), 'bright_cyan', 'bold')} (5% of every paid spin)",
            "",
            self.c(" Press any key to return to the cabinet...", "bright_yellow"),
        ])
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Stats, Spin History, and Achievements
    # ------------------------------------------------------------------
    def render_stats(self, profile: PlayerProfile) -> str:
        w = self.FRAME_WIDTH
        net_color = "bright_green" if profile.net_profit >= 0 else "bright_red"
        lines = [
            self.c("+" + "=" * (w - 2) + "+", "bright_yellow", "bold"),
            self.c("|" + "PLAYER STATISTICS, HISTORY & ACHIEVEMENTS".center(w - 2) + "|", "bright_cyan", "bold"),
            self.c("+" + "=" * (w - 2) + "+", "bright_yellow", "bold"),
            "",
            f"  Playable Bal   : {pad_visible(self.c(money(profile.balance), 'bright_green', 'bold'), 16)} Total Spins  : {profile.total_spins}",
            f"  Bank Vault     : {pad_visible(self.c(money(profile.bank_balance), 'bright_cyan', 'bold'), 16)} Win Rate     : {profile.win_rate_percent:.1f}%",
            f"  Total Buy-Ins  : {money(profile.total_deposited):<16} Observed RTP : {profile.rtp_percent:.1f}%",
            f"  Total Wagered  : {money(profile.total_wagered):<16} Biggest Win  : {money(profile.biggest_win)}",
            f"  Total Won      : {money(profile.total_won):<16} Best Streak  : {profile.best_streak}",
            f"  Net Profit     : {pad_visible(self.c(money(profile.net_profit), net_color, 'bold'), 16)} Gambles Won  : {profile.gambles_won}/{profile.gambles_played}",
            f"  Jackpots Won   : {profile.jackpots_won:<16} Total Wealth : {money(profile.total_wealth)}",
            "",
            self.c(f" ACHIEVEMENTS ({len(profile.achievements)}/{len(ACHIEVEMENT_CATALOG)}):", "bright_yellow", "bold"),
        ]
        for ach_id, (title, desc) in ACHIEVEMENT_CATALOG.items():
            unlocked = ach_id in profile.achievements
            badge = self.c("[X]", "bright_green", "bold") if unlocked else self.c("[ ]", "bright_black")
            name_styled = self.c(f"{title:<15}", "bright_white", "bold") if unlocked else self.c(f"{title:<15}", "bright_black")
            lines.append(f"  {badge} {name_styled} - {desc}")

        lines.extend([
            "",
            self.c(" RECENT SPINS (LAST 6):", "bright_yellow", "bold"),
            "  TIME     | BET      | WIN       | NET       | RESULT",
            "  ---------+----------+-----------+-----------+------------------",
        ])
        if not profile.history:
            lines.append("  (No spins recorded yet.)")
        else:
            for rec in profile.history[:6]:
                bet_lbl = "FREE" if rec.get("free_spin") else money(rec["bet"])
                net_val = rec["net"]
                net_str = f"+{money(net_val)}" if net_val > 0 else money(net_val)
                lines.append(
                    f"  {rec['timestamp']:<8} | {bet_lbl:<8} | {money(rec['payout']):<9} | {net_str:<9} | {rec['note']}"
                )
        lines.extend([
            "",
            self.c(" Press any key to return to the cabinet...", "bright_yellow"),
        ])
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Double-or-Nothing Card Gamble Screen
    # ------------------------------------------------------------------
    def render_gamble(
        self,
        pot: int,
        round_num: int,
        max_rounds: int,
        card: GambleCard | None = None,
        outcome_msg: str = "",
    ) -> str:
        w = self.FRAME_WIDTH
        lines = [
            self.c("+" + "=" * (w - 2) + "+", "bright_magenta", "bold"),
            self.c("|" + "DOUBLE-OR-NOTHING // ASCII CARD GAMBLE".center(w - 2) + "|", "bright_yellow", "bold"),
            self.c("+" + "=" * (w - 2) + "+", "bright_magenta", "bold"),
            "",
            f"   Current Pot : {self.c(money(pot), 'bright_green', 'bold')}    "
            f"Next Win : {self.c(money(pot * 2), 'bright_cyan', 'bold')}    "
            f"Round : {round_num}/{max_rounds}",
            "",
        ]
        if card is None:
            art = ascii_card_back()
            card_color = "bright_white"
        else:
            art = ascii_card_front(card.rank, card.suit)
            card_color = "bright_red" if card.color == "RED" else "bright_cyan"

        for row in art:
            lines.append(" " * 26 + self.c(row, card_color, "bold"))

        lines.append("")
        if card is not None:
            lines.append(
                f"   Drawn Card: {self.c(f'{card.rank} of {card.suit} ({card.color})', card_color, 'bold')}"
            )
        if outcome_msg:
            lines.append(f"   >> {outcome_msg}")
        lines.append("")
        if card is None:
            lines.append(
                "   Choose: "
                + self.c("[R] RED (Hearts/Diamonds)", "bright_red", "bold")
                + "   "
                + self.c("[B] BLACK (Spades/Clubs)", "bright_cyan", "bold")
                + "   "
                + self.c("[C] COLLECT", "bright_green", "bold")
            )
        else:
            lines.append("   Press [ENTER] / [SPACE] to continue...")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Bank Vault / Deposit / Withdraw / Bailout Screen
    # ------------------------------------------------------------------
    def render_bank(self, profile: PlayerProfile, note: str = "") -> str:
        w = self.FRAME_WIDTH
        bailout_line = (
            self.c("     [F] Claim Emergency Bailout (+$1,000 when completely broke)", "bright_green", "bold")
            if profile.can_claim_bailout
            else self.c("     [F] Emergency Bailout (locked: available only at $0 total)", "bright_black")
        )
        lines = [
            self.c("+" + "=" * (w - 2) + "+", "bright_green", "bold"),
            self.c("|" + "BANK VAULT // SAFE STORAGE & PROFILE MANAGEMENT".center(w - 2) + "|", "bright_white", "bold"),
            self.c("+" + "=" * (w - 2) + "+", "bright_green", "bold"),
            "",
            f"   Playable Balance : {self.c(money(profile.balance), 'bright_green', 'bold')}",
            f"   Bank Vault (Safe): {self.c(money(profile.bank_balance), 'bright_cyan', 'bold')}",
            f"   Total Wealth     : {self.c(money(profile.total_wealth), 'bright_yellow', 'bold')}",
            f"   Progressive JP   : {self.c(money(profile.jackpot), 'cyan', 'bold')}",
            "",
            "   VAULT ACTIONS (moves YOUR money safely between Balance & Bank):",
            "     [1] Deposit to Bank Vault   (Balance -> Bank, custom/half/all)",
            "     [2] Quick Deposit 50%       (Half of Balance -> Bank Vault)",
            "     [3] Withdraw from Bank      (Bank -> Balance, custom/half/all)",
            "     [4] Withdraw ALL from Bank  (Entire Bank Vault -> Balance)",
            bailout_line,
            "     [R] Reset Entire Profile    ($1,000 balance, $0 bank, fresh stats)",
            "     [Q] Back to Slot Cabinet",
            "",
        ]
        if note:
            lines.append("   >> " + self.c(note, "bright_yellow", "bold"))
            lines.append("")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Animated Spin Sequence
    # ------------------------------------------------------------------
    def animate_spin(
        self,
        final_grid: list[list[str]],
        profile: PlayerProfile,
        sound_enabled: bool = False,
        auto_remaining: int = 0,
        on_lever=None,
        on_lock=None,
    ) -> None:
        """Animate lever pull + left-to-right staggered reel cascade with suspense slowdown."""
        if not self.is_tty:
            # Non-TTY: render clean lever-down + final locked frame only
            return

        self.hide_cursor()
        try:
            # Phase 1: Lever pull animation (mid -> down)
            if on_lever:
                on_lever()
            for lever_pos in ("mid", "down"):
                self._marquee_phase = (self._marquee_phase + 1) % 4
                frame = self.render_cabinet(
                    final_grid,
                    profile,
                    lever=lever_pos,
                    spinning_cols={0, 1, 2},
                    blur_frame=self._marquee_phase,
                    status_message="Pulling the lever...",
                    sound_enabled=sound_enabled,
                    auto_remaining=auto_remaining,
                )
                self.write_frame(frame, redraw=True)
                self.sleep(0.08)

            # Phase 2: Cascade stop col 0 -> col 1 -> col 2
            # Add extra suspense frames on reel 2 if reel 0 & 1 show promising matches
            col0_syms = {final_grid[r][0] for r in range(ROWS)}
            col1_syms = {final_grid[r][1] for r in range(ROWS)}
            suspense = bool(col0_syms & col1_syms) or ("scatter" in col0_syms and "scatter" in col1_syms)

            steps_per_col = [5, 5, 9 if suspense else 5]
            if self.fast_mode:
                steps_per_col = [2, 2, 3]

            spinning = {0, 1, 2}
            for col_to_lock in range(COLS):
                for step in range(steps_per_col[col_to_lock]):
                    self._marquee_phase = (self._marquee_phase + 1) % 4
                    msg = (
                        "HOLD ON... REEL 3 SLOWING DOWN!"
                        if (col_to_lock == 2 and suspense and step >= 3)
                        else f"Spinning reels... ({col_to_lock}/3 locked)"
                    )
                    frame = self.render_cabinet(
                        final_grid,
                        profile,
                        lever="up",
                        spinning_cols=set(spinning),
                        blur_frame=step,
                        status_message=msg,
                        sound_enabled=sound_enabled,
                        auto_remaining=auto_remaining,
                    )
                    self.write_frame(frame, redraw=True)
                    delay = 0.09 if (col_to_lock == 2 and suspense and step >= 4) else 0.055
                    self.sleep(delay)

                spinning.discard(col_to_lock)
                if on_lock:
                    on_lock(col_to_lock)
        finally:
            self.show_cursor()
