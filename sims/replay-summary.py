"""usage: replay-summary.py CSV...   Means over the networks, with 95% intervals between networks for the right guesses."""
import csv, sys
from collections import defaultdict
import statistics as st
R = defaultdict(lambda: defaultdict(list))
for f in sys.argv[1:]:
    for row in csv.reader(open(f)):
        net, label, p, d = row[:4]; what = ",".join(row[4:-4]); R[label, int(p), what][net].append([float(x) for x in row[-4:]])
print("| Unreachable | Spies | Version | Sender named | Named and over 90% sure | Typical number of possible senders | Named at least once in 10 txs |\n|---|---|---|---|---|---|---|")
for (label, p, what), nets in sorted(R.items(), key=lambda k: (k[0][0], k[0][1])):
    m = [[st.mean(c) for c in zip(*v)] for v in nets.values()]; c = list(zip(*m))
    e = 2.365 * st.stdev(c[0]) / len(m) ** .5 if len(m) > 1 else 0
    print(f"| {label.split()[0]} | {p}% | {what} | {st.mean(c[0]):.1f}% ±{e:.1f} | {st.mean(c[1]):.1f}% | {st.mean(c[2]):,.0f} | {st.mean(c[3]):.0f}% |")
