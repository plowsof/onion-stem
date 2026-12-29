"""usage: compare6.py RUN...   Txs public by minute sent and by the first hop, and when each sender changed its first hop"""
import re, sys; from pathlib import Path; from collections import defaultdict
runs = sys.argv[1:]; sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); from onion_privacy6 import Run
if __name__ == "__main__":
    for v in runs:
        s = Run(Path("sim/out/" + v), 10, 10, 0, -1e9); spies = s.drop & s.open; b = defaultdict(lambda: [0, 0]); f = defaultdict(lambda: [0, 0])
        ip = {m[1]: h for h, t in re.findall(r"^  (\S+):\n((?:    .*\n|\n)+)", Path(f"sim/out/{v}/shadow_agents.yaml").read_text(), re.M) if (m := re.search(r"ip_addr: *[\"']?([\d.]+)", t))}
        first, changed = {}, 0
        for n in {n for n, _ in s.sent.values()}:
            for p in Path(f"sim/out/{v}/daemon_logs").glob(f"*{n}/bitmonero.log"):
                txt = p.read_text(errors="replace"); changed += txt.count("The first hop of own txs drops packets")
                to = [ip.get(m[2], m[2]) for m in re.finditer(r"SIMTX osend <\w+> (?!test)(\S+) ([\d.]+):", txt)]
                first[n] = [x for i, x in enumerate(to) if i == 0 or to[i - 1] != x]
        for h, (n, t) in s.sent.items():
            p = h in s.first["ann"]; k = int(t // 60) // 4 * 4
            for d, key in ((b, k), (f, "started with a " + ("spy" if (first.get(n) or [None])[0] in spies else "honest") + " first hop")): d[key][0] += 1; d[key][1] += p
        print(v, "| public/sent by minute", {k: f"{b[k][1]}/{b[k][0]}" for k in sorted(b)}, "|", {k: f"{x[1]}/{x[0]}" for k, x in f.items()}, "| first hops replaced", changed)
        for n, L in sorted(first.items()):
            if len(L) > 1 or L and L[0] in spies: print("   ", n, " -> ".join(x + (" (spy)" if x in spies else "") for x in L))
