# Kalshi Bitcoin Index Market Making

Market-making strategy for Kalshi Bitcoin contracts using a replicated Kalshi-implied BTC index and momentum z-scores.

The strategy is designed to be passive-first. It does not start from "I think BTC goes up." It first builds a synthetic BTC index from Kalshi's own BTC contracts, then quotes around fair value with skews for momentum, inventory, book quality, and risk.

## Core Idea

1. **Replicate a BTC index from Kalshi markets**

   Kalshi BTC contracts encode views on BTC outcomes through binary prices. A set of level, range, above/below, and up/down contracts can be normalized into constraints on BTC. From those constraints, the strategy builds a smooth implied distribution and extracts:

   - synthetic BTC level,
   - implied probability of each quoted contract,
   - implied volatility / dispersion,
   - market-consensus drift.

   This creates a Kalshi-native BTC index rather than relying only on Binance/Coinbase spot.

2. **Estimate momentum regime**

   The synthetic index is sampled through time. The strategy compares short-term momentum against long-term momentum:

   ```text
   short_momentum = EMA(index_return, short_window)
   long_momentum  = EMA(index_return, long_window)
   z_score = (short_momentum - long_momentum) / rolling_vol
   ```

   Positive z-score means short-term momentum is stronger than the long-run baseline. Negative z-score means short-term momentum is weaker.

3. **Convert z-score into quote skew**

   The z-score shifts fair value but does not replace market making:

   - positive z-score: quote slightly more aggressively on BTC-up exposure, less aggressively on BTC-down exposure
   - negative z-score: reverse the skew
   - extreme z-score: widen quotes and reduce size to avoid chasing a move

4. **Market make with inventory and risk controls**

   Quotes are adjusted for:

   - current inventory,
   - daily loss,
   - open order count,
   - time to expiry,
   - book spread / depth,
   - stale data,
   - z-score magnitude,
   - volatility regime.

## Quoting Logic

For a candidate YES contract:

```text
base_fair = replicated_index_probability(contract)
signal_skew = z_score_to_probability_shift(z_score)
inventory_skew = inventory / max_inventory * inventory_skew_limit
risk_widening = f(volatility, z_abs, time_to_expiry, drawdown)

fair_yes = clip(base_fair + signal_skew - inventory_skew)
bid = fair_yes - half_spread - risk_widening
ask = fair_yes + half_spread + risk_widening
size = base_size * risk_multiplier * inventory_multiplier
```

The strategy only quotes when edge is positive after fees, spread, and risk buffers.

## Risk Controls

- **Inventory cap:** stop adding exposure once inventory reaches max.
- **Inventory skew:** make it easier to reduce inventory and harder to add more.
- **Z-score throttle:** large absolute z-scores reduce size and widen quotes.
- **Volatility throttle:** high realized volatility widens quotes.
- **Expiry cutoff:** stop passive quoting near expiry unless explicitly unwinding.
- **Daily loss limit:** stop quoting once daily loss exceeds limit.
- **Stale data guard:** halt if Kalshi markets or index samples are stale.
- **Cross-market consistency:** do not quote a contract if its implied probability is inconsistent with the replicated index beyond tolerance.

## Files

- `src/kalshi_bitcoin_index_mm/index_replication.py`: build synthetic BTC index from Kalshi-style binary contracts.
- `src/kalshi_bitcoin_index_mm/momentum.py`: short-vs-long momentum z-score.
- `src/kalshi_bitcoin_index_mm/quoting.py`: inventory-aware quote generation.
- `src/kalshi_bitcoin_index_mm/risk.py`: risk state and throttles.
- `src/kalshi_bitcoin_index_mm/cli.py`: dry-run example quote plan.
- `tests/test_strategy.py`: math and quote behavior tests.

## Run

```bash
cd kalshi_bitcoin_index_mm
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pytest -q

kalshi-btc-mm
```

The CLI uses sample contracts and prints a dry-run quote plan. Live Kalshi order placement should be added only after cancellation, reconciliation, and kill-switch checks are wired.
