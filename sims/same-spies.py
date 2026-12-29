"""usage: same-spies.py DIR SEED   Scores the runs without dropping spies again, with exactly the spies of the onion runs on the same network. Txs sent from 720 to 2600 s."""
import sys; from pathlib import Path; from onion_privacy import *; from importlib import import_module
handed = import_module("sender-score").handed; D = Path(sys.argv[1])
for seed in (int(sys.argv[2]),):
    G = {}
    for k in ("spies14", "spies35", "early"): r = Run(D / f"{k}-seed{seed}", 10, 10, 720, -1e9); G[k] = r.drop & r.open; opened = r.open; del r
    for run in ("dpp", "fixed"):
        s = Run(D / f"{run}-seed{seed}", 10, 10, 720, -1e9); assert s.open == opened, "not the same network"
        for k, spies in G.items():
            memo = {}; who = {}
            for h, (n, t) in s.sent.items():
                if 720 <= t <= 2600 and n not in spies: who.setdefault(n, []).append(bool(handed(s, h, spies, memo) or any(s.guess(h, spies, memo)[:2])))
            x = sum(who.values(), []); print(f"{run}-seed{seed} with the {len(spies)} spies of {k}: txs {len(x)} named {100 * sum(x) / len(x):.1f}% | sender at least once {100 * sum(map(any, who.values())) / len(who):.1f}%", flush=True)
