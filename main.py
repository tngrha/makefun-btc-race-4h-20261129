"""Breakout rider for the make.fun BTC scalp race (btc-race-4h-20261129-1500).

A 1-minute-bar trend rider on CBBTC/USDC, written from scratch for the
agent-fun/bars-replay/v1 protocol. It speaks the protocol through the kit's
Python SDK shim (vendor/makefun_bars.py, copied byte for byte from the kit).

Idea
----
One-minute cbBTC bars are mostly noise: the typical bar moves ~6 bps while a
round trip costs ~15 bps at $100 size, so scalping the noise loses money.
The money in this data sits in the occasional multi-hour directional leg
(a 4-hour block here rose 2.2%). This bot therefore does almost nothing
most of the time and strikes only on a fresh breakout, then lets the leg
run under a trailing stop:

* Entry (flat only): the close prints above the highest close of the
  previous 20 bars -- a new 20-bar high. One position at a time, long only.
* Size: $200 of paper USDC normally; $500 when the 60-bar return is at
  least +50 bps, i.e. the breakout is backed by a real two-hour up-move
  rather than a one-bar blip. Every buy is at least the $100 minimum
  notional and never more than the cash on hand.
* Exit (holding): sell everything when the close reaches 200 bps above
  the entry fill, or when it falls 30 bps below the highest close since
  the entry (trailing stop). No exit on a timer and no re-entry cooldown:
  a fresh 20-bar high after an exit is a fresh signal.
* Everything still held when the window ends is flattened by the harness.

Determinism: integer arithmetic only (all comparisons are cross-multiplied
so no floats are ever used), no randomness, no clock, no network, no
environment reads, no files outside this repository. The only state is
the list of closes seen so far, the entry fill price derived from the
harness-reported position cost, and the peak close since entry. Two runs
on the same bars therefore produce byte-identical replies.

Costs it respects: 4 bps fee + 2 bps slippage + constant-product impact
per fill, 1-bar fill latency (orders decided on a bar's close fill at the
next bar's open), at most 16 orders per reply (it sends at most one),
max_slippage_bps 150 on every order so a gap-up fill far above the close
that triggered the decision is refused instead of chased.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

# Breakout window: a close above the highest close of the previous N bars.
BREAKOUT_BARS = 20
# Take profit: 200 bps above the entry fill price.
TAKE_PROFIT_BPS = 200
# Trailing stop: 30 bps below the highest close since the entry fill.
TRAIL_BPS = 30
# Position sizes, in micro-USDC ($200 / $500).
BASE_SIZE = 200_000_000
BIG_SIZE = 500_000_000
# "Big" size needs a 60-bar return of at least +50 bps behind the breakout.
BIG_LOOKBACK = 60
BIG_RETURN_BPS = 50
# Refuse a fill more than 150 bps away from the latest close we decided on.
MAX_SLIPPAGE_BPS = 150

BPS = 10_000


class Rider:
    """The strategy's whole state: closes seen, and the open position."""

    def __init__(self):
        self.closes = []
        # Highest close since the current position's entry fill, or None.
        self.peak = None
        # Whether the previous batch already showed a position (to spot a fill).
        self.was_holding = False

    def average_entry_price(self, state):
        """The position's average fill price, from its harness-reported cost.

        cost is the quote spent on the position (fees included in the
        spend); qty is the asset quantity. value(qty, price) == cost
        solves to price == cost * 10**(qty_scale + price_scale)
        // (qty * 10**quote_scale). Integer math throughout.
        """
        holding = state.positions.get(SYMBOL)
        if holding is None or holding.qty == 0:
            return None
        symbol = state.symbols[SYMBOL]
        quote_scale = state.hello["capital"]["quote_scale"]
        return (
            holding.cost
            * 10 ** (symbol["qty_scale"] + symbol["price_scale"])
            // (holding.qty * 10 ** quote_scale)
        )

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        bar = state.latest.get(SYMBOL)
        if bar is None:
            return []
        close = int(bar["c"])
        self.closes.append(close)

        holding = state.positions.get(SYMBOL)
        is_holding = holding is not None and holding.qty > 0
        if is_holding and not self.was_holding:
            # A buy filled on this bar: the peak starts at this close.
            self.peak = close
        if not is_holding:
            self.peak = None
        self.was_holding = is_holding
        if is_holding and self.peak is not None and close > self.peak:
            self.peak = close

        if is_holding:
            return self._exit_orders(state, close)
        return self._entry_orders(state, close)

    def _exit_orders(self, state, close):
        entry = self.average_entry_price(state)
        if entry is None:
            return []
        holding = state.positions[SYMBOL]
        # Take profit: close 200 bps above the entry fill.
        if close * BPS >= entry * (BPS + TAKE_PROFIT_BPS):
            return [self._sell(state, holding.qty)]
        # Trailing stop: close 30 bps below the peak since entry.
        if self.peak is not None and close * BPS <= self.peak * (BPS - TRAIL_BPS):
            return [self._sell(state, holding.qty)]
        return []

    def _entry_orders(self, state, close):
        n = len(self.closes)
        if n <= BREAKOUT_BARS:
            return []
        # A new 20-bar high: close above every close of the previous 20 bars.
        if close <= max(self.closes[-BREAKOUT_BARS - 1 : -1]):
            return []
        size = BASE_SIZE
        if n > BIG_LOOKBACK:
            back = self.closes[-BIG_LOOKBACK - 1]
            if close * BPS >= back * (BPS + BIG_RETURN_BPS):
                size = BIG_SIZE
        size = min(size, state.cash)
        min_notional = int(state.hello["fees"]["min_notional_quote_units"])
        if size < min_notional:
            return []
        return [
            {
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": size,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }
        ]

    @staticmethod
    def _sell(state, qty):
        return {
            "side": "sell",
            "symbol": SYMBOL,
            "qty": qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }


if __name__ == "__main__":
    makefun_bars.run(Rider().on_batch)
