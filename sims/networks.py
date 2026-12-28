"""usage: networks.py RUN.tar.gz OUT.json   Who had whom as an outgoing peer, who accepts connections, and how long private hops took."""
import csv, gzip, io, json, random, re, sys, tarfile
from collections import defaultdict
path, out = sys.argv[1:]; name = path.split("/")[-1].removesuffix(".tar.gz")
with tarfile.open(path) as t:
    get = lambda f: t.extractfile(f"{name}/{f}").read()
    ev, ag = get("events.csv.gz"), get("shadow_agents.yaml").decode()
B = dict(re.findall(r"^  (\S+):\n((?:    .*\n|\n)+)", ag, re.M))
ip = {m[1]: h for h, b in B.items() if (m := re.search(r"ip_addr: *[\"']?([\d.]+)", b))}
real = sorted(h for h, b in B.items() if "--p2p-bind-port" in b); I = {h: i for i, h in enumerate(real)}
opened = ["blocked_inbound_ports" not in B[h] for h in real]
pairs, sure, stem, sent = set(), set(), defaultdict(list), {}
for r in csv.DictReader(io.TextIOWrapper(gzip.open(io.BytesIO(ev)), newline="")):
    if r["kind"] == "sent": sent[r["tx"]] = (I[r["node"]], float(r["time"])); continue
    if r["kind"] not in ("ann", "stem"): continue
    a, b = I.get(ip.get(r["peer"])), I[r["node"]]
    if a is None: continue
    pairs.add((min(a, b), max(a, b)))
    if r["kind"] == "stem": sure.add((a, b)); stem[r["tx"]].append((float(r["time"]), a, b))
rng = random.Random(1); peers = [set() for _ in real]; odd = 0
for a, b in sorted(pairs):
    if not opened[a] and not opened[b]: odd += 1; continue
    if not opened[a]: ways = [(a, b)]
    elif not opened[b]: ways = [(b, a)]
    else: ways = [w for w in ((a, b), (b, a)) if w in sure] or [rng.choice(((a, b), (b, a)))]
    for x, y in ways: peers[x].add(y)
wrong = sum(not opened[b] for _, b in sure)
hops, length = [], []
for x, L in stem.items():
    L.sort(); at = {sent[x][0]: sent[x][1]} if x in sent else {}
    for t, a, b in L:
        if a in at and 0 < t - at[a] < 5: hops.append(round(t - at[a], 3))
        at.setdefault(b, t)
    length.append(len(L))
json.dump(dict(open=opened, peers=[sorted(p) for p in peers], hops=random.Random(1).sample(hops, min(2000, len(hops)))), open(out, "w"))
hops.sort(); print(name, "nodes", len(real), "open", sum(opened), "pairs", len(pairs), "peers/node %.1f" % (sum(map(len, peers)) / len(real)), "odd pairs", odd, "private hops to closed nodes", wrong, "hops/tx %.2f" % (sum(length) / len(length)), "hop median %.3f p95 %.3f s" % (hops[len(hops)//2], hops[int(.95*len(hops))]))
