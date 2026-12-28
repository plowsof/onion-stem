"""usage: replay-fixed-summary.py CSV...   Means over networks, with 95% intervals between networks."""
import csv, sys, statistics as st
from collections import defaultdict
R=defaultdict(list)
for f in sys.argv[1:]:
    for r in csv.reader(open(f)): R[tuple(r[1:5])].append([float(x) for x in r[5:]])
print("spy entries | spy relays | version | spies | named | >90% sure | in 10 txs | honest entry: named, in 10 | spy entry: named, in 10")
for k,v in R.items():
    c=[[x for x in y if x==x] for y in zip(*v)]
    print(" | ".join(k),"|"," | ".join("%.1f ±%.1f"%(st.mean(x),2.365*st.stdev(x)/len(x)**.5) if len(x)>1 else "-" for x in c))
