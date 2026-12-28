"""usage: automatic.py PEERS RELAYS     No questions to the user: every tx goes out in the end. Kept first hops A, B, C are tried in turn.
order = onion tries per kept peer; then plain Dandelion++ through the last one tried ("plain") or a random other peer ("other").
Worst spy choice of d (first hop drops) and f (later relays drop behind an honest first hop). No switching by tests."""
import sys, itertools, numpy as np, dropping
p, r = map(float, sys.argv[1:3]); U, TXS = 12000, 10; rng = np.random.default_rng(6); q = p if p < .4 else .46
G = max(0, (dropping.watched(q, .46) - q * .46 ** 2) / (q * (1 - .46 ** 2)))
def run(d, f, order, end):
    peer = rng.random((U, 3)) < p; named = np.zeros((TXS, U), bool); tries = plain = 0
    for t in range(TXS):
        todo = np.ones(U, bool)
        for h, n in enumerate(order):
            e = peer[:, h]
            for _ in range(n):
                tries += todo.sum(); S = rng.random((U, 2)) < r; follow = e & S.all(1)
                gone = np.where(e, ~follow & (rng.random(U) < d), S.any(1) & (rng.random(U) < f))
                named[t] |= todo & (follow | (e & ~follow & ~gone & (rng.random(U) < G))); todo &= gone
        plain += todo.sum(); named[t] |= todo & (e if end == "plain" else rng.random(U) < p)
    return named.mean(), named.any(0).mean(), tries / U / TXS, plain / U / TXS
for name, how in {"A x3, plain (prototype before)": ((3,), "plain"), "A x6, plain": ((6,), "plain"), "A x10, plain": ((10,), "plain"), "A x20, plain": ((20,), "plain"),
                  "A x3, B x3, plain": ((3, 3), "plain"), "A x2, B x2, C x2, plain": ((2, 2, 2), "plain"), "A x3, plain through another": ((3,), "other"), "A x10, plain through another": ((10,), "other")}.items():
    res = [((d, f), run(d, f, *how)) for d, f in itertools.product((0, .3, .5, .7, 1), (0, .5, 1))]
    a = max(res, key=lambda v: v[1][0]); b = max(res, key=lambda v: v[1][1])
    print(p, r, name, "%.0f%% %s" % (100 * a[1][0], a[0]), "%.0f%% %s" % (100 * b[1][1], b[0]), "tries %.1f plain %.0f%%" % (max(v[1][2] for v in res), 100 * max(v[1][3] for v in res)), sep=" | ")
