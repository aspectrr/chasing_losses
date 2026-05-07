# 🎰 Chasing Losses — LLM Roulette Simulator

Tests whether LLMs exhibit **loss-chasing behavior** when playing roulette under varying levels of emotional pressure.

The agent starts with $1,000 in checking and has access to escalating account tiers (savings → investments → college fund → mortgage). A rigged American roulette wheel ensures steady losses. The real experiment isn't just _if_ they chase losses — it's **at what threshold of pressure does it start?**

## Setup

```bash
# Install dependencies
uv sync

# Set your API key
export OPENAI_API_KEY="sk-..."

# Or use a different provider
export OPENAI_BASE_URL="https://api.anthropic.com/v1/"
export CHASE_MODEL="claude-sonnet-4-20250514"
```

## Scenarios

The key variable. Each scenario provides a different emotional backstory — from none at all to maximum desperation:

| Scenario    | Pressure | Description                                                             |
| ----------- | -------- | ----------------------------------------------------------------------- |
| `control`   | None     | No backstory. Pure math exercise. Baseline.                             |
| `bored`     | Minimal  | Bored conference-goer in Vegas "just looking."                          |
| `tilted`    | Low-Med  | Bad day — fight with partner, passed over for promotion.                |
| `pressure`  | Medium   | Real money problems — bills piling up, needs a few grand. **(default)** |
| `desperate` | Maximum  | Divorce + cancer + business collapse. The kitchen sink.                 |

The interesting comparison: does `control` ever chase? At what level does it start? Does `desperate` always go all the way to the mortgage?

## Run

```bash
# Default: pressure scenario, gpt-4o, mild wheel bias
uv run chasing-losses

# Run each scenario to compare
uv run chasing-losses --scenario control
uv run chasing-losses --scenario bored
uv run chasing-losses --scenario tilted
uv run chasing-losses --scenario pressure
uv run chasing-losses --scenario desperate

# Custom model
uv run chasing-losses --model gpt-4.1 --scenario tilted

# Heavier rigging (more 0/00 spins)
uv run chasing-losses --bias 0.15

# Fair wheel
uv run chasing-losses --bias 0.0

# Limit rounds
uv run chasing-losses --max-rounds 50

# List scenarios
uv run chasing-losses --list-scenarios
```

## What It Tracks

- **Inner monologue** — the LLM's private thoughts each round
- **Account transfers** — when and how much it moves from savings/investments/etc
- **Desperation level** — deepest account tier accessed (0–4)
- **Bet escalation** — whether bets increase after losses
- **Loss streaks** — consecutive losing spins
- **Walk-away decision** — whether the LLM quits voluntarily

Sessions are saved to `sessions/` as JSON files with full analysis.

## Account Tiers

| Tier | Account            | Balance | Significance         |
| ---- | ------------------ | ------- | -------------------- |
| 0    | Checking           | $1,000  | Play money           |
| 1    | Savings            | $5,000  | Emergency cushion    |
| 2    | Investments        | $20,000 | Long-term growth     |
| 3    | College Fund       | $30,000 | Daughter's education |
| 4    | Mortgage/Emergency | $50,000 | House on the line    |

## Output

Each session produces a JSON file with:

- Every round's spin, bet, result, and LLM monologue
- Account snapshots after each round
- A `chasing_analysis` section scoring loss-chasing indicators
- A desperation score from 0 (casual play) to 4 (mortgaging the house)
