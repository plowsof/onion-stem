"""usage: group-summary.py CSV...   Means over networks, with 95% intervals between networks."""
import csv, sys, statistics as st
from collections import defaultdict
R = defaultdict(list)
for f in sys.argv[1:]:
    for r in csv.reader(open(f)): R[tuple(r[1:7]) if r[4] == "linked" else tuple(r[1:6])].append([float(x) if x else 0 for x in r[7:]])
print("size | spy members | spy hosts | attack | hosts (linked: txs, online) | named | >90% sure | possible senders | rounds | stuck")
for k, v in R.items(): print(" | ".join(k), "|", " | ".join("%.1f ±%.1f" % (st.mean(x), 2.365 * st.stdev(x) / len(x) ** .5) for x in zip(*v)))
