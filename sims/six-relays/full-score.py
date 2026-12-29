"""usage: HOPS=8 full-score.py RUN FROM TO   One finished run with marked spies. Txs of honest senders, sent from FROM to TO (seconds).
public: announced within 10 minutes of being sent. named: the spies' best guess is right, by the private phase, the first announcement or the onion packets.
handed: the same without the first announcement. at worst: named, or not public and the sender's first relay is a spy. Range: 95%, by drawing senders again."""
import json, random, sys; from collections import defaultdict; from pathlib import Path; from onion_privacy6 import *
if __name__ == "__main__":
    run, a, b = Path(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); s = Run(run, 10, 10, a, -1e9); spies = s.drop & s.open; memo = {}; who = defaultdict(list); wait = []; onion = sure = wrong = 0
    for h, (n, t) in s.sent.items():
        if not a <= t <= b or n in spies: continue
        first = s.first["ann"].get(h); out = first and first[0][0] - t <= 600; d = o = hand = False
        if out:
            wait.append(first[0][0] - t); onion += h in s.exit_of; d, o, x, y = s.guess(h, spies, memo); sure += x; wrong += y
            hand = next((p for _, m, p in s.first["stem"].get(h, ()) if m in spies and p not in spies), None) == n or o
        who[n].append((bool(out), bool(d or o or hand), bool(hand), bool(d or o or hand or (not out and s.entry.get(n) in spies))))
    rng = random.Random(1); L = list(who.values()); N = sum(map(len, L)); pc = lambda i, l: 100 * sum(x[i] for v in l for x in v) / max(1, sum(map(len, l)))
    draw = [[pc(i, l) for i in range(4)] for l in ([rng.choice(L) for _ in L] for _ in range(1000))]; w = sorted(wait)
    r = {"run": run.name, "spies": f"{len(spies)}/{len(s.open)}", "senders": len(L), "txs": N}
    for i, k in enumerate(("public", "named", "handed", "at worst")): z = sorted(x[i] for x in draw); r[k] = [round(x, 1) for x in (pc(i, L), z[25], z[975])]
    r |= {"by onion": onion, "sure": sure, "sure but wrong": wrong, "wait": [round(w[len(w) // 2]), round(w[int(len(w) * .95)])] if w else None,
          "senders named once": round(100 * sum(any(x[1] for x in v) for v in L) / len(L)), "senders handed once": round(100 * sum(any(x[2] for x in v) for v in L) / len(L)),
          "spy first": f"{sum(s.entry.get(n) in spies for n in who)}/{len(L)}"}; print(json.dumps(r), flush=True)
