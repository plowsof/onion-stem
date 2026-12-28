"""usage: dropping-tests.py PEERS RELAYS     Defences with test packets; the worst dropping rate for one tx and for ten txs, separately.
Columns: peers, relays, defence, worst one tx (rate), worst in 10 txs (rate), honest first hops replaced at that rate"""
import sys, dropping
dropping.USERS = 20000; p, r = map(float, sys.argv[1:])
same = dict(order=(0, 0, 0), last=0)
for name, how in {"now": same, "3 first hops, no tests": dict(order=(0, 1, 2), last=5),
                  "same first hop + 20 tests": dict(same, tests=20, limit=13), "same first hop + 20 tests, give up on Dandelion++": dict(order=(0,) * 6, last=None, tests=20, limit=13),
                  "3 first hops + 20 tests": dict(order=(0, 1, 2), last=5, tests=20, limit=13)}.items():
    res = [(d, a, dropping.run(p, r, d, a, **how)) for d in (0, .3, .5, .6, .7, .8, .9, 1) for a in (False, True)]
    one = max(res, key=lambda v: v[2][0]); ten = max(res, key=lambda v: v[2][1])
    print(p, r, name, "%.1f (%.1f)" % (100 * one[2][0], one[0]), "%.1f (%.1f)" % (100 * ten[2][1], ten[0]), "%.1f" % (100 * ten[2][4]), sep=",")
