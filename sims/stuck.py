"""usage: stuck.py RUN   Txs that never became public: when sent, how many tries, was the first relay a spy."""
import sys; from pathlib import Path; from onion_privacy import *
if __name__ == "__main__":
    s = Run(Path(sys.argv[1]), 10, 10, 720, -1e9); of = defaultdict(int)
    for a, h in s.tx_of.items(): of[h] += 1
    for h, (n, t) in sorted(s.sent.items(), key=lambda x: x[1][1]):
        if t >= 720: print(round(t), n, "tries", of[h], "first relay", {True: "SPY", False: "honest"}[s.entry.get(n) in s.drop], "public after" if h in s.first["ann"] else "NOT public", round(s.first["ann"][h][0][0] - t) if h in s.first["ann"] else "")
    print("give-ups logged", s.count["ogiveup"], "end", round(max(x[0] for v in s.inn.values() for x in v)))
