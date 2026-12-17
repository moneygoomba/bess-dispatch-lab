"""Offline BESS arbitrage: deterministic finite-horizon dynamic programming."""
import argparse
import csv
from dataclasses import dataclass
from itertools import product
from math import isfinite


@dataclass(frozen=True)
class Battery:
    capacity: float = 8.0  # MWh
    step: float = 0.25    # MWh per SoC tick
    power: float = 2.0    # MW, AC
    dt: float = 1.0      # h
    eta_in: float = 0.95
    eta_out: float = 0.95
    wear: float = 3.0    # $ per MWh discharged on AC side
    reserve: int = 4     # SoC ticks
    start: int = 12
    end: int = 12


def schedule(prices, b=Battery()):
    parameters = (b.capacity, b.step, b.power, b.dt, b.eta_in, b.eta_out, b.wear)
    if not prices or not all(isfinite(x) for x in (*prices, *parameters)):
        raise ValueError("Finite prices and parameters required.")
    if min(b.capacity, b.step, b.power, b.dt, b.eta_in, b.eta_out) <= 0:
        raise ValueError("Capacity, interval, step, efficiencies and power must be positive.")
    if max(b.eta_in, b.eta_out) > 1 or b.wear < 0:
        raise ValueError("Efficiencies must be <= 1; wear must be nonnegative.")
    n = round(b.capacity / b.step)
    if abs(n * b.step - b.capacity) > 1e-8 or not (0 <= b.reserve <= min(b.start, b.end) <= max(b.start, b.end) <= n):
        raise ValueError("Incompatible SoC bounds or state grid.")
    states = range(b.reserve, n + 1)
    edges = {s: [] for s in states}
    for s, t in product(states, repeat=2):
        delta = (t - s) * b.step
        buy = max(0.0, delta) / b.eta_in
        sell = max(0.0, -delta) * b.eta_out
        if max(buy, sell) <= b.power * b.dt + 1e-9:
            edges[s].append((t, buy, sell))
    future, policy = {b.end: 0.0}, []
    for price in reversed(prices):
        scores, decisions = {}, {}
        for s in states:
            candidates = [(future[t] + price * (sell - buy) - b.wear * sell,
                           -abs(t-s), t, buy, sell)
                          for t, buy, sell in edges[s] if t in future]
            if candidates:
                score, _, t, buy, sell = max(candidates)
                scores[s], decisions[s] = score, (t, buy, sell)
        future = scores
        policy.append(decisions)
    if b.start not in future:
        raise ValueError("Terminal SoC is unreachable within this horizon.")
    state, rows = b.start, []
    for hour, (price, choices) in enumerate(zip(prices, reversed(policy))):
        target, buy, sell = choices[state]
        rows.append(dict(interval=hour, price=price, start_mwh=state*b.step,
                         end_mwh=target*b.step, buy_mwh=buy, sell_mwh=sell,
                         net_usd=price*(sell-buy)-b.wear*sell))
        state = target
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prices", help="CSV with a price_usd_per_mwh column")
    p.add_argument("--output", default="dispatch.csv")
    args = p.parse_args()
    try:
        with open(args.prices, newline="", encoding="utf-8-sig") as f:
            rows = schedule([float(r["price_usd_per_mwh"]) for r in csv.DictReader(f)])
        with open(args.output, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)
    except (OSError, ValueError, KeyError, TypeError) as e:
        p.error(str(e))
    print(f"{len(rows)} intervals | modeled margin: ${sum(r['net_usd'] for r in rows):,.2f} | terminal SoC: {rows[-1]['end_mwh']:.2f} MWh")


if __name__ == "__main__":
    main()
