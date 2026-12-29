"""usage: sender-score.py RUN SHARE DRAWS   How many senders are named at least once, and per tx. Runs with dropping spies use exactly those spies.
"handed": only the peer that gave a spy the tx in the private phase, or a named onion sender. "any": also the first public announcement."""
import sys; from pathlib import Path; from onion_privacy import *
def handed(s, h, spies, memo):
    who = s.sent[h][0]; first = next((p for _, n, p in s.first["stem"].get(h, ()) if n in spies and p not in spies), None)
    return first == who or s.guess(h, spies, memo)[1]
if __name__ == "__main__":
    s = Run(Path(sys.argv[1]), 10, 10, 720, -1e9); rng = random.Random(4); pool = sorted(n for n in s.open if "relay" in n); end = max(t for _, t in s.sent.values())
    late = [h for h, (n, t) in s.sent.items() if t >= 720 and h in s.first["ann"]]; tot = [0] * 6; per = defaultdict(int)
    for h in late: per[s.sent[h][0]] += 1
    for _ in range(1 if s.drop else int(sys.argv[3])):
        spies = s.drop & s.open if s.drop else set(rng.sample(pool, round(float(sys.argv[2]) * len(s.open)))); memo = {}; who = defaultdict(lambda: [False, False])
        for h in late:
            n = s.sent[h][0]
            if n in spies: continue
            a = handed(s, h, spies, memo); b = any(s.guess(h, spies, memo)[:2]) or a; tot[0] += 1; tot[1] += a; tot[2] += b; who[n][0] |= a; who[n][1] |= b
        tot[3] += len(who); tot[4] += sum(x[0] for x in who.values()); tot[5] += sum(x[1] for x in who.values())
    print(Path(sys.argv[1]).name, f"spies {len(spies)}/{len(s.open)} txs {len(late)} per sender {sum(per.values())/len(per):.1f} | per tx: handed {100*tot[1]/tot[0]:.1f}% any {100*tot[2]/tot[0]:.1f}% | sender at least once: handed {100*tot[4]/tot[3]:.1f}% any {100*tot[5]/tot[3]:.1f}%", flush=True)
