"""usage: window-score.py RUN [DRAWS]   Scores the txs sent from 720 s up to several end times, as JSON lines. Txs that were not public yet are counted, not left out:
"named_worst" also counts such a tx as named if the sender's first relay is a spy. Runs without dropping spies get DRAWS random groups of 14% and 35% spies."""
import json, sys; from pathlib import Path; from onion_privacy import *; from importlib import import_module
handed = import_module("sender-score").handed
if __name__ == "__main__":
    s = Run(Path(sys.argv[1]), 10, 10, 720, -1e9); rng = random.Random(4); pool = sorted(n for n in s.open if "relay" in n); pub = s.first["ann"]; draws = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    groups = {"own": [s.drop & s.open]} if s.drop else {k: [set(rng.sample(pool, round(k * len(s.open)))) for _ in range(draws)] for k in (.14, .35)}
    for share, G in groups.items():
        memos = [{} for _ in G]; flag = {}
        for g, spies in enumerate(G):
            for h, (n, t) in s.sent.items():
                if t >= 720 and n not in spies: flag[g, h] = (h in pub and (handed(s, h, spies, memos[g]) or any(s.guess(h, spies, memos[g])[:2])), h not in pub and s.entry.get(n) in spies)
        for end in (2000, 2400, 2600, 3000, 3600, 4500):
            n = a = w = stuck = 0; who = {}; first = {True: [0, 0], False: [0, 0]}; wait = []
            for (g, h), (x, y) in flag.items():
                u, t = s.sent[h]
                if t > end: continue
                n += 1; a += x; w += x or y; stuck += h not in pub; q = who.setdefault((g, u), [0, 0]); q[0] |= x; q[1] |= x or y
                if s.drop: e = first[s.entry.get(u) in G[g]]; e[0] += 1; e[1] += x or y; wait += [pub[h][0][0] - t] if h in pub else []
            wait.sort(); print(json.dumps({"run": Path(sys.argv[1]).name, "share": share, "spies": len(G[0]), "sent_until": end, "txs": n // len(G), "per_sender": round(n / len(who), 1), "stuck": stuck, "named": round(100 * a / n, 1), "named_worst": round(100 * w / n, 1), "once": round(100 * sum(q[0] for q in who.values()) / len(who), 1), "once_worst": round(100 * sum(q[1] for q in who.values()) / len(who), 1)} | ({"first_spy": first[True], "first_honest": first[False], "wait_s": {k: round(wait[int(p * (len(wait) - 1))]) for k, p in (("median", .5), ("p95", .95), ("max", 1))}} if s.drop else {})), flush=True)
