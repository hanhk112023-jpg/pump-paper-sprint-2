# Pump.fun paper sprint bot

[![make.fun bounty](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)
[![entry rank](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/hanhk112023-jpg/pump-paper-sprint-2/rank.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)
[![entry reward](https://make.fun/badge/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c/hanhk112023-jpg/pump-paper-sprint-2/reward.svg)](https://make.fun/bounty/u-azazex-pump-fun-paper-sprint-free-entry-six-5e97103c)

Paper trading only, on the pumpfun-replay harness. The bot waits for
proof before spending: at least 40 trades, at least 4 SOL of real
quote reserves, and a price already 1.6x to 6x its first sighting.
Stake is 0.15 SOL at full conviction (3x run-up or better), two
thirds of that for a marginal entry, one buy per mint ever.

Exits are mechanical: +60% take-profit, -18% stop-loss, a trailing
stop that arms at +30% and sells 22% below the peak, or a 4,500-slot
time stop so dead coins free their slot. Decisions are deterministic
functions of the batches seen. `vendor/` holds make.fun's Python SDK
shim, copied unchanged as its header directs.

Run it with `python3 main.py` inside the harness.

Built for a make.fun bounty.
