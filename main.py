"""Pump.fun paper sprint bot: buy strength, cut weakness, keep slots turning.

Paper money on make.fun's pumpfun-replay harness. Fresh pump.fun coins
mostly die, so this bot only spends on coins other buyers already
validated, and it leaves quickly when the story breaks:

Entry (all must hold):
  * 40+ trades seen and 4+ SOL of real quote reserves, so there is a
    real exit and not just virtual curve depth;
  * price between 1.6x and 6x the first price observed: momentum is
    proven, the vertical top is not being chased;
  * 0.15 SOL stake (capped by the harness), at most one buy per mint
    ever, strongest run-up first when slots are scarce.

Exit (first trigger wins, whole position):
  * +60% over average cost: take the win;
  * -18% under average cost: the thesis was wrong, leave;
  * trailing: after peaking at +30% or more, a 22% fall from the peak
    locks in most of the move;
  * 4,500 slots (~30 min) without resolving: dead coin, free the slot
    for a fresher candidate (the guardrails want 20+ round trips).

Price is virtual quote/token reserves. Everything is a deterministic
function of the batches seen: no clock, no randomness, sorted mints.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "vendor"))

import makefun_bot  # noqa: E402

SOL = makefun_bot.LAMPORTS_PER_SOL
STAKE = 15 * SOL // 100          # 0.15 SOL per position
MIN_TRADES = 40
MIN_REAL_QUOTE = 4 * SOL
MIN_RUNUP = 1.6                  # vs first observed price
MAX_RUNUP = 6.0
TAKE_PROFIT = 1.60               # vs average cost
STOP_LOSS = 0.82
TRAIL_ARM = 1.30                 # peak vs cost before trailing arms
TRAIL_DROP = 0.78                # sell at 78% of peak once armed
MAX_HOLD_SLOTS = 4500
SLIPPAGE_BPS = 2000              # wide: a failed exit costs more

first_price = {}   # mint -> first observed price
bought = set()     # mints ever bought; never re-enter a spent story
held_since = {}    # mint -> slot first seen held
peak_price = {}    # mint -> highest price while holding


def price_of(curve):
    if curve.virtual_token_reserves <= 0:
        return None
    return curve.virtual_quote_reserves / curve.virtual_token_reserves


def on_batch(state, batch):
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    orders = []

    for mint in sorted(state.curves):
        if mint not in first_price:
            p = price_of(state.curves[mint])
            if p:
                first_price[mint] = p

    # Exits first: they free slots and cash for fresh candidates.
    for mint in sorted(state.positions):
        if len(orders) >= caps["max_orders_per_batch"]:
            break
        holding = state.positions[mint]
        curve = state.curves.get(mint)
        if curve is None or curve.complete or holding.token_amount <= 0:
            continue
        price = price_of(curve)
        if not price:
            continue
        if mint not in held_since:
            held_since[mint] = state.slot
            peak_price[mint] = price
        peak_price[mint] = max(peak_price.get(mint, price), price)
        cost = holding.cost_lamports / holding.token_amount
        ratio = price / cost if cost > 0 else 1.0
        peak_ratio = peak_price[mint] / cost if cost > 0 else 1.0
        held = state.slot - held_since[mint]
        if (ratio >= TAKE_PROFIT or ratio <= STOP_LOSS
                or (peak_ratio >= TRAIL_ARM
                    and price <= TRAIL_DROP * peak_price[mint])
                or held >= MAX_HOLD_SLOTS):
            orders.append({
                "side": "sell",
                "mint": mint,
                "token_amount": holding.token_amount,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            held_since.pop(mint, None)
            peak_price.pop(mint, None)
    if len(orders) >= caps["max_orders_per_batch"]:
        return orders[:caps["max_orders_per_batch"]]

    slots = caps["max_open_positions"] - state.committed_position_count()
    free = state.free_cash_lamports()
    candidates = []
    for mint in sorted(state.curves):
        if mint in bought or mint in state.positions:
            continue
        curve = state.curves[mint]
        if curve.complete or curve.trades < MIN_TRADES:
            continue
        if curve.real_quote_reserves < MIN_REAL_QUOTE:
            continue
        price = price_of(curve)
        start = first_price.get(mint)
        if not price or not start:
            continue
        runup = price / start
        if MIN_RUNUP <= runup <= MAX_RUNUP:
            candidates.append((runup, mint))
    candidates.sort(reverse=True)
    for runup, mint in candidates:
        if slots <= 0 or len(orders) >= caps["max_orders_per_batch"]:
            break
        # Size by conviction: a 3x+ proven run-up earns the full stake,
        # a marginal 1.6x entry starts at two thirds of it.
        stake = STAKE if runup >= 3.0 else 2 * STAKE // 3
        amount = min(stake, state.max_buy_lamports(mint))
        if amount < SOL // 100 or free < amount + tx:
            continue
        orders.append({
            "side": "buy",
            "mint": mint,
            "quote_lamports": amount,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        bought.add(mint)
        free -= amount + tx
        slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bot.run(on_batch)
