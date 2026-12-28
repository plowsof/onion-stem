"""usage: badcase.py PEERS RELAYS [G]     Ways to do better when very many nodes are spies. Same attack model as dropping-fix.py; the worst (d, f) for the spies is shown.
hops = relays after the first hop; last = where plain Dandelion++ starts when all tries are lost: same first hop, a second peer that is also kept, or never (then the tx waits for the user)
stop = no switching when the median peer loses over this share; gx = factor on naming by timing, for extra waiting at every relay (assumed, not measured)"""
import sys, itertools, numpy as np, dropping
p, r = map(float, sys.argv[1:3]); U, TXS, P = 8000, 10, 12; rng = np.random.default_rng(5)
G = max(0, (dropping.watched(.46, .46) - .46 ** 3) / (.46 * (1 - .46 ** 2))) if p > .4 else max(0, (dropping.watched(p, r) - p * r * r) / (p * (1 - r * r)))
def run(d, f, swap=True, tries=6, last="same", stop=9, hops=2, gx=1, N=40):
    peer = rng.random((U, P)) < p; at = np.zeros(U, int); second = np.ones(U, int); u = np.arange(U); left = np.full(U, int(swap)); g = G * gx
    named = np.zeros((TXS, U), bool); stuck = 0
    loss = np.where(peer, d * (1 - r ** (hops - 1) * p), 1 - (1 - r * f) ** (hops - 1) * (1 - p * f))
    for t in range(TXS):
        lost = rng.binomial(N, loss); med = np.median(lost, 1); bad = (lost[u, at] > med + .3 * N) & (left > 0) & (med <= stop * N)
        order = lost + rng.random((U, P)); order[u, at] = 1e9; half = np.argsort(order, 1)[:, :P // 2]
        at = np.where(bad, half[u, rng.integers(P // 2, size=U)], at); left -= bad
        e = peer[u, at]; todo = np.ones(U, bool)
        for _ in range(tries):
            S = rng.random((U, hops)) < r; follow = e & S.all(1)
            gone = np.where(e, ~follow & (rng.random(U) < d), S.any(1) & (rng.random(U) < f))
            named[t] |= todo & (follow | (e & ~follow & ~gone & (rng.random(U) < g))); todo &= gone
        if last == "same": named[t] |= todo & e
        elif last == "second": named[t] |= todo & peer[u, second]
        stuck += todo.sum()
    return named.mean(), named.any(0).mean(), stuck / U / TXS
R = {"fixed first peer, no onion": None, "onion, no switching": dict(swap=False), "dropping fix (now)": {}, "stop rule 40%": dict(stop=.4),
     "stop 40% + second kept peer": dict(stop=.4, last="second"), "stop 40% + never plain D++": dict(stop=.4, last="never"),
     "never plain D++, 3 tries": dict(stop=.4, last="never", tries=3), "4 relays, stop, never plain": dict(stop=.4, last="never", hops=3, tries=3), "half the timing, stop, never plain, 3": dict(stop=.4, last="never", tries=3, gx=.5)}
print(f"timing chance G {G:.2f}")
for name, how in R.items():
    if how is None: print(p, r, name, "%.0f" % (100 * p), "%.0f" % (100 * p), sep=" | "); continue
    res = [((d, f), run(d, f, **how)) for d, f in itertools.product((0, .3, .5, .7, 1), (0, .5, 1))]
    a = max(res, key=lambda v: v[1][0]); b = max(res, key=lambda v: v[1][1]); w = max(res, key=lambda v: v[1][2])
    print(p, r, name, "%.1f %s" % (100 * a[1][0], a[0]), "%.1f %s" % (100 * b[1][1], b[0]), "stuck at most %.1f" % (100 * w[1][2]), sep=" | ")
