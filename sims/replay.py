"""usage: replay.py NETWORK.json DRAWS COPIES > out.csv
COPIES = how many nodes each recorded unreachable node stands for: 1 gives 59% unreachable, 22 gives 97%.

Replays Dandelion++, Dandelion++ with fixed first peers, onion + Dandelion++ and onion alone on a recorded network.

The spies are strong: they know every connection, all delay distributions, and which node made a tx public, and they
give each possible sender its exact probability. They do not combine several tries of one tx, or several txs."""
import json, os, sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
Q, TX_RATE, DECOY, EXIT, RETRY = .2, .3, 600, 10, 75
TRIES = int(os.environ.get("TRIES", 3))   # onion routes to try before plain Dandelion++
SPIES = [float(x) for x in os.environ.get("SPIES", ".05 .10 .20 .36 .49").split()]     # 36% and 49%: likely spies among real peer picks, see proposal.md

class Net:
    def __init__(s, path, copies, rng):
        d = json.load(open(path)); opened = np.array(d["open"]); s.hops = np.array(d["hops"])
        re = np.flatnonzero(opened); new = -np.ones(len(opened), int); new[re] = np.arange(len(re)); s.r = len(re)
        peers = [new[d["peers"][i]] for i in re]; closed = [new[d["peers"][i]] for i in np.flatnonzero(~opened)]
        pool = np.concatenate(closed); peers += closed               # reachable nodes come first
        for _ in range(copies - 1):                                  # more unreachable nodes, connected like the recorded ones
            peers += [np.unique(rng.choice(pool, len(c))) for c in closed]
        s.peers = [p for p in peers if len(p)]; s.n = len(s.peers); assert len(s.peers) == len(peers)
    def matrix(s, peers):
        A = np.zeros((s.n, s.r), np.float32)
        for i, p in enumerate(peers): A[i, p] = 1 / len(p)
        return A

def stem_evidence(A, r, spy):
    """P(evidence | sender): columns = 'a spy got it first from node v' for every node v, then 'v made it public'."""
    H = np.flatnonzero(~spy); T = A[:r]
    N = np.linalg.inv(np.eye(len(H)) - (1 - Q) * T[np.ix_(H, H)])
    G = A[:, H] @ N                                                  # how often the route visits each honest relay
    caught = np.zeros((A.shape[0], r)); caught[:, H] = G * (1 - Q) * T[H][:, spy].sum(1)
    direct = A[:, spy].sum(1); caught[np.arange(r), np.arange(r)] += direct[:r]
    fluff = np.zeros((A.shape[0], r)); fluff[:, H] = G * Q
    return caught, direct, fluff                                      # direct[r:] = caught straight from an unreachable node

def score_stem(A, r, spy):
    """Exact scores for Dandelion++. Returns right guesses, right and over 90% sure, list of (weight, possible senders)."""
    caught, direct, fluff = stem_evidence(A, r, spy); ok = np.ones(A.shape[0], bool); ok[:r] = ~spy; n = ok.sum()
    E = np.concatenate([caught, fluff], 1)[ok]; w = E.sum(0); use = w > 1e-9; E = E[:, use] / w[use]; w = w[use] / n
    best = E.max(0); ent = -(E * np.log2(np.maximum(E, 1e-30))).sum(0); sure = direct[r:].sum() / n
    assert abs(w.sum() + sure - 1) < 1e-3
    return (w * best).sum() + sure, (w * best * (best > .9)).sum() + sure, [(sure, 1.)] + list(zip(w, 2 ** ent))

def kernel(samples, width, top):
    h = np.histogram(samples, np.arange(0, top + width, width))[0] / len(samples) / width
    return lambda dt: np.where((dt >= 0) & (dt < top), h[np.clip((dt / width).astype(int), 0, len(h) - 1)], 0)

def onion(net, A, spy, rng, decoys, stem, drop, window=900, fixed=False, fakes=0, users=0):
    """fixed: every node keeps one entry, and the spies know which nodes sit behind their own entries.
    fakes: extra spy relays that are only used as middle and exit. users: follow this many senders for 10 txs each."""
    r, n = net.r, net.n; ok = np.ones(n, bool); ok[:r] = ~spy; honest = np.flatnonzero(ok); hop = lambda k: rng.choice(net.hops, k)
    link = lambda k: hop(k) + hop(k) + hop(k)                         # open a connection (one round trip more), then send
    caught, direct, fluff = stem_evidence(A, r, spy)
    R = r + fakes; spyr = np.concatenate([spy, np.ones(fakes, bool)]); A0 = A
    if fixed:
        own_entry = np.array([rng.choice(q) for q in net.peers]); A = A * ~spy * ~spy[own_entry][:, None]
        A = A / np.maximum(A.sum(1, keepdims=True), 1e-9)              # what the spies know: who is not behind an entry of theirs
    J = A * ok[:, None]; J = (J / np.maximum(J.sum(0), 1e-9)).T.astype(np.float32)        # J[e] = who is behind entry e
    entry_ok = A[:, ~spy].sum(1) * ok; null = entry_ok / entry_ok.sum(); p_entry = entry_ok.sum() / len(honest); H = ~spy
    def route(S):
        E = own_entry[S] if fixed else np.array([rng.choice(net.peers[s]) for s in S]) if len(S) < 2000 else \
            np.array([net.peers[s][int(u * len(net.peers[s]))] for s, u in zip(S, rng.random(len(S)))])
        M = rng.integers(R, size=len(S)); X = rng.integers(R, size=len(S))
        while (b := (M == E) | (X == E) | (X == M)).any(): M[b] = rng.integers(R, size=b.sum()); X[b] = rng.integers(R, size=b.sum())
        return E, M, X
    def walk(x):                                                       # Dandelion++ from the exit: evidence and time
        t, v = 0., x
        if not stem: return ("fluff", x), 0.
        while True:
            t += rng.choice(net.hops); w = rng.choice(net.peers[v])
            if spy[w]: return ("caught", v), t
            v = w
            if rng.random() < Q: return ("fluff", v), t
    many = np.concatenate([link(20000) + link(20000)]); f = kernel(many, .05, 4)
    starts = rng.choice(np.flatnonzero(H), 3000); g = {}
    walks = [walk(x) for x in starts]
    for kind in ("caught", "fluff"):
        t = np.array([t for (k, _), t in walks if k == kind]) if any(k == kind for (k, _), _ in walks) else np.zeros(1)
        g[kind] = kernel(rng.choice(many, 40000) + rng.exponential(EXIT, 40000) + rng.choice(t, 40000), .25, 100)
    rate = TX_RATE + (n / DECOY if decoys else 0)
    k = rng.poisson(rate * (window + 100)); S = rng.choice(honest, k); t0 = rng.random(k) * (window + 100); E, M, X = route(S)
    te = t0 + hop(k); e, m, x = spy[E], spyr[M], spyr[X]
    A1 = np.flatnonzero(e & ~m); B1 = np.flatnonzero(e & m & ~x); C1 = np.flatnonzero(~e & m & ~x)
    A1, B1, C1 = (c[np.argsort(te[c])] for c in (A1, B1, C1))
    def near(c, lo, hi): return c[np.searchsorted(te[c], lo):np.searchsorted(te[c], hi)]
    right = sure = 0; sizes = []; total = int(TX_RATE * window); tries_used = []
    senders = np.repeat(rng.choice(honest, users), 10) if users else rng.choice(honest, total); total = len(senders); hits = []
    for s in senders:
        used = set(); post = None
        for attempt in range(TRIES if drop else 1):
            Ej, Mj, Xj = (int(a[0]) for a in route(np.array([s])))
            if not fixed and Ej in used and len(net.peers[s]) > len(used): continue
            used.add(Ej); tj = 100 + rng.random() * window * .999; tx = tj + link(1)[0] + link(1)[0]; E_, M_, X_ = spy[Ej], spyr[Mj], spyr[Xj]
            if X_ and M_: post = np.eye(1, n, s)[0] if E_ else J[Ej].copy()
            elif X_:
                c = near(A1, tx - 4, tx); c = c[M[c] == Mj]; w = f(tx - te[c])
                post = np.bincount(S[c], w, n) + null * rate * p_entry / R
                if E_: post[s] += f(np.array([tx - tj]))[0]
            else:
                (kind, v), dt = walk(Xj); T = tx + rng.exponential(EXIT) + dt; gk = g[kind]
                L = (caught if kind == "caught" else fluff)[:r, v] if stem else (np.arange(r) == v).astype(float)
                L = L * H; mean = L.sum() / R
                a = near(A1, T - 100, T); b = near(B1, T - 100, T); c = near(C1, T - 100, T)
                post = np.bincount(S[a], gk(T - te[a]) * mean, n) + np.bincount(S[b], gk(T - te[b]) * L[X[b]], n) + null * rate * p_entry * H.sum() / R * mean
                post += np.bincount(E[c], gk(T - te[c]) * L[X[c]], r).astype(np.float32) @ J
                own = gk(np.array([T - tj]))[0]
                if E_: post[s] += own * (L[Xj] if M_ else mean)
                elif M_: post += J[Ej] * own * L[Xj]
            if drop and ((X_ and post.max() < .5 * post.sum()) or (M_ and not X_ and not E_)): post = None; continue
            break
        if post is None:                                              # all tries dropped: plain Dandelion++
            (kind, v), _ = (("caught", s), 0) if spy[(w := own_entry[s] if fixed else rng.choice(net.peers[s]))] else (("fluff", w), 0) if rng.random() < Q else walk(w)
            post = np.eye(1, n, s)[0] if v >= r else (caught if kind == "caught" else fluff)[:, v] * ok
        post = post / post.sum(); top = np.flatnonzero(post >= post.max() * (1 - 1e-9)); q = post.max()
        hit = 1 / len(top) if s in top else 0; right += hit; sure += hit * (q > .9); hits.append(hit); nz = post[post > 0]
        sizes.append((1 / total, 2 ** -(nz * np.log2(nz)).sum()))
    if not users: return right / total, sure / total, sizes
    h = np.array(hits).reshape(users, 10); bad = spy[own_entry[senders[::10]]] if fixed else np.zeros(users, bool)
    return right / total, sure / total, sizes, 1 - (1 - h).prod(1), h.mean(1), bad

def median(sizes):
    v = np.array(sorted((s, w) for w, s in sizes)); return v[np.searchsorted(np.cumsum(v[:, 1]), .5 * v[:, 1].sum()), 0]

if __name__ == "__main__":
    path, draws = sys.argv[1], int(sys.argv[2]); name = os.path.basename(path)[:-5]
    for copies in (int(sys.argv[3]),):
        rng = np.random.default_rng([int(name), copies]); net = Net(path, copies, rng); label = "%.0f%% unreachable" % (100 - 100 * net.r / net.n); A = net.matrix(net.peers)
        for p in SPIES:
            for d in range(draws):
                spy = np.zeros(net.r, bool); spy[rng.choice(net.r, round(p * net.r), replace=False)] = True; ok = np.ones(net.n, bool); ok[:net.r] = ~spy
                bad = A[:, spy].sum(1)[ok]
                def out(what, res, ten): print(name, label, int(p * 100 + .5), d, what, *("%.4f" % x for x in (100 * res[0], 100 * res[1], median(res[2]), 100 * ten)), sep=",", flush=True)
                fixed = net.matrix([rng.choice(q, min(2, len(q)), replace=False) for q in net.peers]); a = score_stem(A, net.r, spy)
                out("Dandelion++", a, (1 - (1 - bad) ** 10).mean())
                own = spy[fixed.argmax(1)].astype(float)
                out("Dandelion++, fixed peers", score_stem(fixed, net.r, spy), own[ok].mean())
                for what, args in (("onion + Dandelion++", (True, True, False)), ("onion alone", (True, False, False)), ("onion + Dandelion++, no decoys", (False, True, False)), ("onion + Dandelion++, spies drop", (True, True, True))):
                    res = onion(net, A, spy, rng, *args); out(what, res, 1 - (1 - res[0]) ** 10)
