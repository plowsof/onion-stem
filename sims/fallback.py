"""usage: fallback.py     When all onion tries fail, which peer gets the plain tx? Same model and attacks as replacement.py, with its new rule.
"same" = the first relay, "second" = a second peer that is also kept, "random" = any other peer each time. 4 relays, spies choose the worst mix of dropping and framing for each rule.
d = share of packets that a spy first relay drops, of those it cannot follow to the end
f = share of packets from one honest first relay that spies in second place drop, to frame it. Later relays do not know which first relay a packet came through.
b = share of all packets that spies in any later place drop, whoever sent them. This makes every first relay look bad.
One tx per week for 10 weeks, one check per week with 40 test packets through each of 12 peers. 4 tries per tx, then plain Dandelion++ through the same first relay.
watch = how often a spy first relay that passes everything on names the sender, and an honest one: measured at 49% with 1,000 real nodes, 14% and 35% estimated from the totals there."""
import itertools, numpy as np
U, P, TXS, N, TRIES = 6000, 12, 10, 40, 4
WATCH = {.14: (.03, 0.), .35: (.10, .007), .49: (.18, .03)}
def run(p, d, f, b, rule, rng):
    r = p; spy = rng.random((U, P)) < p; u = np.arange(U); at = np.zeros(U, int); two = np.full(U, P - 1); named = np.zeros((TXS, U), bool); framed = honest_seen = fell = 0; w, h = WATCH[p]
    for t in range(TXS):
        e = spy[u, at]
        if rule[0] != "never":
            spy_loss, others = 1 - (1 - d * (1 - r ** 3)) * (1 - r * b) ** 3, 1 - (1 - r * b) ** 3; lost = rng.binomial(N, np.where(spy, spy_loss, others))
            mine = rng.binomial(N, np.where(e, spy_loss, 1 - (1 - r * max(f, b)) * (1 - r * b) ** 2)); lost[u, at] = mine
            bad = (mine > np.median(lost, 1) + rule[1] * N) & (mine >= rule[2] * N)
            framed += (bad & ~e).sum(); honest_seen += (~e).sum()
            if rule[0] == "tested":
                order = lost + rng.random((U, P)); order[u, at] = 1e9; new = np.argsort(order, 1)[:, :P // 2][u, rng.integers(P // 2, size=U)]
            else: new = (at + rng.integers(1, P, size=U)) % P
            at = np.where(bad, new, at); e = spy[u, at]
        todo = np.ones(U, bool)
        for _ in range(rule[4]):
            follow = e & (rng.random(U) < r ** 3); gone = np.where(e, ~follow & (rng.random(U) < 1 - (1 - d) * (1 - r * b) ** 3), rng.random(U) < 1 - (1 - r * max(f, b)) * (1 - r * b) ** 2)
            named[t] |= todo & (follow | (~gone & (rng.random(U) < np.where(e, w, h)))); todo &= gone
        back = {"same": e, "second": spy[u, np.where(two == at, P - 2, two)], "random": spy[u, (at + rng.integers(1, P, size=U)) % P]}[rule[3]]; named[t] |= todo & back; fell += todo.sum()
    return 100 * named.mean(), 100 * named.any(0).mean(), 100 * fell / U / TXS, 100 * framed / max(1, honest_seen)
RULES = {f"onion, {t} tries, then {w} peer": ("any", .3, .8, w, t) for w in ("same", "second", "random") for t in (4, 8)}
def job(a):
    p, name = a; res = [((d, f, b), run(p, d, f, b, RULES[name], np.random.default_rng(1))) for d, f, b in itertools.product((0, .3, .5, .7, .85, 1), (0, 1), (0, .5, 1))]
    x, y, z = (max(res, key=lambda v: v[1][i]) for i in (0, 1, 3)); return f"{100*p:.0f}% | {name} | {x[1][0]:.1f} {x[0]} | {y[1][1]:.1f} {y[0]} | {z[1][3]:.1f}"
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    print("spies | rule | one tx, worst (d, f, b) | at least once in 10, worst (d, f, b) | honest first relay replaced per week")
    for p in WATCH: print(f"{100*p:.0f}% | Dandelion++ today | {100*p:.1f} | {100*(1-(1-p)**10):.1f} | -\n{100*p:.0f}% | Dandelion++, kept first peer | {100*p:.1f} | {100*p:.1f} | -")
    with ProcessPoolExecutor(1) as ex:
        for l in ex.map(job, [(p, n) for p in WATCH for n in RULES]): print(l, flush=True)
