"""usage: times-big.py RUN...   Delivery and delays per run: tries, give-ups, first public time, txs never public."""
import sys, statistics as st, re
from pathlib import Path
from onion_privacy import *
for r in map(Path, sys.argv[1:]):
    s = Run(r, 10, 10, 720, -1e9); last = max(t for _, t in s.sent.values()); el = [h for h, (n, t) in s.sent.items() if t >= 720]
    pub = {h: s.first["ann"][h][0][0] - s.sent[h][1] for h in el if h in s.first["ann"]}; d = sorted(pub.values()); q = lambda x: round(d[min(len(d) - 1, int(x * len(d)))])
    tries = [len(s.exit_of.get(h, ())) for h in el]; c = s.count
    print(r.name, "txs", len(el), "senders", len({s.sent[h][0] for h in el}), "never public", len(el) - len(d), "median/p95/max s", q(.5), q(.95), round(d[-1]), "| arrived by onion", sum(x > 0 for x in tries), "arrived twice", sum(x > 1 for x in tries),
        "gave up", c["ogiveup"], "| packets sent", c["osend"], "arrived at a node", c["oin"], "test packets back", c["odecoy"], "swallowed", c["odrop"], "droppers", len(s.drop), "open", len(s.open), "last sent", round(last), flush=True)
