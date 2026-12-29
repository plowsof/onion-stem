"""usage: delay.py SHARE RELAYS WAIT SEED BEAT FAST FASTBEAT   Like relays.py, with the exit waiting as long as the relays, and optionally a share FAST of nodes that send every FASTBEAT seconds; real txs then only come from those, and the spies know which they are.
        How often do spies who only watch name the sender, with 3 or 4 (or more) relays and a random wait at every relay?
Simplified network: one packet per node at a random moment in every 120 s window, 97% unreachable, relays picked evenly, a kept first hop. A real tx takes the place of a beat.
Spies follow a packet through their own relays for certain. Through an honest relay they weigh every packet that went in before by its time (exponential wait).
The last relay waits 10 s on average and starts Dandelion++; if that goes straight to a spy, the spies suspect the relay it came from. They always name their best guess.
Check: replay-based heartbeat.py gives about 27% (3 relays, no middle wait) and 19% (10 s) at 49% spies."""
import sys, numpy as np
p, H, W = float(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]); rng = np.random.default_rng([int(sys.argv[4]) if len(sys.argv) > 4 else 1, H])
R, n, BEAT, EXIT, HOPS, Q = 400, 13200, float(sys.argv[5]), float(sys.argv[3]), .08, .2; T = 600.; TARGETS = 1500; FAST, FB = float(sys.argv[6]), float(sys.argv[7])
spy = np.zeros(R, bool); spy[rng.choice(R, round(p * R), replace=False)] = True
honest = np.arange(n); honest = honest[~np.isin(honest, np.flatnonzero(spy))]; entry = rng.integers(R, size=n)
win = int(T / BEAT); S = np.repeat(honest, win); t0 = (np.tile(np.arange(win), len(honest)) + rng.random(len(S))) * BEAT
fast = rng.random(n) < FAST if FAST else np.ones(n, bool)
if FAST:
    keep = ~fast[S]; S, t0 = S[keep], t0[keep]; hf = honest[fast[honest]]; w2 = int(T / FB); S2 = np.repeat(hf, w2); S = np.r_[S, S2]; t0 = np.r_[t0, (np.tile(np.arange(w2), len(hf)) + rng.random(len(S2))) * FB]
k = len(S)
route = np.empty((k, H), int); route[:, 0] = entry[S]
for i in range(1, H): route[:, i] = rng.integers(R, size=k)
wait = lambda m, size: rng.exponential(m, size) if m else np.zeros(size)
hop = lambda size: HOPS + rng.exponential(HOPS / 2, size)
arr = np.empty((k, H)); arr[:, 0] = t0 + hop(k); 
for i in range(1, H): arr[:, i] = arr[:, i - 1] + wait(W, k) + hop(k)
# what went into each relay, by time, and whether a spy sent it or it came from a node (then the relay itself is the first hop)
order = np.lexsort((arr.ravel(), route.ravel())); flat_r, flat_t = route.ravel()[order], arr.ravel()[order]; start = np.searchsorted(flat_r, np.arange(R + 1))
pk, pos = order // H, order % H
def lag(d, m):
    d = d - HOPS; return np.where(d > 0, np.exp(-np.maximum(d, 0) / (m if m else HOPS / 2)) / (m if m else HOPS / 2), 0)
def upstream(c, i):
    """spies hold relay i of packet c: follow it back. Returns ('s', sender) or ('h', honest relay, time it came out of there, its place)"""
    while i >= 0 and spy[route[c, i]]:
        i -= 1
    return ("s", S[c]) if i < 0 else ("h", route[c, i], arr[c, i + 1], i)
def back(relay, t, m, depth, w, out):
    """the packet left honest `relay` at t: share w over everything that went in before"""
    if depth == 0 or w < 1e-4: return
    a, b = start[relay], start[relay + 1]; lo, hi = a + np.searchsorted(flat_t[a:b], [t - 7 * (m if m else .3) - HOPS, t])
    if lo >= hi: return
    L = lag(t - flat_t[lo:hi], m); tot = L.sum()
    if tot <= 0: return
    for j, l in zip(range(lo, hi), L / tot * w):
        if l < 1e-4: continue
        c, i = pk[j], pos[j]
        if i == 0 or not spy[route[c, i - 1]]: continue            # came from an honest relay, or from a node to its honest first hop: a dead end
        u = upstream(c, i - 1)
        if u[0] == "s":
            if fast[u[1]]: out[u[1]] = out.get(u[1], 0) + l
        else: back(u[1], u[2], W, depth - 1, l, out)
ok = np.flatnonzero((t0 > 150) & (t0 < T - 120 - 10) & fast[S]); hit = sure = 0; full = 0
for c in rng.choice(ok, TARGETS, replace=False):
    out = {}; X = route[c, H - 1]
    if spy[X]:
        u = upstream(c, H - 1)
        if u[0] == "s": out[u[1]] = 1.; full += 1
        else: back(u[1], u[2], W, H - 1, 1., out)
    elif rng.random() < (1 - Q) * p: back(X, arr[c, H - 1] + HOPS + (rng.exponential(EXIT) if EXIT else 0) + hop(1)[0], EXIT, H, .6, out)
    if out:
        s = max(out, key=out.get); hit += s == S[c]; sure += s == S[c] and out[s] > .9
done = arr[:, -1] + wait(EXIT, k) - t0
print(f"{p} {H} relays wait {W:g} beat {BEAT:g} fast {FAST:g}/{FB:g}: named {100 * hit / TARGETS:.1f} sure {100 * sure / TARGETS:.1f} all {100 * full / TARGETS:.1f} route median {np.median(done):.0f} s", flush=True)
