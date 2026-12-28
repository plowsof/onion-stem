"""How often spies name the sender. p = share of relays that are spies.

Spies pool what they see, know every honest delay distribution, and see the moment a tx
becomes public. Hops: e = entry, m = middle, x = exit, n = first Dandelion++ peer after the exit."""
import random
from itertools import product

def linked(L, p, retries, active, witnessed=True):
    """Chance that spies tie tx to sender by who passed what to whom. Falls back to Dandelion++ (chance p)."""
    v = p
    for _ in range(retries):
        total = 0
        for spies in product((0, 1), repeat=L + 1):
            w = 1
            for s in spies: w *= p if s else 1 - p
            e, mid, x, n = spies[0], spies[1:L-1], spies[L-1], spies[L]
            hit = e and (x or (all(mid) and n))
            if not witnessed: hit = hit or x and all(mid)       # one key per victim gives the sender away
            can_drop = x or any(mid) or (L == 2 and e)
            if e and x: value = 1
            elif active and can_drop:
                through = p if e and all(mid) and not x else float(bool(hit))
                value = max(v, through)
            else: value = float(bool(hit))
            total += w * value
        v = total
    return v

def timing(p, rate, delay, trials=200000, rng=random.Random(1)):
    """Entry is a spy, exit is not. The spies guess the packet that best fits the time the tx went public."""
    good = 0
    for _ in range(trials):
        own = rng.expovariate(1 / delay)          # exponential delay: the latest packet is always the best guess
        good += rng.expovariate(p * rate) > own
    return p * (1 - p) * good / trials

if __name__ == "__main__":
    P = (.05, .10, .20, .33); pc = lambda x: "%5.1f%%" % (100 * x)
    print("spies                          ", *map(pc, P))
    for L in (2, 3, 4):
        print(f"{L} hops, passive                ", *(pc(linked(L, p, 1, False)) for p in P))
        print(f"{L} hops, dropping, 3 tries      ", *(pc(linked(L, p, 3, True)) for p in P))
    print("3 hops, dropping, no witnesses ", *(pc(linked(3, p, 3, True, False)) for p in P))
    print("timing only, delay 10 s:")
    for name, rate in (("no decoys, 0.3 tx/s", .3), ("3000 nodes", .3+3000/600), ("14000 nodes", .3+14000/600), ("100000 nodes", .3+100000/600)):
        print(f"  {name:29s}", *(pc(timing(p, rate, 10)) for p in P))
    print("total passive, 14000 nodes     ", *(pc(linked(3, p, 1, False) + timing(p, .3+14000/600, 10)) for p in P))
    print("total dropping, 14000 nodes    ", *(pc(linked(3, p, 3, True) + timing(p, .3+14000/600, 10)) for p in P))
    print("total passive, no decoys       ", *(pc(linked(3, p, 1, False) + timing(p, .3, 10)) for p in P))
    print("first route fails, all dropped  ", *(pc(1 - (1 - p) ** 3) for p in P))
    print("all 3 routes fail, all dropped  ", *(pc((1 - (1 - p) ** 3) ** 3) for p in P))
    print("honest upgrade share needed to beat Dandelion++ (all spies upgrade first), dropping spies:")
    def early(p, a): return linked(3, p / (p + (1 - p) * a / 100), 3, True)
    print("                               ", *("%5d%%" % next(a for a in range(1, 101) if early(p, a) < p) for p in P))
