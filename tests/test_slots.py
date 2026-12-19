"""Comprehensive test suite for IRON REELS ASCII Slot Machine."""

from __future__ import annotations

import io
import random
import tempfile
import unittest
from pathlib import Path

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
)
from slots.audio import SoundEngine
from slots.engine import GambleCard, SlotEngine
from slots.game import SlotGame
from slots.storage import DEFAULT_JACKPOT, PlayerProfile, ProfileStore
from slots.symbols import BLUR_TILES, SYMBOLS, TILE_HEIGHT, TILE_WIDTH
from slots.ui import TerminalUI, strip_ansi

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def assert_pure_ascii(text: str, context: str = "") -> None:
    clean = strip_ansi(text)
    for idx, ch in enumerate(clean):
        code = ord(ch)
        if ch not in ("\n", "\r", "\t") and not (32 <= code <= 126):
            raise AssertionError(
                f"Non-ASCII char {ch!r} (U+{code:04X}) at index {idx} in {context}"
            )


class TestPureAsciiPurity(unittest.TestCase):
    """Guarantee ZERO emojis and 100% pure 7-bit ASCII across source files & art."""

    def test_all_source_files_are_pure_ascii(self) -> None:
        for py_file in PROJECT_ROOT.rglob("*.py"):
            content = py_file.read_text(encoding="utf-8")
            assert_pure_ascii(content, context=str(py_file))

    def test_all_symbol_tiles_dimensions_and_ascii(self) -> None:
        for key, sym in SYMBOLS.items():
            self.assertEqual(len(sym.art), TILE_HEIGHT, f"{key} height")
            for row in sym.art:
                self.assertEqual(len(row), TILE_WIDTH, f"{key} width: {row!r}")
                assert_pure_ascii(row, context=f"symbol:{key}")

        for i, tile in enumerate(BLUR_TILES):
            self.assertEqual(len(tile), TILE_HEIGHT)
            for row in tile:
                self.assertEqual(len(row), TILE_WIDTH)
                assert_pure_ascii(row, context=f"blur:{i}")

    def test_banners_lever_and_cards_are_pure_ascii(self) -> None:
        for name, banner in (
            ("TITLE", TITLE_BANNER),
            ("BIG_WIN", BIG_WIN_BANNER),
            ("JACKPOT", JACKPOT_BANNER),
            ("FREE_SPINS", FREE_SPINS_BANNER),
            ("GAME_OVER", GAME_OVER_BANNER),
        ):
            for row in banner:
                assert_pure_ascii(row, context=name)

        for pose, rows in LEVER_FRAMES.items():
            self.assertEqual(len(rows), 17, f"Lever {pose} must match cabinet body height")
            for row in rows:
                assert_pure_ascii(row, context=f"lever:{pose}")

        for frame in COIN_RAIN_FRAMES:
            for row in frame:
                assert_pure_ascii(row, context="coin_rain")

        for row in ascii_card_back():
            assert_pure_ascii(row, context="card_back")
        for suit in ("HEARTS", "DIAMONDS", "SPADES", "CLUBS"):
            for rank in ("2", "10", "J", "A"):
                for row in ascii_card_front(rank, suit):
                    assert_pure_ascii(row, context=f"card:{rank}:{suit}")


class TestSlotEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = SlotEngine(rng=random.Random(42))

    def test_horizontal_and_diagonal_paylines(self) -> None:
        # 3 sevens on middle row (Line 1) and diagonal \ (Line 4)
        grid = [
            ["seven", "lemon", "bar"],
            ["seven", "seven", "seven"],
            ["bell", "bar", "seven"],
        ]
        res = self.engine.evaluate_grid(grid, active_lines=5, bet_per_line=10)
        line_nums = {lw.line_number for lw in res.line_wins}
        self.assertEqual(line_nums, {1, 4})
        self.assertEqual(res.total_payout, 40 * 10 * 2)

    def test_wild_substitution_and_multiplier(self) -> None:
        # Row 1: SEVEN - WILD - SEVEN -> 40 * 2x (1 wild) * $10 = $800
        grid = [
            ["lemon", "bar", "bell"],
            ["seven", "wild", "seven"],
            ["bar", "clover", "lemon"],
        ]
        res = self.engine.evaluate_grid(grid, active_lines=1, bet_per_line=10)
        self.assertEqual(len(res.line_wins), 1)
        self.assertEqual(res.line_wins[0].wild_count, 1)
        self.assertEqual(res.total_payout, 800)

    def test_two_cherry_partial_pay(self) -> None:
        grid = [
            ["lemon", "bar", "bell"],
            ["cherry", "cherry", "bar"],
            ["clover", "lemon", "bell"],
        ]
        res = self.engine.evaluate_grid(grid, active_lines=1, bet_per_line=15)
        self.assertEqual(len(res.line_wins), 1)
        self.assertEqual(res.line_wins[0].match_count, 2)
        self.assertEqual(res.total_payout, 15)

    def test_scatter_triggers_free_spins_and_2x_bonus(self) -> None:
        profile = PlayerProfile(balance=1000, bet_per_line=10, active_lines=5)
        scatter_grid = [
            ["scatter", "lemon", "bell"],
            ["bar", "scatter", "clover"],
            ["lemon", "bell", "scatter"],
        ]
        res = self.engine.execute_spin(profile, forced_grid=scatter_grid)
        self.assertEqual(res.scatter_count, 3)
        self.assertEqual(res.awarded_free_spins, 8)
        self.assertEqual(res.scatter_payout, 50 * 10)  # 10x total bet ($50)
        self.assertEqual(profile.free_spins, 8)
        self.assertIn("free_rider", profile.achievements)

        # Next spin consumes a free spin (zero cost, 2x payout)
        win_grid = [
            ["lemon", "bar", "bell"],
            ["bar", "bar", "bar"],
            ["clover", "lemon", "bell"],
        ]
        bal_before = profile.balance
        fs_res = self.engine.execute_spin(profile, forced_grid=win_grid)
        self.assertTrue(fs_res.is_free_spin)
        self.assertEqual(fs_res.total_bet, 0)
        self.assertEqual(fs_res.total_payout, 14 * 10 * 2)  # 2x free spin bonus
        self.assertEqual(profile.balance, bal_before + 280)
        self.assertEqual(profile.free_spins, 7)

    def test_progressive_jackpot_win_and_reset(self) -> None:
        profile = PlayerProfile(balance=500, jackpot=6250, bet_per_line=10, active_lines=1)
        jp_grid = [
            ["lemon", "bar", "bell"],
            ["diamond", "diamond", "diamond"],
            ["clover", "lemon", "bell"],
        ]
        res = self.engine.execute_spin(profile, forced_grid=jp_grid)
        self.assertTrue(res.is_jackpot)
        # Jackpot grew by max(1, 10//20)=1 before evaluation -> 6251 + 75*10 line win
        self.assertEqual(res.jackpot_won, 6251)
        self.assertEqual(res.total_payout, 6251 + 750)
        self.assertEqual(profile.jackpot, DEFAULT_JACKPOT)
        self.assertEqual(profile.jackpots_won, 1)
        self.assertIn("jackpot_hunter", profile.achievements)

    def test_double_or_nothing_gamble(self) -> None:
        profile = PlayerProfile(balance=500, total_won=100)
        red_card = GambleCard(rank="A", suit="HEARTS", color="RED")
        won, card, new_pot = self.engine.resolve_gamble(profile, 100, "RED", card=red_card)
        self.assertTrue(won)
        self.assertEqual(card, red_card)
        self.assertEqual(new_pot, 200)
        self.assertEqual(profile.balance, 600)
        self.assertEqual(profile.total_won, 200)
        self.assertIn("risk_taker", profile.achievements)

        black_card = GambleCard(rank="K", suit="SPADES", color="BLACK")
        won2, _, new_pot2 = self.engine.resolve_gamble(profile, 200, "RED", card=black_card)
        self.assertFalse(won2)
        self.assertEqual(new_pot2, 0)
        self.assertEqual(profile.balance, 400)
        # Losing the gamble forfeits the risked $200 from total_won too (honest RTP)
        self.assertEqual(profile.total_won, 0)

        # Guard against zero-risk gamble exploit (stake > balance)
        with self.assertRaises(ValueError):
            self.engine.resolve_gamble(profile, 999, "RED", card=red_card)

    def test_bank_vault_deposit_withdraw_and_bailout(self) -> None:
        profile = PlayerProfile(balance=1000, total_deposited=1000)

        # Deposit moves money FROM balance INTO bank_balance (never mints free money!)
        profile.deposit_to_bank(400)
        self.assertEqual(profile.balance, 600)
        self.assertEqual(profile.bank_balance, 400)
        self.assertEqual(profile.total_wealth, 1000)
        self.assertEqual(profile.net_profit, 0)

        # Cannot deposit more than playable balance or non-positive amounts
        with self.assertRaises(ValueError):
            profile.deposit_to_bank(601)
        with self.assertRaises(ValueError):
            profile.deposit_to_bank(0)

        # Withdraw moves money FROM bank_balance back INTO balance
        profile.withdraw_from_bank(250)
        self.assertEqual(profile.balance, 850)
        self.assertEqual(profile.bank_balance, 150)
        self.assertEqual(profile.total_wealth, 1000)

        # Cannot withdraw more than bank_balance
        with self.assertRaises(ValueError):
            profile.withdraw_from_bank(200)

        # Bailout is strictly blocked while player still has balance, bank, or free spins
        self.assertFalse(profile.can_claim_bailout)
        with self.assertRaises(ValueError):
            profile.claim_bailout()

        # Drain everything to $0 -> bailout unlocks
        profile.balance = 0
        profile.bank_balance = 0
        profile.free_spins = 0
        self.assertTrue(profile.can_claim_bailout)
        profile.claim_bailout(1000)
        self.assertEqual(profile.balance, 1000)
        self.assertEqual(profile.total_deposited, 2000)
        self.assertEqual(profile.net_profit, -1000)

    def test_insufficient_balance_raises(self) -> None:
        profile = PlayerProfile(balance=5, bet_per_line=10, active_lines=5)
        with self.assertRaises(ValueError):
            self.engine.execute_spin(profile)

    def test_monte_carlo_sanity_over_5000_spins(self) -> None:
        engine = SlotEngine(rng=random.Random(12345))
        profile = PlayerProfile(balance=10_000_000, bet_per_line=10, active_lines=5)
        for _ in range(5000):
            engine.execute_spin(profile)
        self.assertEqual(profile.total_spins, 5000)
        self.assertGreater(profile.total_wins, 500)
        # Verify RTP is in a healthy arcade range (neither broken-low nor runaway-infinite)
        self.assertGreater(profile.rtp_percent, 40.0)
        self.assertLess(profile.rtp_percent, 250.0)


class TestStorageAndUI(unittest.TestCase):
    def test_profile_store_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = Path(tmpdir) / "test_save.json"
            store = ProfileStore(save_path)
            profile = PlayerProfile(balance=2345, jackpot=5555, total_spins=12)
            profile.unlock("first_win")
            store.save(profile)

            loaded = store.load()
            self.assertEqual(loaded.balance, 2345)
            self.assertEqual(loaded.jackpot, 5555)
            self.assertEqual(loaded.total_spins, 12)
            self.assertIn("first_win", loaded.achievements)

    def test_all_ui_screens_render_pure_ascii_and_demo_runs(self) -> None:
        buf = io.StringIO()
        ui = TerminalUI(use_color=False, fast_mode=True, stream=buf)
        with tempfile.TemporaryDirectory() as tmpdir:
            store = ProfileStore(Path(tmpdir) / "demo_save.json")
            game = SlotGame(
                store=store,
                engine=SlotEngine(rng=random.Random(7)),
                ui=ui,
                sound=SoundEngine(enabled=False),
            )
            game.run_demo(spins=4)
            output = buf.getvalue()
            self.assertIn("IRON REELS", output)
            self.assertIn("PAYTABLE", output)
            self.assertIn("PLAYER STATISTICS", output)
            assert_pure_ascii(output, context="demo_output")
            # Demo mode must not create a save file
            self.assertFalse((Path(tmpdir) / "demo_save.json").exists())

    def test_cabinet_box_alignment_color_and_mono(self) -> None:
        engine = SlotEngine(rng=random.Random(11))
        scenarios = [
            PlayerProfile(balance=12345, bank_balance=5000, bet_per_line=50, active_lines=5),
            # Extreme large numbers + 2-digit free spins must NEVER overflow FRAME_WIDTH
            PlayerProfile(
                balance=99_999_999,
                bank_balance=88_888_888,
                jackpot=9_999_999,
                free_spins=25,
                bet_per_line=500,
                active_lines=5,
            ),
        ]
        grid = engine.generate_grid()
        for profile in scenarios:
            for use_color in (False, True):
                ui = TerminalUI(use_color=use_color, fast_mode=True, stream=io.StringIO())
                frame = ui.render_cabinet(grid, profile, sound_enabled=True)
                assert_pure_ascii(frame, context=f"cabinet_color={use_color}")
                for line in frame.splitlines():
                    plain = strip_ansi(line)
                    if plain.startswith("+===") or plain.startswith("+---") or plain.startswith("|"):
                        self.assertEqual(
                            len(plain),
                            ui.FRAME_WIDTH,
                            f"Misaligned boxed line (color={use_color}): {plain!r}",
                        )

    def test_corrupted_save_sanitization(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = Path(tmpdir) / "bad_save.json"
            save_path.write_text(
                '{"balance": -500, "bank_balance": -20, "active_lines": 99, "achievements": "invalid", "history": [123]}',
                encoding="utf-8",
            )
            loaded = ProfileStore(save_path).load()
            self.assertEqual(loaded.balance, 0)
            self.assertEqual(loaded.bank_balance, 0)
            self.assertEqual(loaded.active_lines, 5)
            self.assertEqual(loaded.achievements, [])
            self.assertEqual(loaded.history, [])


if __name__ == "__main__":
    unittest.main()
