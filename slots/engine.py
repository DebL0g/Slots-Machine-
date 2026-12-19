"""Core slot machine math engine: 5 paylines, wild multipliers, scatters, jackpots, gamble."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from slots.storage import DEFAULT_JACKPOT, PlayerProfile, SpinRecord, now_stamp
from slots.symbols import SYMBOLS

ROWS = 3
COLS = 3

# 5 classic arcade paylines: (line_number, label, list of (row, col) coordinates)
PAYLINES: tuple[tuple[int, str, tuple[tuple[int, int], ...]], ...] = (
    (1, "MID ", ((1, 0), (1, 1), (1, 2))),
    (2, "TOP ", ((0, 0), (0, 1), (0, 2))),
    (3, "BOT ", ((2, 0), (2, 1), (2, 2))),
    (4, "D\\  ", ((0, 0), (1, 1), (2, 2))),
    (5, "D/  ", ((2, 0), (1, 1), (0, 2))),
)

BET_STEPS: tuple[int, ...] = (1, 2, 5, 10, 25, 50, 100, 250, 500)

CARD_RANKS: tuple[str, ...] = (
    "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"
)
CARD_SUITS: tuple[tuple[str, str], ...] = (
    ("HEARTS", "RED"),
    ("DIAMONDS", "RED"),
    ("SPADES", "BLACK"),
    ("CLUBS", "BLACK"),
)


@dataclass(frozen=True)
class LineWin:
    line_number: int
    line_label: str
    symbol_key: str
    match_count: int
    wild_count: int
    base_multiplier: int
    payout: int
    coords: tuple[tuple[int, int], ...]
    triggered_jackpot: bool = False


@dataclass
class SpinResult:
    grid: list[list[str]]                  # 3x3 matrix: grid[row][col]
    active_lines: int
    bet_per_line: int
    total_bet: int
    is_free_spin: bool
    free_spin_multiplier: int
    line_wins: list[LineWin] = field(default_factory=list)
    scatter_count: int = 0
    scatter_coords: list[tuple[int, int]] = field(default_factory=list)
    scatter_payout: int = 0
    awarded_free_spins: int = 0
    jackpot_won: int = 0
    total_payout: int = 0
    new_achievements: list[str] = field(default_factory=list)

    @property
    def winning_coords(self) -> set[tuple[int, int]]:
        coords: set[tuple[int, int]] = set()
        for lw in self.line_wins:
            coords.update(lw.coords)
        if self.scatter_payout > 0 or self.awarded_free_spins > 0:
            coords.update(self.scatter_coords)
        return coords

    @property
    def winning_lines(self) -> set[int]:
        return {lw.line_number for lw in self.line_wins}

    @property
    def is_big_win(self) -> bool:
        ref = max(1, self.bet_per_line * self.active_lines)
        return self.total_payout >= ref * 12

    @property
    def is_jackpot(self) -> bool:
        return self.jackpot_won > 0


@dataclass(frozen=True)
class GambleCard:
    rank: str
    suit: str
    color: str  # "RED" or "BLACK"


class SlotEngine:
    """Weighted reel generator, payline evaluator, and profile state updater."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng if rng is not None else random.Random()
        self._pool: list[str] = []
        for key, sym in SYMBOLS.items():
            self._pool.extend([key] * sym.weight)

    def random_symbol(self) -> str:
        return self.rng.choice(self._pool)

    def generate_grid(self) -> list[list[str]]:
        """Generate a 3x3 grid of symbol keys (at most 1 scatter per column for fairness)."""
        grid: list[list[str]] = [["cherry"] * COLS for _ in range(ROWS)]
        for col in range(COLS):
            col_has_scatter = False
            for row in range(ROWS):
                sym = self.random_symbol()
                if sym == "scatter" and col_has_scatter:
                    while sym == "scatter":
                        sym = self.random_symbol()
                if sym == "scatter":
                    col_has_scatter = True
                grid[row][col] = sym
        return grid

    def evaluate_grid(
        self,
        grid: list[list[str]],
        active_lines: int,
        bet_per_line: int,
        is_free_spin: bool = False,
        current_jackpot: int = DEFAULT_JACKPOT,
    ) -> SpinResult:
        """Evaluate all active paylines, wild multipliers, scatters, and jackpot."""
        active_lines = max(1, min(len(PAYLINES), active_lines))
        bet_per_line = max(1, bet_per_line)
        base_total_bet = active_lines * bet_per_line
        actual_bet = 0 if is_free_spin else base_total_bet
        fs_mult = 2 if is_free_spin else 1

        line_wins: list[LineWin] = []
        jackpot_won = 0
        jackpot_pool = current_jackpot

        for line_num, label, coords in PAYLINES[:active_lines]:
            syms = [grid[r][c] for r, c in coords]
            lw = self._evaluate_line(
                line_num, label, coords, syms, bet_per_line, fs_mult
            )
            if lw is not None:
                line_wins.append(lw)
                if lw.triggered_jackpot and jackpot_pool > 0:
                    jackpot_won += jackpot_pool
                    jackpot_pool = 0  # Jackpot only awarded once per spin

        # Scatter check anywhere on the 3x3 grid
        scatter_coords = [
            (r, c)
            for r in range(ROWS)
            for c in range(COLS)
            if grid[r][c] == "scatter"
        ]
        scatter_count = len(scatter_coords)
        scatter_payout = 0
        awarded_free_spins = 0
        if scatter_count == 2:
            scatter_payout = base_total_bet * 2 * fs_mult
            awarded_free_spins = 3
        elif scatter_count >= 3:
            scatter_payout = base_total_bet * 10 * fs_mult
            awarded_free_spins = 8

        total_payout = (
            sum(lw.payout for lw in line_wins)
            + scatter_payout
            + jackpot_won
        )

        return SpinResult(
            grid=grid,
            active_lines=active_lines,
            bet_per_line=bet_per_line,
            total_bet=actual_bet,
            is_free_spin=is_free_spin,
            free_spin_multiplier=fs_mult,
            line_wins=line_wins,
            scatter_count=scatter_count,
            scatter_coords=scatter_coords,
            scatter_payout=scatter_payout,
            awarded_free_spins=awarded_free_spins,
            jackpot_won=jackpot_won,
            total_payout=total_payout,
        )

    def _evaluate_line(
        self,
        line_num: int,
        label: str,
        coords: tuple[tuple[int, int], ...],
        syms: list[str],
        bet_per_line: int,
        fs_mult: int,
    ) -> LineWin | None:
        # Scatters cannot participate in line wins
        if any(SYMBOLS[s].is_scatter for s in syms):
            # Still allow 2-cherry left-to-right if col 2 is scatter
            return self._check_two_cherry(
                line_num, label, coords, syms, bet_per_line, fs_mult
            )

        wild_count = sum(1 for s in syms if SYMBOLS[s].is_wild)
        non_wilds = [s for s in syms if not SYMBOLS[s].is_wild]

        # Case 1: Three WILDs
        if wild_count == 3:
            base_mult = SYMBOLS["wild"].payout_3
            payout = base_mult * bet_per_line * fs_mult
            return LineWin(
                line_number=line_num,
                line_label=label,
                symbol_key="wild",
                match_count=3,
                wild_count=3,
                base_multiplier=base_mult,
                payout=payout,
                coords=coords,
            )

        # Case 2: All non-wilds match (3-of-a-kind, possibly with 1 or 2 WILDs)
        if len(set(non_wilds)) == 1:
            base_key = non_wilds[0]
            sym = SYMBOLS[base_key]
            wild_boost = 2 ** wild_count
            base_mult = sym.payout_3 * wild_boost
            payout = base_mult * bet_per_line * fs_mult
            triggered_jackpot = sym.is_jackpot and wild_count == 0
            return LineWin(
                line_number=line_num,
                line_label=label,
                symbol_key=base_key,
                match_count=3,
                wild_count=wild_count,
                base_multiplier=base_mult,
                payout=payout,
                coords=coords,
                triggered_jackpot=triggered_jackpot,
            )

        # Case 3: Partial 2-of-a-kind Cherry (left-to-right)
        return self._check_two_cherry(
            line_num, label, coords, syms, bet_per_line, fs_mult
        )

    def _check_two_cherry(
        self,
        line_num: int,
        label: str,
        coords: tuple[tuple[int, int], ...],
        syms: list[str],
        bet_per_line: int,
        fs_mult: int,
    ) -> LineWin | None:
        first_two = syms[:2]
        if any(SYMBOLS[s].is_scatter for s in first_two):
            return None
        if all(s in ("cherry", "wild") for s in first_two) and "cherry" in first_two:
            wild_count = sum(1 for s in first_two if s == "wild")
            wild_boost = 2 ** wild_count
            base_mult = SYMBOLS["cherry"].payout_2 * wild_boost
            payout = base_mult * bet_per_line * fs_mult
            return LineWin(
                line_number=line_num,
                line_label=label,
                symbol_key="cherry",
                match_count=2,
                wild_count=wild_count,
                base_multiplier=base_mult,
                payout=payout,
                coords=coords[:2],
            )
        return None

    def execute_spin(
        self,
        profile: PlayerProfile,
        forced_grid: list[list[str]] | None = None,
    ) -> SpinResult:
        """Deduct bet (or free spin), spin, evaluate, and update profile stats & achievements."""
        is_free_spin = profile.free_spins > 0
        total_cost = profile.active_lines * profile.bet_per_line

        if is_free_spin:
            profile.free_spins -= 1
        else:
            if total_cost > profile.balance:
                raise ValueError(
                    f"Insufficient balance (${profile.balance}) for bet (${total_cost})."
                )
            profile.balance -= total_cost
            profile.total_wagered += total_cost
            # 5% of paid wager feeds the Progressive Jackpot (min +$1)
            profile.jackpot += max(1, total_cost // 20)

        grid = forced_grid if forced_grid is not None else self.generate_grid()
        result = self.evaluate_grid(
            grid=grid,
            active_lines=profile.active_lines,
            bet_per_line=profile.bet_per_line,
            is_free_spin=is_free_spin,
            current_jackpot=profile.jackpot,
        )

        # Apply rewards
        profile.balance += result.total_payout
        profile.total_won += result.total_payout
        profile.total_spins += 1
        profile.free_spins += result.awarded_free_spins

        if result.jackpot_won > 0:
            profile.jackpots_won += 1
            profile.jackpot = DEFAULT_JACKPOT

        if result.total_payout > 0:
            profile.total_wins += 1
            profile.current_streak += 1
            profile.best_streak = max(profile.best_streak, profile.current_streak)
            profile.biggest_win = max(profile.biggest_win, result.total_payout)
        else:
            profile.current_streak = 0

        # Check achievements
        unlocked: list[str] = []
        if result.total_payout > 0 and profile.unlock("first_win"):
            unlocked.append("first_win")
        if not is_free_spin and total_cost >= 200 and profile.unlock("high_roller"):
            unlocked.append("high_roller")
        if profile.current_streak >= 3 and profile.unlock("hot_streak"):
            unlocked.append("hot_streak")
        if any(lw.wild_count > 0 for lw in result.line_wins) and profile.unlock("wild_ride"):
            unlocked.append("wild_ride")
        if result.awarded_free_spins > 0 and profile.unlock("free_rider"):
            unlocked.append("free_rider")
        if (
            any(lw.symbol_key == "seven" and lw.match_count == 3 for lw in result.line_wins)
            and profile.unlock("triple_seven")
        ):
            unlocked.append("triple_seven")
        if (
            result.total_payout >= max(1, total_cost) * 15
            and profile.unlock("big_winner")
        ):
            unlocked.append("big_winner")
        if result.jackpot_won > 0 and profile.unlock("jackpot_hunter"):
            unlocked.append("jackpot_hunter")
        if profile.total_spins >= 25 and profile.unlock("veteran"):
            unlocked.append("veteran")

        result.new_achievements = unlocked

        # Build concise history note
        note_parts = []
        if result.jackpot_won > 0:
            note_parts.append("JACKPOT!")
        if result.awarded_free_spins > 0:
            note_parts.append(f"+{result.awarded_free_spins}FS")
        if result.line_wins:
            top_lw = max(result.line_wins, key=lambda x: x.payout)
            note_parts.append(f"{top_lw.match_count}x{SYMBOLS[top_lw.symbol_key].name}")
        if not note_parts:
            note_parts.append("NO WIN")

        profile.add_history(
            SpinRecord(
                timestamp=now_stamp(),
                bet=result.total_bet,
                lines=result.active_lines,
                payout=result.total_payout,
                net=result.total_payout - result.total_bet,
                free_spin=is_free_spin,
                jackpot=result.jackpot_won > 0,
                note=" ".join(note_parts),
            )
        )
        return result

    def draw_gamble_card(self) -> GambleCard:
        rank = self.rng.choice(CARD_RANKS)
        suit, color = self.rng.choice(CARD_SUITS)
        return GambleCard(rank=rank, suit=suit, color=color)

    def resolve_gamble(
        self,
        profile: PlayerProfile,
        stake: int,
        guess_color: str,
        card: GambleCard | None = None,
    ) -> tuple[bool, GambleCard, int]:
        """Double-or-Nothing: risk `stake` currently in balance. Returns (won, card, new_pot)."""
        guess = guess_color.upper()
        if guess not in ("RED", "BLACK"):
            raise ValueError("Guess must be RED or BLACK.")
        if stake <= 0 or stake > profile.balance:
            raise ValueError(
                f"Invalid gamble stake (${stake}) for balance (${profile.balance})."
            )
        drawn = card if card is not None else self.draw_gamble_card()
        profile.gambles_played += 1

        if drawn.color == guess:
            # Award an extra `stake` so player doubles the risked payout
            profile.balance += stake
            profile.total_won += stake
            profile.gambles_won += 1
            profile.biggest_win = max(profile.biggest_win, stake * 2)
            profile.unlock("risk_taker")
            return True, drawn, stake * 2
        else:
            # Forfeit the risked payout from both balance and total_won for accurate RTP
            profile.balance -= stake
            profile.total_won = max(0, profile.total_won - stake)
            return False, drawn, 0
