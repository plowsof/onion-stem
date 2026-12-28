"""usage: drop-big.py RUN...   Runs where some relays drop packets. Only txs sent early enough that all tries had time to end (nothing left out)."""
import sys; from pathlib import Path; from onion_privacy import *
if __name__ == "__main__":
    for r in sys.argv[1:]:
        s = Run(Path(r), 10, 10, 720, -1e9); end = max(x[0] for v in s.inn.values() for x in v)
        s.txs = [h for h, (n, t) in s.sent.items() if 720 <= t <= end - 1400 and h in s.first["ann"]]; late = sum(720 <= t <= end - 1400 for _, t in s.sent.values())
        d = sorted(s.first["ann"][h][0][0] - s.sent[h][1] for h in s.txs); fb = [h for h in s.txs if h not in s.exit_of]
        print(json.dumps({"run": Path(r).name, "txs": late, "public": len(s.txs), "median": round(pct(d, .5)), "p95": round(pct(d, .95)), "max": round(d[-1]), "plain_dpp_in_the_end": len(fb),
            "relays_dropping": len(s.drop & s.open), "open": len(s.open), "senders_with_dropping_first_hop": sum(s.entry.get(n) in s.drop for n in {s.sent[h][0] for h in s.txs}), "senders": len({s.sent[h][0] for h in s.txs})} | s.dropping()), flush=True)
