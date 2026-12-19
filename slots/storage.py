"""Persistent JSON save profile, lifetime statistics, spin history, and achievements."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

DEFAULT_STARTING_BALANCE = 1000
DEFAULT_JACKPOT = 5000
MAX_HISTORY = 20

ACHIEVEMENT_CATALOG: dict[str, tuple[str, str]] = {
    "first_win": ("FIRST BLOOD", "Land your very first winning spin."),
    "high_roller": ("HIGH ROLLER", "Place a single spin bet of $200 or more."),
    "hot_streak": ("HOT STREAK", "Win 3 consecutive spins in a row."),
    "wild_ride": ("WILD RIDE", "Win a payline boosted by a WILD symbol."),
    "free_rider": ("FREE RIDER", "Trigger a Free Spins bonus with SCATTER stars."),
    "triple_seven": ("LUCKY 777", "Hit three SEVEN symbols on an active payline."),
    "risk_taker": ("DOUBLE DOWN", "Win a Double-or-Nothing card gamble."),
    "big_winner": ("BIG WINNER", "Win at least 15x your total bet on one spin."),
    "jackpot_hunter": ("JACKPOT KING", "Win the Progressive Diamond Jackpot!"),
    "veteran": ("ARCADE REGULAR", "Complete 25 total spins."),
}


@dataclass
class SpinRecord:
    timestamp: str
    bet: int
    lines: int
    payout: int
    net: int
    free_spin: bool
    jackpot: bool
    note: str


@dataclass
class PlayerProfile:
    balance: int = DEFAULT_STARTING_BALANCE
    bank_balance: int = 0
    jackpot: int = DEFAULT_JACKPOT
    bet_per_line: int = 10
    active_lines: int = 5
    free_spins: int = 0
    total_spins: int = 0
    total_wins: int = 0
    total_wagered: int = 0
    total_won: int = 0
    total_deposited: int = DEFAULT_STARTING_BALANCE
    biggest_win: int = 0
    current_streak: int = 0
    best_streak: int = 0
    jackpots_won: int = 0
    gambles_won: int = 0
    gambles_played: int = 0
    achievements: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)

    @property
    def total_wealth(self) -> int:
        return self.balance + self.bank_balance

    @property
    def net_profit(self) -> int:
        return self.total_wealth - self.total_deposited

    @property
    def rtp_percent(self) -> float:
        if self.total_wagered <= 0:
            return 0.0
        return (self.total_won / self.total_wagered) * 100.0

    @property
    def win_rate_percent(self) -> float:
        if self.total_spins <= 0:
            return 0.0
        return (self.total_wins / self.total_spins) * 100.0

    def unlock(self, achievement_id: str) -> bool:
        if achievement_id in ACHIEVEMENT_CATALOG and achievement_id not in self.achievements:
            self.achievements.append(achievement_id)
            return True
        return False

    def add_history(self, record: SpinRecord) -> None:
        self.history.insert(0, asdict(record))
        if len(self.history) > MAX_HISTORY:
            self.history = self.history[:MAX_HISTORY]

    def deposit_to_bank(self, amount: int) -> None:
        """Move funds from playable balance into the safe bank vault."""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        if amount > self.balance:
            raise ValueError("Not enough funds in playable balance.")
        self.balance -= amount
        self.bank_balance += amount

    def withdraw_from_bank(self, amount: int) -> None:
        """Move funds from the safe bank vault back into playable balance."""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        if amount > self.bank_balance:
            raise ValueError("Not enough funds in bank vault.")
        self.bank_balance -= amount
        self.balance += amount

    @property
    def can_claim_bailout(self) -> bool:
        return self.balance <= 0 and self.bank_balance <= 0 and self.free_spins <= 0

    def claim_bailout(self, amount: int = DEFAULT_STARTING_BALANCE) -> None:
        """Grant a fresh buy-in only when completely broke (balance, bank, and free spins are 0)."""
        if amount <= 0:
            raise ValueError("Bailout amount must be positive.")
        if not self.can_claim_bailout:
            raise ValueError("Bailout is only available when balance, bank, and free spins are $0.")
        self.balance += amount
        self.total_deposited += amount

    def reset(self, starting_balance: int = DEFAULT_STARTING_BALANCE) -> None:
        fresh = PlayerProfile(balance=starting_balance, total_deposited=starting_balance)
        self.__dict__.update(fresh.__dict__)


class ProfileStore:
    """Loads and saves PlayerProfile safely to JSON."""

    def __init__(self, path: Path | str | None = None) -> None:
        if path is None:
            path = Path(__file__).resolve().parent.parent / "save_data.json"
        self.path = Path(path)

    def load(self) -> PlayerProfile:
        if not self.path.exists():
            return PlayerProfile()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return PlayerProfile()
            valid_fields = {f.name for f in PlayerProfile.__dataclass_fields__.values()}
            filtered = {k: v for k, v in raw.items() if k in valid_fields}
            profile = PlayerProfile(**filtered)
            # Sanitize ranges and container types
            profile.active_lines = max(1, min(5, int(profile.active_lines)))
            profile.bet_per_line = max(1, int(profile.bet_per_line))
            profile.balance = max(0, int(profile.balance))
            profile.bank_balance = max(0, int(profile.bank_balance))
            profile.jackpot = max(DEFAULT_JACKPOT, int(profile.jackpot))
            profile.free_spins = max(0, int(profile.free_spins))
            profile.total_deposited = max(0, int(profile.total_deposited))
            profile.total_wagered = max(0, int(profile.total_wagered))
            profile.total_won = max(0, int(profile.total_won))
            if not isinstance(profile.achievements, list):
                profile.achievements = []
            else:
                profile.achievements = [
                    a for a in profile.achievements if isinstance(a, str) and a in ACHIEVEMENT_CATALOG
                ]
            if not isinstance(profile.history, list):
                profile.history = []
            else:
                profile.history = [h for h in profile.history if isinstance(h, dict)][:MAX_HISTORY]
            return profile
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return PlayerProfile()

    def save(self, profile: PlayerProfile) -> None:
        try:
            self.path.write_text(
                json.dumps(asdict(profile), indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass


def now_stamp() -> str:
    return datetime.now().strftime("%H:%M:%S")
