# BESS Dispatch Lab

Optimize a fictional 2 MW / 8 MWh battery against 24 hours of synthetic prices. The dispatch must respect inverter power limits, charge and discharge losses, a reserve floor and a fixed terminal state of charge. This is a planning simulator, not a market forecast or plant controller.

```sh
python dispatch.py prices.csv
python -m unittest -v
```

**Method:** For each interval and state of charge, evaluate every reachable next state. Work backward from the required terminal state. The reward is price × (AC sales − AC purchases) less a per-MWh discharge wear proxy. The terminal constraint stops the model from booking a gain by simply emptying a battery that started partly full.

**Checks:** A small case is compared with exhaustive enumeration. Other tests cover energy accounting, bounds, flat prices, and an unreachable terminal target. Overnight negative prices, a morning peak and an evening peak are deliberately built into the fixture.

**Limitations:** Perfect hindsight on a discrete grid, no demand charges, no ancillary services, no network model, no live bidding. Finer grid spacing may improve the modeled result but costs more computation.

Example output: [sample-dispatch.csv](sample-dispatch.csv).
