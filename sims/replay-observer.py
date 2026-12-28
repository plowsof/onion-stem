"""usage: replay-observer.py NETWORK.json > out.csv     The network as the observatory saw it on 27 December 2026, 97% unreachable.
Spies can be a different share of the peers that nodes really have (first hops, Dandelion++) and of all reachable nodes (onion relays).
Columns: network, spies among peers, spies among reachable nodes, version, spies, sender named, over 90% sure, named at least once in 10 txs"""
import os, sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import replay
from replay import Net, onion, score_stem
name = os.path.basename(sys.argv[1])[:-5]; rng = np.random.default_rng([int(name), 2712])
SCENARIOS = ((.14, .35), (.14, .46), (.35, .35), (.46, .46))
def rewire(net, spy, share):
    """every outgoing peer is a spy with probability share; among spies and among honest nodes, busy nodes stay busy"""
    busy = np.bincount(np.concatenate(net.peers), minlength=net.r) + 1e-3
    good, bad = np.flatnonzero(~spy), np.flatnonzero(spy); wg, wb = busy[good] / busy[good].sum(), busy[bad] / busy[bad].sum()
    ends = np.cumsum([len(p) for p in net.peers]); total = ends[-1]
    new = np.where(rng.random(total) < share, rng.choice(bad, total, p=wb), rng.choice(good, total, p=wg))
    out = [np.unique(p) for p in np.split(new, ends[:-1])]
    for i in range(net.r): out[i] = out[i][out[i] != i] if (out[i] != i).any() else rng.choice(good[good != i], 1)
    net.peers = out
every_hop = replay.stem_evidence
def first_hop(F, A, r, spy):
    """like stem_evidence, but the sender's own first hop follows F and all later hops follow A"""
    H = np.flatnonzero(~spy); T = A[:r]
    G = F[:, H] @ np.linalg.inv(np.eye(len(H)) - (1 - replay.Q) * T[np.ix_(H, H)])
    caught = np.zeros((A.shape[0], r)); caught[:, H] = G * (1 - replay.Q) * T[H][:, spy].sum(1)
    direct = F[:, spy].sum(1); caught[np.arange(r), np.arange(r)] += direct[:r]
    fluff = np.zeros((A.shape[0], r)); fluff[:, H] = G * replay.Q
    return caught, direct, fluff
for among_peers, among_all in SCENARIOS:
    net = Net(sys.argv[1], 22, rng); spy = np.zeros(net.r, bool); spy[rng.choice(net.r, round(among_all * net.r), replace=False)] = True
    rewire(net, spy, among_peers); A = net.matrix(net.peers); ok = np.ones(net.n, bool); ok[:net.r] = ~spy; bad = A[:, spy].sum(1)[ok]
    def out(what, spies, res, ten): print(name, among_peers, among_all, what, spies, *("%.3f" % (100 * x) for x in (res[0], res[1], ten)), sep=",", flush=True)
    out("Dandelion++ now", "watch", score_stem(A, net.r, spy), (1 - (1 - bad) ** 10).mean())
    fixed = net.matrix([rng.choice(q, 1) for q in net.peers])
    replay.stem_evidence = lambda a, r, spies: first_hop(fixed, A, r, spies)
    out("fixed first peer", "watch", score_stem(A, net.r, spy), spy[fixed.argmax(1)][ok].mean())
    replay.stem_evidence = every_hop
    for drop in (False, True):
        a, b, _, ten, _, _ = onion(net, A, spy, rng, True, True, drop, fixed=True, users=int(os.environ.get("USERS", 60)))
        out("fixed first peer + onion", "drop" if drop else "watch", (a, b), ten.mean())
