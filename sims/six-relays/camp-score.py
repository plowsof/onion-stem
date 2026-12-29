"""usage: camp-score.py RUN...   Honest nodes only: how many trust a camp at each minute, how many of those camps are mostly spies, and what became of the txs."""
import re, sys; from collections import defaultdict; from pathlib import Path; from onion_privacy6 import *
if __name__ == "__main__":
    for run in map(Path, sys.argv[1:]):
        s = Run(run, 10, 10, 720, -1e9); spies = s.drop; at = defaultdict(dict); kinds = defaultdict(int)
        for p in run.glob("daemon_logs/*/bitmonero.log"):
            n = p.parent.name.removeprefix("monero-")
            if n in spies: continue
            for l in open(p, errors="replace"):
                if "SIMTX ocamp" in l: k, c, z = map(int, l.split("<00> ")[1].split(",")[:3]); at[int(ts(l) // 60)][n] = (c, z)
                elif "SIMTX oshort" in l: kinds[l.split("<00> ")[1].strip()] += 1
        M = sorted(at); end = max(x[0] for v in s.inn.values() for x in v); N = len(at[M[-1]]); print(f"{run.name}: {N} honest nodes, {len(spies & s.open)} of {len(s.open)} open relays are spies, end {end / 60:.0f} min")
        for m in [m for m in (10, 15, 20, 25, 30, 35, 40) if m in at]: v = at[m].values(); print(f"  min {m}: trusts a camp {sum(c > 0 for c, z in v):3}, mostly spies {sum(2 * z > c > 0 for c, z in v):2}, any spy in it {sum(z > 0 for c, z in v):2}")
        tx = [(h, n, t) for h, (n, t) in s.sent.items() if n not in spies]; w = lambda h, t: s.first["ann"][h][0][0] - t if h in s.first["ann"] else 1e9; memo = {}; sp = spies & s.open
        q = [x for x in tx if x[2] <= end - 600]; print(f"  txs {len(tx)} public {sum(w(h, t) < 1e9 for h, n, t in tx)} | sent 10+ min before the end {len(q)}: public in 10 min {sum(w(h, t) <= 600 for h, n, t in q)}, by onion {sum(h in s.exit_of for h, n, t in q)}, named {sum(any(s.guess(h, sp, memo)[:2]) for h, n, t in q if h in s.first['ann'])}, wait {sorted(w(h, t) for h, n, t in q)[len(q) // 2]:.0f} s", dict(kinds))
