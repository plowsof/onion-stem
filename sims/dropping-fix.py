"""usage: dropping-fix.py PEERS RELAYS     Which rule for replacing a first hop holds against spies who drop packets and also frame honest first hops?
Every node tests all its 12 outgoing peers as first hops: N packets each, over a random middle relay to another own peer, who is then asked.
Spies choose: d = how often a spy first hop drops what it cannot follow; f = how often a spy middle relay or test end loses a packet that came through
an honest first hop, to frame it. The worst (d, f) for each rule is shown. A lost tx is tried again (3 times), then plain Dandelion++ as `last` says.
Columns: peers, relays, rule, worst one tx (d f), worst in 10 txs (d f), plain Dandelion++ used, share of honest first hops replaced"""
import sys, itertools, numpy as np, dropping
p, r = map(float, sys.argv[1:]); U, TXS, P = 12000, 10, 12; rng = np.random.default_rng(3)
g = max(0, (dropping.watched(p, r) - p * r * r) / (p * (1 - r * r)))
def run(d, f, rule, tries=3, last="same", N=20, budget=99):
    peer = rng.random((U, P)) < p; at = np.zeros(U, int); u = np.arange(U); left = np.full(U, budget)
    named = np.zeros((TXS, U), bool); plain = framed = seen = 0
    # chance that one test through each peer is lost
    loss = np.where(peer, d * (1 - r * p), 1 - (1 - r * f) * (1 - p * f))
    for t in range(TXS):
        if rule != "none":
            lost = rng.binomial(N, loss); mine = lost[u, at]
            if rule == "limit": bad = mine > .65 * N
            elif rule == "median": bad = mine > np.median(lost, 1) + .3 * N
            elif rule == "best": bad = mine > lost.min(1) + .3 * N
            bad &= left > 0; honest = ~peer[u, at]; framed += (bad & honest).sum(); seen += honest.sum()
            order = lost + rng.random((U, P)); order[u, at] = 1e9
            # replace by a random peer among the better half, not the best one: a spy can make itself look best
            half = np.argsort(order, 1)[:, :P // 2]; at = np.where(bad, half[u, rng.integers(P // 2, size=U)], at); left -= bad
        e = peer[u, at]; todo = np.ones(U, bool)
        for _ in range(tries):
            m, x = rng.random((2, U)) < r; follow = e & m & x
            gone = np.where(e, ~follow & (rng.random(U) < d), (m | x) & (rng.random(U) < f))
            named[t] |= todo & (follow | (e & ~follow & ~gone & (rng.random(U) < g))); todo &= gone
        plain += todo.sum(); named[t] |= todo & (e if last == "same" else rng.random(U) < p)
    return named.mean(), named.any(0).mean(), plain / U / TXS, framed / max(seen, 1)
RULES = {"now": dict(rule="none"), "fixed limit": dict(rule="limit"), "worse than the median peer": dict(rule="median"), "worse than the best peer": dict(rule="best"),
         "median, at most 1 swap": dict(rule="median", budget=1), "median, 1 swap, 6 tries": dict(rule="median", budget=1, tries=6),
         "median, 1 swap, 6 tries, 40 tests": dict(rule="median", budget=1, tries=6, N=40)}
for name, how in RULES.items():
    res = [((d, f), run(d, f, **how)) for d, f in itertools.product((0, .2, .3, .4, .5, .7, 1), (0, .5, 1))]
    a = max(res, key=lambda v: v[1][0]); b = max(res, key=lambda v: v[1][1])
    print(p, r, name, "%.1f %s" % (100 * a[1][0], a[0]), "%.1f %s" % (100 * b[1][1], b[0]), "%.1f" % (100 * a[1][2]), "%.1f" % (100 * b[1][3]), sep=" | ")
