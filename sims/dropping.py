"""usage: dropping.py     Spies who drop packets to force new routes, against several ways to retry.
A route has a first hop (one of the sender's fixed peers) and two random relays. Spies name the sender for sure if they hold all three, or if
plain Dandelion++ goes straight to one of them. A spy first hop that passes on a route it cannot follow names the sender by timing with chance g,
taken from replay-observer.py. Spies cannot tell a test packet from a real one, so they drop both at the same rate; the rate that names most is used.
Columns: spies among peers, among relays, defence, who drops, best rate, one tx named, named in 10 txs, tries per tx, plain Dandelion++ used, honest first hops replaced"""
import csv, glob, numpy as np
rng = np.random.default_rng(2812); USERS, TXS, PEERS = 60000, 10, 12
rows = [r for f in glob.glob("observer-out/*.csv") for r in csv.reader(open(f))]
def watched(p, r): return np.mean([float(x[5]) for x in rows if float(x[1]) == p and float(x[2]) == r and "onion" in x[3] and x[4] == "watch"]) / 100
def run(p, r, d, all_drop, order, last, tests=0, limit=0):
    """order: which of the fixed first hops each try uses; last: the peer plain Dandelion++ goes to, None = give up on it and stay unnamed"""
    g = max(0, (watched(p, r) - p * r * r) / (p * (1 - r * r)))
    peer = rng.random((USERS, PEERS)) < p; named = np.zeros((TXS, USERS), bool); tries = plain = 0; swapped = honest = 0
    def route(e):
        m, x = rng.random((2, USERS)) < r; follow = e & m & x
        dropped = (e & ~follow | (all_drop & (m | x) & ~follow)) & (rng.random(USERS) < d)
        return follow, dropped
    for t in range(TXS):
        if tests:                                                    # replace first hops that lose too many test packets
            for h in range(max(order) + 1):
                lost = np.zeros(USERS, int)
                for _ in range(tests):
                    e = peer[:, h]; m = rng.random(USERS) < r; x = rng.random(USERS) < p     # the test ends at another own peer, which may lie
                    lost += (e & ~(m & x) | (all_drop & (m | x))) & (rng.random(USERS) < d)
                bad = lost > limit; honest += (bad & ~peer[:, h]).sum(); swapped += (~peer[:, h]).sum()
                peer[bad, h] = rng.random(bad.sum()) < p
        todo = np.ones(USERS, bool)
        for h in order:
            e = peer[:, h]; follow, dropped = route(e); tries += todo.sum()
            named[t] |= todo & (follow | (e & ~follow & ~dropped & (rng.random(USERS) < g))); todo &= dropped
        plain += todo.sum()
        if last is not None: named[t] |= todo & peer[:, last]
    return named.mean(), named.any(0).mean(), tries / USERS / TXS, plain / USERS / TXS, honest / max(swapped, 1)
DEFENCES = {"now: same first hop, then Dandelion++ through it": dict(order=(0, 0, 0), last=0),
            "same first hop, then Dandelion++ through another peer": dict(order=(0, 0, 0), last=5),
            "new first hop each try (3), then Dandelion++ through another": dict(order=(0, 1, 2), last=5),
            "2 first hops, then Dandelion++ through another": dict(order=(0, 1), last=5),
            "1 try, then Dandelion++ through another": dict(order=(0,), last=5),
            "3 first hops, 9 tries, no Dandelion++": dict(order=(0, 1, 2) * 3, last=None),
            "3 first hops + 20 tests before each tx": dict(order=(0, 1, 2), last=5, tests=20, limit=13)}
if __name__ == "__main__":
    for p, r in ((.14, .35), (.14, .46), (.35, .35), (.46, .46)):
        print(f"{p},{r},nobody drops,-,0,{100*watched(p,r):.1f}")
        for name, how in DEFENCES.items():
            for all_drop in (False, True):
                best = max(((d, run(p, r, d, all_drop, **how)) for d in (0, .25, .5, .6, .7, .8, .9, 1)), key=lambda v: v[1][0])
                d, v = best; print(p, r, name, "all spies" if all_drop else "first hop", d, "%.1f,%.1f,%.2f,%.1f,%.1f" % (100*v[0], 100*v[1], v[2], 100*v[3], 100*v[4]), sep=",", flush=True)
