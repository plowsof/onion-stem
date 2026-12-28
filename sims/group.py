"""usage: group.py NETWORK.json > out.csv      Group sending in front of Dandelion++, 97% unreachable nodes.

A group shares noise in pairs, so a round shows the tx but not who sent it. Hosts are reachable nodes that pass the messages on.
Spies know every group, who is online, and read each tx as soon as it is in a round, also when they ruin that round.
Attacks:
  watch      do nothing
  jam        ruin the round with one spy member at a time. blame = the jammer is found and removed, and the round is repeated.
             Without blame the sender falls back to Dandelion++ after 3 rounds, and the spies know which group to look in
  push out   as jam with blame. If all hosts are spies, they also claim that honest members are offline, one per round, until the
             group stops (LIMIT of its members gone). A tx that no longer returns came from the member who was just pushed out
  proofs     as push out, but bad messages are refused at once and the others fill in for a missing member, so spy members cannot
             ruin a round and nothing is repeated for them
"slow" and "fast" = how quickly honest members leave by themselves (0.1% or 1% during one repeat)
Columns: network, group size, spies among members, spies among hosts, attack, hosts, users, sender named, over 90% sure, median possible senders,
rounds needed, stuck or on Dandelion++"""
import os, sys
import numpy as np
from replay import Net, stem_evidence, Q
ONLINE, LIMIT = .9, .2           # honest members online, share of a group that may be pushed out
name = os.path.basename(sys.argv[1])[:-5]; USERS = int(os.environ.get("USERS", 1500))
rng = np.random.default_rng([int(name), 7]); net = Net(sys.argv[1], 22, rng); A = net.matrix(net.peers)
spy = np.zeros(net.r, bool); spy[rng.choice(net.r, round(.49 * net.r), replace=False)] = True
ok = np.ones(net.n, bool); ok[:net.r] = ~spy; honest = np.flatnonzero(ok); caught, _, fluff = stem_evidence(A, net.r, spy)

def dandelion(s, C):
    """The spies already know that s is one of C. Chance they pick s after plain Dandelion++, and the number of possible senders."""
    v = s; first = True
    while True:
        w = rng.choice(net.peers[v])
        if spy[w]:
            if v >= net.r: return 1., 1.
            L = caught[C, v]; break
        v = w
        if rng.random() < Q: L = fluff[C, v]; break
    q = L / L.sum(); return (q[C == s][0] >= q.max() * (1 - 1e-9)) / (q >= q.max() * (1 - 1e-9)).sum(), q.max()

def one(k, q, h, attack, hosts, leave):
    others = rng.binomial(k - 1, q); mates = rng.binomial(k - 1 - others, ONLINE); C = rng.choice(honest, mates + 1, replace=False); s = C[0]
    if attack == "watch" : return 1 / len(C), 1 / len(C), len(C), 1, 0
    if attack == "jam, no blame":
        if not others: return 1 / len(C), 1 / len(C), len(C), 1, 0
        g, sure = dandelion(s, C); return g, sure, 1 / sure, 4, 1
    if attack == "proofs": others = 0
    bad_hosts = attack in ("push out", "proofs") and rng.random() < h ** hosts; gone = 0; rounds = 1; live = list(C); here = True; out = 0
    while others or (bad_hosts and gone + 1 <= LIMIT * k and len(live) > 1):      # this round is ruined
        rounds += 1; leaving = []
        if bad_hosts and gone + 1 <= LIMIT * k and len(live) > 1: leaving = [live[rng.integers(len(live))]]; gone += 1
        else: others -= 1                                              # a spy member is spent
        leaving += [x for x in live if x not in leaving and rng.random() < leave]
        if s in leaving: return 1 / len(leaving), 1 / len(leaving), len(leaving), rounds, 1
        live = [x for x in live if x not in leaving]
    return 1 / len(live), 1 / len(live), len(live), rounds, 0

CASES = [("watch", 1, 0), ("jam, no blame", 1, 0)] + [(a, h, l) for a, h in (("jam, blame", 1), ("push out", 1), ("push out", 3), ("push out", 5)) for l in (.001, .01)] + [("proofs", h, 0) for h in (1, 3, 5)]
for q, h in ((.1, .1), (.2, .2), (.2, .49), (.49, .49), (.75, .49), (.95, .49), (.95, .95)):
    for k in (10, 20, 50):
        for attack, hosts, leave in CASES:
            x = np.array([one(k, q, h, attack, hosts, leave) for _ in range(USERS)])
            print(name, k, q, h, attack.replace(",", "") + {.001: " slow", .01: " fast"}.get(leave, ""), hosts, USERS, *("%.4f" % v for v in (100 * x[:, 0].mean(), 100 * (x[:, 0] * (x[:, 1] > .9)).mean(), np.median(x[:, 2]), x[:, 3].mean(), 100 * x[:, 4].mean())), sep=",", flush=True)
# spies who know that 10 txs have one sender: keep only members who were online every time
for q in (.2, .49):
    for k in (10, 20, 50):
        for up in (1., .9, .5):
            for m in (2, 10):
                left = 1 + rng.binomial(rng.binomial(k - 1, 1 - q, USERS * 10), up ** m)
                print(name, k, q, "", "linked", m, up, "%.4f" % (100 / left).mean(), "%.4f" % (100 * (left == 1).mean()), np.median(left), "", "", sep=",", flush=True)
