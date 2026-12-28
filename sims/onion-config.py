"""usage: onion-config.py VERSION SEED OUT [gen.py options]     One network; only the relay method differs between versions.
VERSION: dpp = Dandelion++ as it is, fixed = own txs always start at the same peer, onion = 4 onion relays,
onion-drop = the same, and 14% of the nodes that accept connections drop the onion packets they should pass on
onion-spies:SHARE:d,f,b:UPGRADED = that share of the relays are spies that work together and drop on purpose (see SIM_ONION_ATTACK in the simulation patch),
and only a share UPGRADED of the other nodes, senders too, has the onion route"""
import os, random, subprocess, sys, yaml
version, seed, out = sys.argv[1:4]; version, *attack = version.split(":"); assert version in ("dpp", "fixed", "onion", "onion-drop", "onion-spies")
here = os.path.dirname(os.path.abspath(__file__))
opts = sys.argv[4:] or "--nodes 989 --users 50 --rate 0.1 --window 40 --reachable 0.1".split()
subprocess.run([sys.executable, here + "/code/gen.py", "stemmaster", out, "--short", "--fake-pow", "--fast-start", "--seed", str(12345 + int(seed)), *opts], check=True)
cfg = yaml.safe_load(open(out)); n = 0
for a in cfg["agents"].values():
    if "daemon" not in a: continue
    assert a["daemon"] == "monerod-stemmaster"; a["daemon"] = "monerod-onionsim"; n += 1
    if version == "dpp": a["daemon_env"] = a.get("daemon_env", {}) | {"SIM_NO_FIXED_PEER": "1"}
    if version.startswith("onion"): a["daemon_options"] = a.get("daemon_options", {}) | {"onion-stem": True}
if version == "onion-drop":
    # Which relays accept connections is only known when monerosim has made the network, and a relay that does not never gets an onion packet.
    # So an even share of all relays drops: 14% of those that matter.
    relays = [k for k in cfg["agents"] if k.startswith("relay")]
    for k in random.Random(int(seed)).sample(relays, round(.14 * len(relays))): cfg["agents"][k]["daemon_env"] = cfg["agents"][k].get("daemon_env", {}) | {"SIM_ONION_DROP": "1"}
if version == "onion-spies":
    share, rates, upgraded = float(attack[0]), attack[1], float(attack[2]); rng = random.Random(int(seed)); relays = [k for k in cfg["agents"] if k.startswith("relay")]
    spies = set(rng.sample(relays, round(share * len(relays))))
    for k in spies: cfg["agents"][k]["daemon_env"] = cfg["agents"][k].get("daemon_env", {}) | {"SIM_ONION_ATTACK": rates}
    rest = [k for k, a in cfg["agents"].items() if "daemon" in a and k not in spies]
    for k in rng.sample(rest, round((1 - upgraded) * len(rest))): cfg["agents"][k]["daemon_options"].pop("onion-stem")
yaml.safe_dump(cfg, open(out, "w"), sort_keys=False, width=1000); print(version, n, "daemons")
