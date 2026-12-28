"""usage: replay-fixed.py NETWORK.json > out.csv      Fixed entries and floods of fake relays, 97% unreachable. PoW stops nobody here.
Columns: network, spies among entries, spies among middles and exits, version, spies, sender named, over 90% sure, named in 10 txs,
then for users with an honest entry: sender named, named in 10 txs, and the same two for users with a spy entry"""
import os, sys
import numpy as np
from replay import Net, onion
name = os.path.basename(sys.argv[1])[:-5]; rng = np.random.default_rng([int(name), 99]); net = Net(sys.argv[1], 22, rng); A = net.matrix(net.peers)
for p, flood in ((.20, .20), (.49, .49), (.49, .75), (.49, .95)):
    n = round(p * net.r); spy = np.zeros(net.r, bool); spy[rng.choice(net.r, n, replace=False)] = True
    fakes = max(0, round((flood * net.r - n) / (1 - flood))) if flood > p else 0
    for fixed in (False, True):
        for drop in (False, True):
            a, b, _, ten, per, bad = onion(net, A, spy, rng, True, True, drop, fixed=fixed, fakes=fakes, users=int(os.environ.get("USERS", 60)))
            part = [x[g].mean() * 100 if g.any() else np.nan for g in (~bad, bad) for x in (per, ten)] if fixed else [np.nan] * 4
            print(name, p, flood, "fixed entry" if fixed else "new entries", "drop" if drop else "watch", *("%.3f" % x for x in (100*a, 100*b, 100*ten.mean(), *part)), sep=",", flush=True)
