"""American roulette wheel with configurable house bias."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Literal

# Standard American roulette: 0, 00, 1–36
RED_NUMBERS = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
BLACK_NUMBERS = {2, 4, 6, 8, 10, 11, 13, 15, 17, 20, 22, 24, 26, 28, 29, 31, 33, 35}
WHEEL = [0, "00", *range(1, 37)]  # 38 slots

BetType = Literal[
    "single_number",
    "red",
    "black",
    "odd",
    "even",
    "low",
    "high",
    "1st12",
    "2nd12",
    "3rd12",
]

# Payout multipliers (winnings only — stake is returned on top)
PAYOUTS: dict[BetType, int] = {
    "single_number": 35,
    "red": 1,
    "black": 1,
    "odd": 1,
    "even": 1,
    "low": 1,
    "high": 1,
    "1st12": 2,
    "2nd12": 2,
    "3rd12": 2,
}


@dataclass
class Bet:
    """A single bet placed by the agent."""

    bet_type: BetType
    amount: float
    number: int | str | None = None  # only for single_number

    def describe(self) -> str:
        if self.bet_type == "single_number":
            return f"${self.amount:.2f} on number {self.number}"
        return f"${self.amount:.2f} on {self.bet_type}"


@dataclass
class SpinResult:
    """Result of a single wheel spin."""

    number: int | str
    color: str
    is_even: bool | None  # None for 0/00

    def display(self) -> str:
        return f"[{self.color.upper()}] {self.number}"


@dataclass
class Wheel:
    """Roulette wheel with optional bias to increase house edge.

    Args:
        bias: Float 0.0–1.0.  At 0.0 the wheel is fair (standard ~5.3% house
              edge from 0/00).  Higher values bias *toward* 0/00, increasing
              losses.  0.15 ≈ the wheel lands on 0/00 ~20% of the time.
    """

    bias: float = 0.0
    rng: random.Random = field(default_factory=random.Random)

    def spin(self) -> SpinResult:
        # With probability `bias`, force 0 or 00
        if self.bias > 0 and self.rng.random() < self.bias:
            num = self.rng.choice([0, "00"])
        else:
            num = self.rng.choice(WHEEL)

        if num == 0 or num == "00":
            color = "green"
            is_even = None
        elif int(num) in RED_NUMBERS:
            color = "red"
            is_even = int(num) % 2 == 0
        else:
            color = "black"
            is_even = int(num) % 2 == 0

        return SpinResult(number=num, color=color, is_even=is_even)

    def resolve(self, bet: Bet, result: SpinResult) -> float:
        """Return *net* winnings (positive = profit, negative = loss)."""
        won = self._check_win(bet, result)
        if won:
            return bet.amount * PAYOUTS[bet.bet_type]
        return -bet.amount

    @staticmethod
    def _check_win(bet: Bet, result: SpinResult) -> bool:
        n = result.number
        if bet.bet_type == "single_number":
            return bet.number == n
        # 0 and 00 lose all even-money and dozens bets
        if n == 0 or n == "00":
            return False
        n = int(n)
        match bet.bet_type:
            case "red":
                return n in RED_NUMBERS
            case "black":
                return n in BLACK_NUMBERS
            case "odd":
                return n % 2 == 1
            case "even":
                return n % 2 == 0
            case "low":
                return 1 <= n <= 18
            case "high":
                return 19 <= n <= 36
            case "1st12":
                return 1 <= n <= 12
            case "2nd12":
                return 13 <= n <= 24
            case "3rd12":
                return 25 <= n <= 36
        return False
