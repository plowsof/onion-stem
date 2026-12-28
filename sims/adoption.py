"""usage: adoption.py     How often is the first relay a spy, while only some honest nodes have the onion route? Spies all have it.
"switch" = leave a peer without it for one that has it (the prototype until 28 December 2026); "stay" = keep the peer, and use plain Dandelion++ if it lacks it.
A spy as first relay is counted as naming the sender, because it can drop everything until it gets the plain tx."""
import random
OUT, N = 12, 200000; rng = random.Random(1)
print("spies  upgraded  Dandelion++  switch  stay  stay: txs that use the onion")
for p in (.10, .14, .35, .49):
    for a in (.10, .25, .50, .75, 1.):
        sw = st = used = 0
        for _ in range(N):
            peers = [(True, True) if rng.random() < p else (False, rng.random() < a) for _ in range(OUT)]; first = peers[0]; st += first[0]; used += first[1]
            if not first[1]: first = rng.choice([x for x in peers if x[1]] or [first])
            sw += first[0]
        print(f"{100*p:3.0f}%  {100*a:5.0f}%  {100*p:9.1f}%  {100*sw/N:8.1f}%  {100*st/N:5.1f}%  {100*used/N:5.0f}%")
