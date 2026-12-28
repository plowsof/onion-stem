"""Onion tweaks at 49% spies, with the simple model (the replay gave 29.5% watching, 47.9% dropping for the plain design).
pe = spy share of entries and Dandelion++ peers, pr = spy share of middles and exits."""
from itertools import product
def one(L, pe, pr, entry=None):
    """list of (chance, spies link it, spies are able to drop it) for one route; entry fixes whether the entry is a spy"""
    for s in product((0, 1), repeat=L + 1):
        e, mid, x, n = s[0], s[1:L-1], s[L-1], s[L]; w = (pe if e else 1-pe) if entry is None else float(e == entry)
        for m in mid + (x,): w *= pr if m else 1-pr
        yield w * (pe if n else 1-pe), e and (x or (all(mid) and n)), bool(x or any(mid))
def watch(L, pe, pr, entry=None): return sum(w for w, hit, _ in one(L, pe, pr, entry) if hit)
def drop(L, pe, pr, tries, last, entry=None):
    """spies drop whatever they cannot link; last = what the final fallback gives away"""
    hit = sum(w for w, h, _ in one(L, pe, pr, entry) if h); again = sum(w for w, h, d in one(L, pe, pr, entry) if d and not h)
    v = last
    for _ in range(tries): v = hit + again * v
    return v
def ten(f):                                       # sender named at least once in 10 txs: new entry each time, or one fixed entry
    return 1-(1-f(None))**10, .49*(1-(1-f(1))**10) + .51*(1-(1-f(0))**10)
P = .49
print("relays that are spies | hops | watch | drop, 3 tries then D++ | drop, keeps trying | 10 txs watch: new entries, fixed entry | 10 txs drop, keeps trying: new, fixed")
for pr in (.49, .25, .15, .05):
    for L in (3, 4):
        w = lambda e: watch(L, P, pr, e); d = lambda e: drop(L, P, pr, 50, 0, e)
        print("%4.0f%% %d  %5.1f%%  %5.1f%%  %5.1f%%   %3.0f%% %3.0f%%   %3.0f%% %3.0f%%" % (100*pr, L, 100*w(None), 100*drop(L, P, pr, 3, P), 100*d(None), *(100*x for x in ten(w)), *(100*x for x in ten(d))))
