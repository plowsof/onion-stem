"""usage: timing.py NETWORK.json SHARE DECOY EXIT     Spies only watch. How often do they name the sender, with a decoy every DECOY seconds and an average wait of EXIT at the last relay?"""
import os, sys; os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np, replay
src = open("replay-observer.py").read(); a, b = src.index("def rewire"), src.index("every_hop =")
share, decoy, wait = map(float, sys.argv[2:5]); name = os.path.basename(sys.argv[1])[:-5]; rng = np.random.default_rng([int(name), 77]); exec(src[a:b])
replay.DECOY, replay.EXIT = decoy, wait
net = replay.Net(sys.argv[1], 22, rng); spy = np.zeros(net.r, bool); spy[rng.choice(net.r, round(share * net.r), replace=False)] = True; rewire(net, spy, share)
res = replay.onion(net, net.matrix(net.peers), spy, rng, True, True, False, fixed=True, users=int(os.environ.get("USERS", 100)))
print(share, int(decoy), int(wait), name, "%.4f %.4f %.4f" % (res[0], res[1], res[3].mean()), flush=True)
