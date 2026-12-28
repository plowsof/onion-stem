"""usage: observer-summary.py observer-out/*.csv    Means over networks, with 95% intervals"""
import csv, sys, collections, statistics as st
D = collections.defaultdict(list); last = None
for f in sys.argv[1:]:
    for r in csv.reader(open(f)): D[tuple(r[1:5])].append([float(x) for x in r[5:]])
for k, v in D.items():
    if k[:2] != last: print("\nspies among real peers", k[0], "among all reachable nodes", k[1]); last = k[:2]
    print("  %-26s %-6s n=%d" % (k[2], k[3], len(v)), "  ".join("%s %5.1f ±%.1f" % (n, st.mean(c), 2.365 * st.stdev(c) / len(c) ** .5) for n, c in zip(("named", ">90% sure", "in ten"), zip(*v))))
