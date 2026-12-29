"""usage: stem6-config.py OUT [--seed 1] [--spies .35] [--mining .35] [--miners .4] [--takeover 0] [--rates 1,1,1] [--set 1,20,20] -- [gen.py options]
Six relays with tickets. Honest relays: 40% mine, each with its own luck, at most 16 tickets count.
--spies     share of the nodes that accept connections, all spies accept them
--mining    share of all counted tickets that the spies hold together
--takeover  this many of the honest relays with most tickets become spies too, with their tickets
--rates     what spies drop on purpose (SIM_ONION_ATTACK), empty: they only watch
--exact     --spies and --mining are shares of the relays that accept connections, not of a rough count
--hops N    uses the program monerod-onionsimN; --dpp: plain Dandelion++ with the same spies; --first, --stop: minutes
--set       puzzle, min_relays, min_camp, min_tickets (SIM_ONION_SET)"""
import argparse, math, os, random, subprocess, sys, yaml
p = argparse.ArgumentParser(); p.add_argument("out")
for n, t, d in (("seed", int, 1), ("spies", float, 0), ("mining", float, 0), ("miners", float, .4), ("takeover", int, 0), ("rates", str, ""), ("set", str, "1,20,20,100")): p.add_argument("--" + n, type=t, default=d)
cut = sys.argv.index("--") if "--" in sys.argv else len(sys.argv); p.add_argument("--exact", action="store_true"); p.add_argument("--hops", default=""); p.add_argument("--dpp", action="store_true"); p.add_argument("--first", type=int, default=0); p.add_argument("--stop", type=int, default=0); a, opts = p.parse_args(sys.argv[1:cut]), sys.argv[cut + 1:]
here = os.path.dirname(os.path.abspath(__file__)); rng = random.Random(a.seed)
subprocess.run([sys.executable, here + "/code/gen.py", "stemmaster", a.out, "--short", "--fake-pow", "--fast-start", "--seed", str(12345 + a.seed), *opts], check=True)
cfg = yaml.safe_load(open(a.out)); A = cfg["agents"]; nodes = [k for k, d in A.items() if "daemon" in d]; relays = [k for k in nodes if k.startswith("relay")]
reach = cfg["general"]["reachable_fraction"]; accept = 11 + reach * (len(nodes) - 11)      # miners and seeds always accept
spies = rng.sample(relays, round(a.spies * accept) if not a.exact else round(a.spies * accept / (1 - a.spies * (1 - reach)))); honest = [k for k in nodes if k not in spies]
seen = (11 + reach * (len(nodes) - 11 - len(spies))) / len(honest) if a.exact else 1        # share of the honest nodes that others can use
def poisson(m):
    n, x = 0, rng.expovariate(1)
    while x < m: n += 1; x += rng.expovariate(1)
    return n
T = {k: min(16, poisson(rng.lognormvariate(math.log(8), 1.3))) if rng.random() < a.miners else 0 for k in honest}
want = round(a.mining / (1 - a.mining) * sum(T.values()) * seen); T |= {k: 0 for k in spies}
for i in range(min(want, 16 * len(spies))): T[spies[i % len(spies)]] += 1
taken = sorted((k for k in relays if k not in spies), key=lambda k: -T[k])[:a.takeover]
for k in nodes:
    d = A[k]; d["daemon"] = "monerod-onionsim" + a.hops; d["daemon_options"] = d.get("daemon_options", {}) | ({} if a.dpp else {"onion-stem": True})
    d["daemon_env"] = d.get("daemon_env", {}) | {"SIM_TICKETS": str(T[k]), "SIM_ONION_SET": a.set}
    if k in spies or k in taken:
        d["daemon_options"]["hide-my-port"] = False; d["daemon_env"]["SIM_ONION_ATTACK"] = a.rates or "0,0,0"
if a.dpp:
    for k in nodes: A[k]["daemon_env"]["SIM_NO_FIXED_PEER"] = "1"
if a.first:                                                     # txs start this many minutes into the run, when camps exist
    for k in A:
        if "activity_start_time" in A[k]: A[k]["activity_start_time"] += a.first * 60 - 900
if a.stop: cfg["general"]["stop_time"] = f"{a.stop}m"
yaml.safe_dump(cfg, open(a.out, "w"), sort_keys=False, width=1000)
s = sum(T[k] for k in spies + taken); print(f"{len(nodes)} nodes, about {accept:.0f} accept connections, {len(spies)} spies + {len(taken)} taken over, spies hold {100 * s / max(1, s + seen * (sum(T.values()) - s)):.0f}% of the tickets of reachable relays")
