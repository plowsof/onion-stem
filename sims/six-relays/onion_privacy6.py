#!/usr/bin/env python3
"""For six relays with waits by load. How often can spies who only watch name the sender of a tx?   usage: onion_privacy6.py RUN_DIR [--relay-wait 10] | --test

Spies are picked afterwards: random sets of relays that accept connections, a share of all such nodes. They work together:
  D++ rule    the peer that first handed one of them the tx, or else the first that announced it (as in privacy.py)
  onion rule  follow the onion packets. A packet from a node that accepts no connections is its own, since that cannot be a relay.
              Through an honest relay, weigh all packets that went in before by their time, and the relay's own beats.
              If the exit is honest, start from the node that handed them the tx.
They always name their best guess, and know everything about the design. "sure": right, with more than 90% of the weight.
"""
import argparse, bisect, json, math, random, re, sys, tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "txrelay-v2-sim"))
from analyze import pct, ts
import os; HOPS = int(os.environ.get("HOPS", 6))  # relays on a route
SIM = re.compile(r"(?:\[([\d.]+):\d+ (\w+)\] )?SIMTX (\w+) <([0-9a-f]+)>(?: (\S+))?")
SENT = re.compile(r"\[RPC.*added to pool: txid <([0-9a-f]{64})>")
BEAT, HOP = 120., .02

def one(path):
    ev, sent = [], {}
    for line in open(path, errors="replace"):
        if "SIMTX " in line:
            if m := SIM.search(line): ev.append((ts(line), m[3], m[4], m[1], m[2], (m[5] or "").strip("<>")))
        elif "added to pool" in line and (m := SENT.search(line)): sent.setdefault(m[1], ts(line))
    return path.parent.name.removeprefix("monero-"), ev, sent

class Run:
    def __init__(s, run, relay_wait, exit_wait, from_s, settle):
        s.W, s.X, s.fixed = relay_wait, exit_wait, False
        hosts = re.findall(r"^  (\S+):\n((?:    .*\n|\n)+)", (run / "shadow_agents.yaml").read_text(), re.M)
        ip = {m[1]: h for h, b in hosts if (m := re.search(r"ip_addr: *[\"']?([\d.]+)", b))}
        s.drop = {h for h, b in hosts if "SIM_ONION_DROP" in b or "SIM_ONION_ATTACK" in b}
        with ProcessPoolExecutor(2) as ex: res = list(ex.map(one, sorted(run.glob("daemon_logs/*/bitmonero.log"))))
        s.open = {n for n, ev, _ in res if any(e[4] == "INC" for e in ev)}
        s.recv, s.up, s.exits, s.tx_of, inn, first = {}, {}, {}, {}, defaultdict(list), {"stem": defaultdict(dict), "ann": defaultdict(dict)}
        s.sent, sends, gave_up = {}, defaultdict(lambda: defaultdict(int)), set(); s.count = defaultdict(int)
        for n, ev, sent in res:
            for h, t in sent.items(): s.sent[h] = (n, t)
            for t, kind, a, peer, _, b in ev:
                peer = ip.get(peer, peer); s.count[kind] += 1
                if kind == "oin": s.recv.setdefault(a, (t, n, peer)); inn[n].append((t, a, peer))
                elif kind == "ofwd": s.up[b] = (n, a)
                elif kind == "oexit": s.exits[a] = (n, t)
                elif kind == "osend":
                    if b not in ("decoy", "test"): s.tx_of[a] = b
                elif kind == "ogiveup": gave_up.add(a)
                elif kind in first: first[kind][a].setdefault((n, peer), t)
        for a, (t, n, peer) in s.recv.items():
            if a not in s.up: sends[peer][n] += 1      # its own packets: which first hop gets them
        s.entry = {p: max(d, key=d.get) for p, d in sends.items()}
        s.inn = {n: sorted(v) for n, v in inn.items()}; s.int = {n: [x[0] for x in v] for n, v in s.inn.items()}
        end = max((x[0] for v in s.inn.values() for x in v), default=0)
        s.wait = {}                                     # a relay's average wait at its load, which spies can work out
        for n, v in s.inn.items(): s.wait[n] = min(s.W, max(3., 5 * 600 / max(1, len(v) * 600 / max(600, end - v[0][0]))))
        s.first = {k: {h: sorted((t, n, p) for (n, p), t in d.items()) for h, d in v.items()} for k, v in first.items()}
        s.exit_of = defaultdict(list)                  # tx -> [(time, exit node, packet)], every try that arrived
        for a, (n, t) in s.exits.items():
            b = a
            while b in s.up: b = s.up[b][1]
            if b in s.tx_of: s.exit_of[s.tx_of[b]].append((t, n, a))
        end = max(t for _, t in s.sent.values()) - settle
        s.txs = [h for h, (n, t) in s.sent.items() if from_s <= t <= end and h in s.first["ann"]]
        s.gave_up = sum(h in gave_up for h in s.txs); s.by_onion = sum(h in s.exit_of for h in s.txs)
        s.delay = [s.first["ann"][h][0][0] - s.sent[h][1] for h in s.txs]

    def follow(s, packet, spies):
        """The packet reached a spy: go back as far as spies saw it. (node, time it came from there, first spy), node is no spy."""
        while True:
            if packet not in s.recv: return None
            t, n, peer = s.recv[packet]
            if peer not in spies: return peer, t, n
            if packet not in s.up: return None         # a spy's own
            packet = s.up[packet][1]

    def behind(s, node, t, to, wait, spies, depth, memo):
        """An honest node passed something on at t: what it can have been, as {sender: weight}. The rest are dead ends."""
        if node not in s.open: return {node: 1.}
        if depth == 0 or node not in s.inn: return {}
        T, m = s.int[node], max(min(wait, s.wait.get(node, wait)), .05); lo, hi = bisect.bisect_left(T, t - 6 * m), bisect.bisect_right(T, t - HOP / 2)
        rows = [(math.exp(-(t - T[i]) / m) / m / (len(s.open) if to else 1), s.inn[node][i]) for i in range(lo, hi)]
        own = 1 / BEAT if to and s.entry.get(node) == to else 0
        total = own + sum(r[0] for r in rows); out = {}
        if not total: return out
        if own: out[node] = own / total
        for weight, (_, packet, peer) in rows:
            if peer not in spies: continue             # nobody saw this one: a dead end
            for who, w in s.source(packet, spies, depth - 1, memo).items(): out[who] = out.get(who, 0) + w * weight / total
        return out

    def source(s, packet, spies, depth, memo):
        if (packet, depth) not in memo:
            f = s.follow(packet, spies); memo[packet, depth] = s.behind(*f, s.W, spies, depth, memo) if f else {}
        return memo[packet, depth]

    def guess(s, h, spies, memo=None):
        out, memo = {}, {} if memo is None else memo; sender = s.sent[h][0]
        dpp = next((p for k in ("stem", "ann") for _, n, p in s.first[k].get(h, ()) if n in spies and p not in spies), None)
        at = next(((t, a) for t, n, a in sorted(s.exit_of.get(h, ())) if n in spies), None)
        if at: out = s.source(at[1], spies, HOPS - 1, memo)
        else:
            row = next(((t, p) for t, n, p in s.first["stem"].get(h, ()) if n in spies and p not in spies), None)
            if row: out = s.behind(row[1], row[0], None, s.X, spies, HOPS, memo)
        best = max(out, key=out.get) if out else None
        return dpp == sender, best == sender, best == sender and out[best] > .9, best not in (None, sender) and out[best] > .9

    def score(s, share, draws):
        """share: of the nodes that accept connections, or None for the relays that dropped packets in this run"""
        if share is None: share, draws = len(s.drop & s.open) / len(s.open), 1
        pool, rng, k = sorted(n for n in s.open if "relay" in n), random.Random(1), round(share * len(s.open)); r = [0] * 5
        if len(pool) < 1.2 * k: pool = sorted(s.open)     # tiny networks: miners and seeds can be spies too
        for _ in range(draws):
            spies, memo = set(rng.sample(pool, k)) if not s.fixed else s.drop & s.open, {}
            for h in s.txs:
                if s.sent[h][0] not in spies: r[4] += 1; r[:4] = [a + b for a, b in zip(r, s.guess(h, spies, memo))]
        return {"nodes": k} | {n: round(100 * x / r[4], 1) for n, x in zip(("dpp_rule", "onion_rule", "onion_sure", "onion_sure_but_wrong"), r)}

    def dropping(s):
        if not s.drop: return {}
        s.fixed = True; r = s.score(None, 1); s.fixed = False; return {"droppers": r}

def measure(run, relay_wait=10., exit_wait=10., from_s=720, settle=200, draws=40, shares=(.14, .35, .49)):
    s = Run(run, relay_wait, exit_wait, from_s, settle)
    return {"run": run.name, "txs": len(s.txs), "open": len(s.open), "packets": dict(s.count), "through_onion": s.by_onion, "gave_up": s.gave_up,
            "until_announced_s": {"median": round(pct(s.delay, .5), 1), "p95": round(pct(s.delay, .95), 1)}} | {f"{100 * x:.0f}%": s.score(x, draws) for x in shares} | s.dropping()

def test():
    """u sends through relay-1, 2, 3 (exit), which hands the tx to relay-4. Every answer is known."""
    ips = {"u": "1.0.0.9", "w": "1.0.0.8"} | {f"relay-{i}": f"1.0.0.{i}" for i in range(1, 6)}; h, g = "a" * 64, "b" * 64
    P = "net.p2p.msg "; at = lambda t: f"2000-01-01 00:{int(t) // 60:02}:{t % 60:06.3f} "
    logs = defaultdict(list)
    for who, tx, start, first in (("u", h, 0, 0), ("w", g, 300, 5)):
        hop = [f"{first + i:016x}" for i in range(3)]
        logs[who] += [(start, f"[RPC0] INFO txpool Transaction added to pool: txid <{tx}> x"), (start + 1, f"SIMTX osend <{hop[0]}> {tx} x")]
        src = who
        for i in range(3):
            n, t = f"relay-{i + 1}", start + 1.1 + 5 * i
            logs[n].append((t, f"[{ips[src]}:1 INC] SIMTX oin <{hop[i]}>"))
            logs[n].append((t, f"SIMTX ofwd <{hop[i]}> <{hop[i + 1]}> 1:1") if i < 2 else (t, f"SIMTX oexit <{hop[i]}>")); src = n
        logs["relay-4"].append((start + 20, f"[{ips['relay-3']}:1 INC] SIMTX stem <{tx}> id")); logs["relay-5"].append((start + 30, f"[{ips['relay-4']}:1 INC] SIMTX ann <{tx}> id"))
        logs["relay-4"].append((start + 1, f"[{ips['relay-5']}:1 INC] SIMTX other <00>"))
    with tempfile.TemporaryDirectory() as d:
        run = Path(d)
        for n in ips: (run / "daemon_logs" / f"monero-{n}").mkdir(parents=True); (run / "daemon_logs" / f"monero-{n}" / "bitmonero.log").write_text("".join(at(t) + x + "\n" for t, x in sorted(logs[n])))
        (run / "shadow_agents.yaml").write_text("hosts:\n" + "".join(f"  {n}:\n    ip_addr: {i}\n" for n, i in ips.items()))
        s = Run(run, 5, 5, 0, -1)
        assert len(s.txs) == 2 and s.by_onion == 2 and len(s.open) == 5, (s.txs, s.by_onion, s.open)
        # spies -> (named by the D++ rule, by the onion rule): all three relays; only the first; first and exit, the middle has no other packets;
        # first two and the node after the exit; only that node
        for spies, want in (((1, 2, 3), (0, 1)), ((1,), (0, 0)), ((1, 3), (0, 1)), ((1, 2, 4), (0, 1)), ((4,), (0, 0)), ((2, 3), (0, 0))):
            got = [s.guess(h, {f"relay-{i}" for i in spies})[:2] for h in s.txs]; assert got == [want] * 2, (spies, want, got)
    print("onion_privacy.py: all known answers right")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("runs", nargs="*", type=Path); p.add_argument("--test", action="store_true")
    p.add_argument("--relay-wait", type=float, default=10); p.add_argument("--draws", type=int, default=40); a = p.parse_args()
    if a.test: test()
    for r in a.runs: print(json.dumps(measure(r, a.relay_wait, draws=a.draws)))
