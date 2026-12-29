"""usage: start-probe.py SPIES TESTS_PER_MIN MODE [N]   Short tests: own peer -> one relay -> another own peer. No reports needed.
First own peers are tested in pairs. A pair that works then tests one relay each time. Relays that passed join the group of the pair, the others count as refused by it.
A group is trusted with 20 relays if clearly more passed than were refused (2 standard deviations), or if 95% of all relays were tried and more passed.
MODE refuse: spies pass nothing from or to honest relays. watch: they pass everything. half: they lose half of what has an honest neighbour."""
import random, sys, math
def node(rng, share, per_min, mode, n, peers=12, minutes=90, known_at=8, z=2):
    bad = round(share * n); spy = lambda r: r < bad; mine = rng.sample(range(n), peers); T = (15, 20, 30, 45, 60, 90); out = {}
    def passes(route):
        for a, b in zip(route, route[1:]):
            if spy(a) != spy(b) and (mode == "refuse" or mode == "half" and rng.random() < .5): return False
        return True
    up = {p: p for p in mine}; ok = set(); tried = {}; passed = {}
    def root(x):
        while up[x] != x: x = up[x]
        return x
    todo = [(a, b) for i, a in enumerate(mine) for b in mine[i + 1:]]; rng.shuffle(todo); trust = 0
    for i in range(int((minutes - known_at) * per_min)):
        if todo and (i % 2 == 0 or not ok):
            while todo and root(todo[-1][0]) == root(todo[-1][1]): todo.pop()
            if todo:
                a, b = todo.pop()
                if passes((a, b)): ok.add((a, b)); up[root(a)] = root(b)
        elif ok:
            e, last = rng.choice(sorted(ok)); g = root(e); seen = {x for (q, x) in tried if root(q) == g}
            new = [x for x in range(n) if x not in seen and x not in mine]
            if new: x = rng.choice(new); tried[g, x] = passes((e, x, last))
        t = known_at + (i + 1) / per_min
        res = {}
        if t in T or i % 5 == 0:
            for (q, x), good in tried.items(): r = res.setdefault(root(q), [{p for p in mine if root(p) == root(q)}, set()]); r[0 if good else 1].add(x)
            trust = 0
            for g, (yes, no) in res.items():
                y, m = len(yes), len(no) + sum(root(p) != g for p in mine)
                if y >= 20 and (y - m >= z * math.sqrt(y + m) or y + m >= .95 * n and y > m): trust = max(trust, (len(yes), 2 if sum(map(spy, yes)) * 2 > y else 1)) if trust else (y, 2 if sum(map(spy, yes)) * 2 > y else 1)
        if t in T: out[t] = trust[1] if trust else 0
    return out
if __name__ == "__main__":
    s, pm, mode = float(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 196; rng = random.Random(1); O = [node(rng, s, pm, mode, n) for _ in range(200)]; T = (15, 20, 30, 45, 60, 90)
    print(f"{s:.0%} {mode:7} {n:4} relays {pm}/min | honest " + " ".join(f"{100 * sum(o[t] == 1 for o in O) / len(O):4.0f}%" for t in T), "| spy group", " ".join(f"{100 * sum(o[t] == 2 for o in O) / len(O):4.0f}%" for t in T), flush=True)
