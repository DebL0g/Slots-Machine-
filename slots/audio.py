"""Optional retro arcade sound effects (Windows winsound with safe silent fallback)."""

from __future__ import annotations

import sys
import threading

try:
    import winsound as _winsound  # type: ignore[import-not-found]
except ImportError:
    _winsound = None


class SoundEngine:
    """Non-blocking retro chiptune sound effects using OS beep primitives."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled and (_winsound is not None) and sys.stdout.isatty()

    def toggle(self) -> bool:
        if _winsound is None:
            self.enabled = False
            return False
        self.enabled = not self.enabled
        return self.enabled

    def _play_async(self, notes: list[tuple[int, int]]) -> None:
        if not self.enabled or _winsound is None:
            return

        def _worker() -> None:
            for freq, duration_ms in notes:
                try:
                    _winsound.Beep(max(37, min(32767, freq)), max(15, duration_ms))
                except RuntimeError:
                    break

        threading.Thread(target=_worker, daemon=True).start()

    def lever_pull(self) -> None:
        self._play_async([(260, 45), (340, 45), (440, 60)])

    def reel_tick(self) -> None:
        self._play_async([(620, 20)])

    def reel_lock(self, reel_index: int) -> None:
        freqs = [420, 520, 640]
        self._play_async([(freqs[reel_index % len(freqs)], 45)])

    def small_win(self) -> None:
        self._play_async([(523, 70), (659, 70), (784, 110)])

    def big_win(self) -> None:
        self._play_async([
            (523, 75),
            (659, 75),
            (784, 75),
            (1047, 130),
            (784, 70),
            (1047, 180),
        ])

    def jackpot(self) -> None:
        self._play_async([
            (523, 80),
            (659, 80),
            (784, 80),
            (1047, 90),
            (1319, 90),
            (1568, 120),
            (1319, 80),
            (1568, 220),
        ])

    def lose(self) -> None:
        self._play_async([(300, 80), (220, 120)])

    def bonus_trigger(self) -> None:
        self._play_async([(587, 70), (740, 70), (880, 70), (1175, 160)])
