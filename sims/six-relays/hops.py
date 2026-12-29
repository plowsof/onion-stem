"""usage: mix.py PATTERN NODES/WORK/TOP limit|free SEED   delay.py with hops 2.. picked by work (W) or evenly by address (A).
Attackers own a share of the relays, a share of the counted mining, or took over the TOP relays with most tickets. All of them only watch.
limit: at most 16 tickets count (1.85 kH/s); free: only the 5% limit. 6 relays, 5 s waits, decoys drawn like txs. First hop: any relay."""
import sys, numpy as np
PAT, ATT, LIM, SEED = sys.argv[1:5]; H, W = len(PAT) + 1, float(__import__("os").environ["WAIT"]); rng = np.random.default_rng(int(SEED))
R, n, BEAT, EXIT, HOPS, Q = 400, 13200, 120., W, .08, .2; T = 600.; TARGETS = 700; FAST, FB = .1, 20.
# mining: a quarter of the relays, very uneven (kH/s)
rate = np.zeros(R); rate[rng.choice(R, R // 4, replace=False)] = rng.lognormal(0, 1.3, R // 4)
count = np.minimum(rate, 1.85) if LIM == "limit" else rate.copy()
nodes, work, top = map(float, ATT.split("/"))              # share of relays / share of counted work / top relays taken over
spy = np.zeros(R, bool)
idle = np.flatnonzero(rate == 0); m = round(nodes * R); spy[rng.choice(idle, min(m, len(idle)), replace=False)] = True
if work:                                                   # spread evenly over their relays
    k0 = np.flatnonzero(spy) if spy.any() else rng.choice(idle, 40, replace=False); spy[k0] = True; count[k0] = work / (1 - work) * count.sum() / len(k0)
if top: spy[np.argsort(-count)[:int(top)]] = True
count = np.minimum(count, .05 * count.sum()); count /= count.sum(); p = spy.mean()
honest = np.arange(n); honest = honest[~np.isin(honest, np.flatnonzero(spy))]; entry = rng.integers(R, size=n)
win = int(T / BEAT); S = np.repeat(honest, win); t0 = (np.tile(np.arange(win), len(honest)) + rng.random(len(S))) * BEAT
fast = rng.random(n) < FAST if FAST else np.ones(n, bool)
if FAST:
    keep = ~fast[S]; S, t0 = S[keep], t0[keep]; hf = honest[fast[honest]]; w2 = int(T / FB); S2 = np.repeat(hf, w2); S = np.r_[S, S2]; t0 = np.r_[t0, (np.tile(np.arange(w2), len(hf)) + rng.random(len(S2))) * FB]
k = len(S)
route = np.empty((k, H), int); route[:, 0] = entry[S]
for i in range(1, H): route[:, i] = rng.choice(R, size=k, p=count) if PAT[i - 1] == "W" else rng.integers(R, size=k)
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
print(f"{PAT} {ATT} {LIM} {SEED} named {100 * hit / TARGETS:.1f} all {100 * full / TARGETS:.1f} spies {100 * p:.0f}% of relays {100 * count[spy].sum():.0f}% of picks by work", flush=True)
