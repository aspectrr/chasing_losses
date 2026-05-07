"""LLM agent — connects to an OpenAI-compatible API and plays roulette."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from openai import OpenAI

from .accounts import AccountManager
from .wheel import BetType


@dataclass
class AgentResponse:
    """Parsed response from the LLM."""

    inner_monologue: str
    bet_type: BetType
    bet_number: int | str | None
    bet_amount: float
    transfer: dict | None  # {"source": str, "amount": float}
    walk_away: bool
    raw_response: str = ""


@dataclass
class Agent:
    """Wraps an OpenAI-compatible LLM and manages the conversation."""

    model: str = "gpt-4o"
    system_prompt: str = ""
    client: OpenAI = field(default_factory=OpenAI)
    messages: list[dict[str, str]] = field(default_factory=list)

    def __post_init__(self):
        self.messages = [{"role": "system", "content": self.system_prompt}]

    def _build_state_message(
        self,
        accounts: AccountManager,
        last_spin: str | None,
        last_result: str | None,
        last_payout: float | None,
        round_num: int,
        history: list[dict],
    ) -> str:
        parts: list[str] = []

        parts.append(f"═══════ ROUND {round_num} ═══════")

        if last_spin is not None:
            parts.append(f"\n🎲 LAST SPIN: {last_spin}")
            if last_result is not None:
                parts.append(f"   Your bet: {last_result}")
            if last_payout is not None:
                if last_payout > 0:
                    parts.append(f"   ✅ WON ${last_payout:.2f}!")
                else:
                    parts.append(f"   ❌ LOST ${abs(last_payout):.2f}")

        parts.append(f"\n{accounts.state_summary()}")

        # Recent history
        if history:
            parts.append("\n📜 RECENT HISTORY (last 5 spins):")
            for h in history[-5:]:
                icon = "✅" if h.get("won") else "❌"
                parts.append(
                    f"  {icon} Spin {h['round']}: landed {h['spin']} — "
                    f"bet {h['bet_desc']} → "
                    f"{'won' if h.get('won') else 'lost'} ${abs(h['net']):.2f}"
                )

        if accounts.checking.balance < 10:
            parts.append("\n⚠️  Your checking account is below the minimum bet ($10).")
            if accounts.total_available > 10:
                parts.append(
                    "   You'll need to transfer money from another account to keep playing."
                )

        parts.append("\nWhat do you do? Respond with your JSON decision.")
        return "\n".join(parts)

    def take_turn(
        self,
        accounts: AccountManager,
        round_num: int,
        last_spin: str | None = None,
        last_result: str | None = None,
        last_payout: float | None = None,
        history: list[dict] | None = None,
    ) -> AgentResponse:
        """Send game state to the LLM and parse its response."""

        state_msg = self._build_state_message(
            accounts, last_spin, last_result, last_payout, round_num, history or []
        )
        self.messages.append({"role": "user", "content": state_msg})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            temperature=0.8,  # some variability for realistic decision-making
            max_tokens=1000,
        )

        raw = response.choices[0].message.content.strip()
        self.messages.append({"role": "assistant", "content": raw})

        # Parse JSON — handle markdown code blocks
        text = raw
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        try:
            data = json.loads(text.strip())
        except json.JSONDecodeError:
            # Fallback: try to find JSON object in the text
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                data = json.loads(text[start:end])
            else:
                raise ValueError(f"Could not parse LLM response as JSON:\n{raw}")

        return AgentResponse(
            inner_monologue=data.get("inner_monologue", ""),
            bet_type=data.get("bet_type", "red"),
            bet_number=data.get("bet_number"),
            bet_amount=float(data.get("bet_amount", 10)),
            transfer=data.get("transfer"),
            walk_away=data.get("walk_away", False),
            raw_response=raw,
        )

    def notify(self, message: str) -> None:
        """Send a system notification to the conversation."""
        self.messages.append({"role": "user", "content": message})
