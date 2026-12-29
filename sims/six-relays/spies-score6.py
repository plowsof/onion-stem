"""usage: spies-score.py RUN   A run with spies that drop on purpose. Sender named, by what the sender's first relay is, and what the spies dropped."""
import re, sys; from collections import Counter; from pathlib import Path; from onion_privacy6 import *
if __name__ == "__main__":
    run = Path(sys.argv[1]); s = Run(run, 10, 10, 720, -1e9); end = max(x[0] for v in s.inn.values() for x in v); spies = s.drop & s.open; memo = {}; r = {}
    late = [h for h, (n, t) in s.sent.items() if t >= 720]; s.txs = [h for h in late if h in s.first["ann"] and s.sent[h][0] not in spies]
    why = Counter(m[1] for p in run.glob("daemon_logs/*/bitmonero.log") for m in re.finditer(r"SIMTX odrop <\w+> (\S+)", p.read_text(errors="replace")))
    for h in s.txs:
        who = s.sent[h][0]; e = s.entry.get(who); stem = next((p for _, n, p in s.first["stem"].get(h, ()) if p == who), None)
        d, o, sure, _ = s.guess(h, spies, memo); k = ("no onion" if e is None else "first relay spy" if e in spies else "first relay honest", "by onion" if h in s.exit_of else "plain Dandelion++"); q = r.setdefault(k, [0, 0, []]); q[0] += 1; q[1] += d or o; q[2].append(round(s.first["ann"][h][0][0] - s.sent[h][1]))
    print("spies", len(spies), "of", len(s.open), "| txs", len(late), "public", len(s.txs), "| dropped", dict(why), "| end", round(end))
    for k, (n, m, t) in sorted(r.items()): print(k, f"txs {n} named {m} typical wait {sorted(t)[len(t)//2]} s")
