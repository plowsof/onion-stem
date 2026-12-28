"""usage: heartbeat.py NETWORK.json SHARE BEAT(0/1) MIDDLE_WAIT     Spies only watch; one packet per node every 120 s on average.
BEAT 1: every node sends exactly one packet every 120 s, and a real tx takes the place of the next one. BEAT 0: random decoys plus the real tx.
MIDDLE_WAIT: average random wait at the middle relay, seconds"""
import os, sys; os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
share, beat, mid = float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]); code = open("replay.py").read()
def sub(a, b):
    global code; assert code.count(a) == 1, (code.count(a), a); code = code.replace(a, b)
sub("f = kernel(many, .05, 4)", "many = many + rng.exponential(MID, len(many)) if MID else many; f = kernel(many, .5 if MID else .05, 100 if MID else 4)")
sub("near(A1, tx - 4, tx)", "near(A1, tx - (100 if MID else 4), tx)")
sub("tx = tj + link(1)[0] + link(1)[0]", "tj = TJ[sent] if BEAT else tj; tx = tj + link(1)[0] + link(1)[0] + (rng.exponential(MID) if MID else 0)")
sub("    for s in senders:\n", "    for sent, s in enumerate(senders):\n")
# the real packets take the place of these nodes' own beats, so take those out of the background
sub("E, M, X = route(S)\n    te =", """E = M = X = None
    if BEAT:
        phase = rng.random(n) * DECOY; j = np.arange(int((window + 100) / DECOY) + 1); S = np.repeat(honest, len(j)); t0 = phase[S] + np.tile(j, len(honest)) * DECOY
        SND = np.repeat(rng.choice(honest, users), 10); lo = np.ceil((100 - phase[SND]) / DECOY); hi = np.floor((window + 99 - phase[SND]) / DECOY); J_ = np.floor(lo + rng.random(len(SND)) * (hi - lo + 1)); TJ = phase[SND] + J_ * DECOY
        gone = set(zip(SND.tolist(), J_.astype(int).tolist())); jj = np.tile(j, len(honest)); cand = np.isin(S, SND); keep = np.ones(len(S), bool)
        for i in np.flatnonzero(cand): keep[i] = (int(S[i]), int(jj[i])) not in gone
        S, t0 = S[keep], t0[keep]; k = len(S)
    E, M, X = route(S)
    te =""")
sub("senders = np.repeat(rng.choice(honest, users), 10) if users", "senders = SND if BEAT else np.repeat(rng.choice(honest, users), 10) if users")
import types; replay = types.ModuleType("replay"); replay.__dict__.update(BEAT=beat, MID=mid, __file__="replay.py"); exec(compile(code, "replay-changed", "exec"), replay.__dict__); replay.DECOY = 120
src = open("replay-observer.py").read(); name = os.path.basename(sys.argv[1])[:-5]; rng = np.random.default_rng([int(name), 77]); exec(src[src.index("def rewire"):src.index("every_hop =")])
net = replay.Net(sys.argv[1], 22, rng); spy = np.zeros(net.r, bool); spy[rng.choice(net.r, round(share * net.r), replace=False)] = True; rewire(net, spy, share)
res = replay.onion(net, net.matrix(net.peers), spy, rng, True, True, False, fixed=True, users=300)
print("heartbeat" if beat else "random decoys", "middle wait %g s" % mid, name, "named %.1f%% sure %.1f%%" % (100 * res[0], 100 * res[1]), flush=True)
