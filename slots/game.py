"""Interactive game controller, cross-platform single-key input, auto-spin, and demo mode."""

from __future__ import annotations

import os
import sys

from slots.audio import SoundEngine
from slots.engine import BET_STEPS, PAYLINES, SlotEngine, SpinResult
from slots.storage import DEFAULT_STARTING_BALANCE, PlayerProfile, ProfileStore
from slots.ui import TerminalUI, money


def read_key(prompt_fallback: str = "> ") -> str:
    """Read a single keypress without Enter on TTY, or line input when piped."""
    if not sys.stdin.isatty():
        line = sys.stdin.readline()
        if not line:
            return "q"
        stripped = line.strip()
        return stripped[0].lower() if stripped else " "

    if os.name == "nt":
        import msvcrt

        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            # Consume extended arrow/function key code
            code = msvcrt.getwch()
            arrow_map = {"H": "+", "P": "-", "K": "-", "M": "+"}
            return arrow_map.get(code, "")
        if ch in ("\r", "\n"):
            return " "
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch.lower()
    else:
        import termios
        import tty

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch in ("\r", "\n"):
                return " "
            if ch == "\x03":
                raise KeyboardInterrupt
            return ch.lower()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)


def key_pressed_nonblocking() -> bool:
    """Return True if a key is waiting in stdin buffer (used to cancel auto-spin)."""
    if not sys.stdin.isatty():
        return False
    if os.name == "nt":
        import msvcrt

        if msvcrt.kbhit():
            msvcrt.getwch()
            return True
        return False
    try:
        import select

        ready, _, _ = select.select([sys.stdin], [], [], 0)
        if ready:
            sys.stdin.read(1)
            return True
    except Exception:
        pass
    return False


def _parse_amount(raw: str, available: int) -> int | None:
    """Parse player currency input (supports '$500', '1,000', 'all', 'half')."""
    cleaned = raw.strip().lower().replace("$", "").replace(",", "").replace(" ", "")
    if not cleaned:
        return None
    if cleaned in ("all", "max"):
        return available
    if cleaned == "half":
        return available // 2
    try:
        return int(cleaned)
    except ValueError:
        return None


class SlotGame:
    """Orchestrates UI, SlotEngine, SoundEngine, and ProfileStore."""

    def __init__(
        self,
        *,
        store: ProfileStore | None = None,
        engine: SlotEngine | None = None,
        ui: TerminalUI | None = None,
        sound: SoundEngine | None = None,
        starting_balance_override: int | None = None,
    ) -> None:
        self.store = store if store is not None else ProfileStore()
        self.engine = engine if engine is not None else SlotEngine()
        self.ui = ui if ui is not None else TerminalUI()
        self.sound = sound if sound is not None else SoundEngine(enabled=True)
        self.profile: PlayerProfile = self.store.load()
        if starting_balance_override is not None and starting_balance_override > 0:
            diff = starting_balance_override - self.profile.balance
            self.profile.balance = starting_balance_override
            if diff > 0:
                self.profile.total_deposited += diff
        self.grid: list[list[str]] = self.engine.generate_grid()
        self.last_result: SpinResult | None = None
        self.gamble_pot: int = 0
        self.status_message: str = "Welcome to IRON REELS! Press [SPACE] to spin."

    def _fit_bet_to_balance(self) -> None:
        """If balance cannot cover current bet (and no free spins), auto-lower bet if possible."""
        if self.profile.free_spins > 0:
            return
        if self.profile.balance <= 0:
            return
        if self.profile.active_lines * self.profile.bet_per_line <= self.profile.balance:
            return
        # Lower bet_per_line first
        for step in reversed(BET_STEPS):
            if step * self.profile.active_lines <= self.profile.balance:
                self.profile.bet_per_line = step
                return
        # Otherwise lower active lines to fit $1/line
        self.profile.bet_per_line = 1
        self.profile.active_lines = max(1, min(len(PAYLINES), self.profile.balance))

    def _change_bet(self, direction: int) -> None:
        self.gamble_pot = 0
        try:
            idx = BET_STEPS.index(self.profile.bet_per_line)
        except ValueError:
            idx = 0
        new_idx = max(0, min(len(BET_STEPS) - 1, idx + direction))
        candidate = BET_STEPS[new_idx]
        if candidate * self.profile.active_lines > self.profile.balance and self.profile.free_spins == 0:
            self.status_message = (
                f"Need {money(candidate * self.profile.active_lines)} for {money(candidate)}/line "
                f"across {self.profile.active_lines} lines."
            )
            return
        self.profile.bet_per_line = candidate
        self.status_message = (
            f"Bet set to {money(candidate)}/line "
            f"(Total: {money(candidate * self.profile.active_lines)})."
        )

    def _cycle_lines(self) -> None:
        self.gamble_pot = 0
        nxt = (self.profile.active_lines % len(PAYLINES)) + 1
        self.profile.active_lines = nxt
        self._fit_bet_to_balance()
        self.status_message = (
            f"Active paylines: {self.profile.active_lines} "
            f"(Total bet: {money(self.profile.active_lines * self.profile.bet_per_line)})."
        )

    def _perform_spin(
        self,
        forced_grid: list[list[str]] | None = None,
        auto_remaining: int = 0,
    ) -> SpinResult | None:
        self._fit_bet_to_balance()
        if self.profile.free_spins == 0 and self.profile.balance < self.profile.active_lines * self.profile.bet_per_line:
            if self.profile.bank_balance > 0:
                self.status_message = "Playable balance is $0! Press [B] BANK to withdraw from your Vault."
            else:
                self.status_message = "Out of credits! Press [B] BANK to claim a $1,000 Bailout or Reset."
            return None

        # Pre-generate or use forced grid so animation stops on exact outcome
        grid = forced_grid if forced_grid is not None else self.engine.generate_grid()
        self.ui.animate_spin(
            grid,
            self.profile,
            sound_enabled=self.sound.enabled,
            auto_remaining=auto_remaining,
            on_lever=self.sound.lever_pull,
            on_lock=self.sound.reel_lock,
        )

        result = self.engine.execute_spin(self.profile, forced_grid=grid)
        self.grid = result.grid
        self.last_result = result
        self.gamble_pot = result.total_payout if (result.total_payout > 0 and not result.is_jackpot) else 0
        self.store.save(self.profile)

        # Audio & Celebration banners
        if result.is_jackpot:
            self.sound.jackpot()
            self.ui.play_celebration(
                "jackpot",
                result.total_payout,
                "TRIPLE DIAMOND PROGRESSIVE JACKPOT HIT!",
            )
        elif result.awarded_free_spins > 0:
            self.sound.bonus_trigger()
            self.ui.play_celebration(
                "free_spins",
                result.total_payout,
                f"+{result.awarded_free_spins} FREE SPINS AWARDED (ALL WINS 2x)!",
            )
        elif result.is_big_win:
            self.sound.big_win()
            self.ui.play_celebration(
                "big_win",
                result.total_payout,
                "MASSIVE PAYLINE HIT!",
            )
        elif result.total_payout > 0:
            self.sound.small_win()
        else:
            self.sound.lose()
            self.status_message = "No win this spin. Pull again!"

        if self.profile.balance <= 0 and self.profile.free_spins == 0:
            if self.profile.bank_balance > 0:
                self.status_message = (
                    f"Playable balance is $0 ({money(self.profile.bank_balance)} safe in Bank). "
                    "Press [B] to withdraw!"
                )
            else:
                self.ui.play_celebration(
                    "game_over",
                    0,
                    "OUT OF CREDITS! Visit [B] BANK for a $1,000 Bailout or Reset.",
                )
                self.status_message = "Out of credits! Press [B] BANK for a bailout or [Q] to quit."

        return result

    def _run_gamble(self) -> None:
        if self.gamble_pot <= 0 or self.gamble_pot > self.profile.balance:
            self.gamble_pot = 0
            self.status_message = "No recent win available to gamble!"
            return
        max_rounds = 3
        pot = self.gamble_pot
        self.gamble_pot = 0

        for round_num in range(1, max_rounds + 1):
            self.ui.write_frame(self.ui.render_gamble(pot, round_num, max_rounds))
            while True:
                key = read_key()
                if key in ("r", "b", "c", "q"):
                    break
            if key in ("c", "q"):
                self.status_message = f"Collected {money(pot)} from Double-or-Nothing!"
                self.store.save(self.profile)
                return

            guess = "RED" if key == "r" else "BLACK"
            won, card, new_pot = self.engine.resolve_gamble(self.profile, pot, guess)
            self.store.save(self.profile)

            if won:
                self.sound.big_win()
                pot = new_pot
                msg = f"YOU GUESSED {guess}! POT DOUBLED TO {money(pot)}!"
                self.ui.write_frame(self.ui.render_gamble(pot, round_num, max_rounds, card=card, outcome_msg=msg))
                read_key()
                if round_num == max_rounds:
                    self.status_message = f"MAX GAMBLE WIN! Collected {money(pot)}!"
                    return
            else:
                self.sound.lose()
                msg = f"Guessed {guess}, card was {card.color}. Pot forfeited!"
                self.ui.write_frame(self.ui.render_gamble(0, round_num, max_rounds, card=card, outcome_msg=msg))
                read_key()
                self.status_message = "Double-or-Nothing lost. Better luck next spin!"
                return

    def _run_bank(self) -> None:
        # Entering the bank ends any pending post-spin gamble window (prevents zero-risk gamble exploit)
        self.gamble_pot = 0
        note = ""
        while True:
            self.ui.write_frame(self.ui.render_bank(self.profile, note=note))
            key = read_key()
            if key == "1":
                # Deposit custom amount from playable balance -> Bank Vault
                if self.profile.balance <= 0:
                    note = "No funds in playable balance to deposit."
                    continue
                self.ui.show_cursor()
                try:
                    raw = input(
                        f"   Deposit into Bank Vault (max {money(self.profile.balance)}, or 'half'/'all'): "
                    )
                    amt = _parse_amount(raw, self.profile.balance)
                    if amt is None or amt <= 0:
                        note = "Enter a positive amount (or 'half' / 'all')."
                    elif amt > self.profile.balance:
                        note = f"You only have {money(self.profile.balance)} in your playable balance."
                    else:
                        self.profile.deposit_to_bank(amt)
                        self.store.save(self.profile)
                        note = f"Deposited {money(amt)} from Balance -> Bank Vault!"
                except (ValueError, EOFError):
                    note = "Invalid amount entered."
            elif key == "2":
                # Quick deposit 50% of playable balance -> Bank Vault
                half = self.profile.balance // 2
                if half <= 0:
                    note = "Need at least $2 in playable balance to deposit half."
                else:
                    self.profile.deposit_to_bank(half)
                    self.store.save(self.profile)
                    note = f"Deposited {money(half)} (50%) into Bank Vault!"
            elif key == "3":
                # Withdraw custom amount from Bank Vault -> playable balance
                if self.profile.bank_balance <= 0:
                    note = "Your Bank Vault is empty."
                    continue
                self.ui.show_cursor()
                try:
                    raw = input(
                        f"   Withdraw from Bank Vault (max {money(self.profile.bank_balance)}, or 'half'/'all'): "
                    )
                    amt = _parse_amount(raw, self.profile.bank_balance)
                    if amt is None or amt <= 0:
                        note = "Enter a positive amount (or 'half' / 'all')."
                    elif amt > self.profile.bank_balance:
                        note = f"You only have {money(self.profile.bank_balance)} in your Bank Vault."
                    else:
                        self.profile.withdraw_from_bank(amt)
                        self.store.save(self.profile)
                        note = f"Withdrew {money(amt)} from Bank Vault -> Balance!"
                except (ValueError, EOFError):
                    note = "Invalid amount entered."
            elif key == "4":
                # Withdraw ALL from Bank Vault -> playable balance
                if self.profile.bank_balance <= 0:
                    note = "Your Bank Vault is empty."
                else:
                    amt = self.profile.bank_balance
                    self.profile.withdraw_from_bank(amt)
                    self.store.save(self.profile)
                    note = f"Withdrew all {money(amt)} from Bank Vault -> Balance!"
            elif key == "f":
                # Emergency $1,000 Bailout (ONLY when completely broke!)
                if not self.profile.can_claim_bailout:
                    note = "Bailout is only available when Balance, Bank Vault, and Free Spins are all $0!"
                else:
                    self.profile.claim_bailout(DEFAULT_STARTING_BALANCE)
                    self.store.save(self.profile)
                    note = f"Emergency Bailout granted: +{money(DEFAULT_STARTING_BALANCE)} to playable balance."
            elif key == "r":
                self.profile.reset(DEFAULT_STARTING_BALANCE)
                self.last_result = None
                self.gamble_pot = 0
                self.store.save(self.profile)
                note = "Profile reset to $1,000 balance, $0 bank, and fresh stats."
            elif key in ("q", " "):
                self._fit_bet_to_balance()
                self.status_message = (
                    f"Balance: {money(self.profile.balance)} | Bank: {money(self.profile.bank_balance)}. Ready to spin!"
                )
                return

    def _run_auto_spin(self, count: int = 5) -> None:
        self.gamble_pot = 0
        for remaining in range(count, 0, -1):
            if key_pressed_nonblocking():
                self.status_message = "Auto-spin stopped by player."
                return
            res = self._perform_spin(auto_remaining=remaining)
            if res is None:
                return
            frame = self.ui.render_cabinet(
                self.grid,
                self.profile,
                last_result=self.last_result,
                status_message=self.status_message,
                sound_enabled=self.sound.enabled,
                can_gamble=False,
                auto_remaining=remaining - 1,
            )
            self.ui.write_frame(frame, redraw=True)
            if res.is_jackpot or res.is_big_win:
                self.status_message = "Auto-spin paused on major win!"
                return
            if self.profile.balance <= 0 and self.profile.free_spins == 0:
                return
            self.ui.sleep(0.55)
        self.status_message = f"Completed {count} auto-spins!"

    def run_interactive(self) -> None:
        """Launch the full interactive ASCII terminal cabinet."""
        try:
            # Show splash screen
            self.ui.write_frame(self.ui.render_splash(self.profile))
            key = read_key()
            if key == "q":
                return

            while True:
                frame = self.ui.render_cabinet(
                    self.grid,
                    self.profile,
                    last_result=self.last_result,
                    status_message=self.status_message,
                    sound_enabled=self.sound.enabled,
                    can_gamble=self.gamble_pot > 0,
                )
                self.ui.write_frame(frame, redraw=False)

                key = read_key()
                if key == " ":
                    self._perform_spin()
                elif key in ("+", "=", "]"):
                    self._change_bet(+1)
                elif key in ("-", "_", "["):
                    self._change_bet(-1)
                elif key == "l":
                    self._cycle_lines()
                elif key == "a":
                    self._run_auto_spin(5)
                elif key == "g":
                    self._run_gamble()
                elif key == "p":
                    self.ui.write_frame(self.ui.render_paytable(self.profile.jackpot))
                    read_key()
                elif key == "t":
                    self.ui.write_frame(self.ui.render_stats(self.profile))
                    read_key()
                elif key == "b":
                    self._run_bank()
                elif key == "s":
                    state = self.sound.toggle()
                    self.status_message = f"Retro sound effects {'ENABLED' if state else 'DISABLED'}."
                elif key == "q":
                    self.store.save(self.profile)
                    self.ui.clear()
                    print("+" + "=" * 54 + "+")
                    print("|  THANKS FOR PLAYING IRON REELS // ASCII SLOTS!       |")
                    print(f"|  Playable Bal  : {money(self.profile.balance):<35} |")
                    print(f"|  Bank Vault    : {money(self.profile.bank_balance):<35} |")
                    print(f"|  Total Spins   : {self.profile.total_spins:<35} |")
                    print(f"|  Biggest Win   : {money(self.profile.biggest_win):<35} |")
                    print("+" + "=" * 54 + "+")
                    return
        except KeyboardInterrupt:
            self.store.save(self.profile)
            self.ui.show_cursor()
            print("\nSession saved. Goodbye!")

    def run_demo(self, spins: int = 5) -> None:
        """Automated non-interactive showcase showing splash, spins, features, paytable, and stats."""
        # Use an ephemeral profile and no-op save so demo does not touch save_data.json
        original_save = self.store.save
        self.store.save = lambda _profile: None  # type: ignore[method-assign]
        try:
            self.profile = PlayerProfile(balance=1000, bet_per_line=20, active_lines=5)
            self.ui.write_frame(self.ui.render_splash(self.profile))

            # Scripted highlights + live RNG spins so the demo showcases multiple features
            scripted: dict[int, list[list[str]]] = {
                1: [
                    ["lemon", "wild", "bell"],
                    ["seven", "wild", "seven"],
                    ["cherry", "cherry", "bar"],
                ],
                2: [
                    ["scatter", "bar", "lemon"],
                    ["bell", "scatter", "clover"],
                    ["cherry", "lemon", "scatter"],
                ],
            }

            for idx in range(1, spins + 1):
                forced = scripted.get(idx)
                res = self._perform_spin(forced_grid=forced)
                if res is None:
                    break
                frame = self.ui.render_cabinet(
                    self.grid,
                    self.profile,
                    last_result=self.last_result,
                    status_message=self.status_message,
                    sound_enabled=False,
                    can_gamble=self.gamble_pot > 0,
                )
                self.ui.write_frame(frame)
                if idx == 1 and self.gamble_pot > 0:
                    # Demonstrate one Double-or-Nothing flip
                    won, card, new_pot = self.engine.resolve_gamble(
                        self.profile, self.gamble_pot, "RED"
                    )
                    msg = (
                        f"DEMO GAMBLE WON! Pot doubled to {money(new_pot)}!"
                        if won
                        else f"DEMO GAMBLE LOST! Card was {card.color}."
                    )
                    self.ui.write_frame(
                        self.ui.render_gamble(new_pot, 1, 3, card=card, outcome_msg=msg)
                    )
                    self.gamble_pot = 0

            self.ui.write_frame(self.ui.render_paytable(self.profile.jackpot))
            self.ui.write_frame(self.ui.render_stats(self.profile))
        finally:
            self.store.save = original_save  # type: ignore[method-assign]
