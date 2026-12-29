"""usage: report-leak.py   Do reports tell spies more? First and last relay are spies, the 4 between are honest. The last one sees a packet and has to say which
of the packets that first relays passed on lately it was. It weighs every candidate exactly by time (numerical densities). Share of right guesses.
none: only the way out. reply: every relay hands a note back at once. waits: after another random wait. fixed: at fixed times after the packet came, always the same number, filled up if missing."""
import numpy as np
rng = np.random.default_rng(1); W, HOP, N = 5., .1, 40000; G = np.arange(0, 400, .5)
def dens(x): h, _ = np.histogram(x, bins=np.append(G, 400)); h = np.convolve(h, np.ones(5) / 5, "same"); return (h + .01) / (h + .01).sum() / .5
out = lambda n: rng.exponential(W, (n, 4)).sum(1) + 5 * HOP                    # 4 honest relays wait
back = {"none": None, "reply": lambda n: np.full(n, 5 * HOP) + rng.normal(0, .05, n), "waits": lambda n: rng.exponential(W, (n, 4)).sum(1) + 5 * HOP, "fixed": None}
D = dens(out(400000)); look = lambda d, x: np.where((x >= 0) & (x < 400), d[np.clip((x / .5).astype(int), 0, len(G) - 1)], 1e-9)
print("rivals = other packets that first relays passed on, per minute")
for rate in (5, 30, 120):
    row = []
    for k, f in back.items():
        win = 0; n = 3000; m = rng.poisson(rate * 2, n); B = dens(np.abs(f(400000))) if f else None
        for i in range(n):
            o = out(1)[0]; t = np.append(0, rng.uniform(-60, 60, m[i]))        # when each candidate left its first relay; the last relay got ours at o
            s = np.log(look(D, o - t))
            if f:                                                               # the last relay answers at o; when did an answer reach each first relay?
                a = np.append(o + abs(f(1)[0]), t[1:] + out(m[i]) + np.abs(f(m[i]))); s = s + np.log(look(B, a - o))
            # fixed: the note reaches a first relay a known time after its own packet left, whatever happens behind: nothing to weigh
            win += s.argmax() == 0
        row.append(f"{k} {100 * win / n:5.1f}%")
    print(f"{rate:4} rivals | " + " | ".join(row), flush=True)
