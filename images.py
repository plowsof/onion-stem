"""usage: images.py   Draws images/ for the README from results/. Needs matplotlib."""
import glob, json, math, re, statistics as st
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle
INK, MUTED, GRID, ORANGE, BLUE, GREEN, PURPLE = "#1f2328", "#59636e", "#e4e7eb", "#ff6600", "#2a6fdb", "#1a7f5a", "#7b4fc9"
LAYERS = ["#1d4fa3", "#2a6fdb", "#4d87e2", "#79a5eb", "#a5c3f3", "#cfdffa"]
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.edgecolor": GRID, "font.size": 11})

def canvas(w, h):
    f = plt.figure(figsize=(w / 100, h / 100), dpi=100); a = f.add_axes([0, 0, 1, 1]); a.set_xlim(0, w); a.set_ylim(h, 0); a.axis("off"); return f, a
def box(a, x, y, w, h, fc, ec, lw=1.5, z=2): p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=9", fc=fc, ec=ec, lw=lw, zorder=z); a.add_patch(p); return p

def packet(a, x, y, layers, real=True):
    """a tx with that many layers of encryption around it"""
    for i in range(layers): s = 13 + 5 * (layers - i); a.add_patch(Rectangle((x - s / 2, y - s / 2), s, s, fc=LAYERS[6 - layers + i], ec="white", lw=1, zorder=8))
    a.add_patch(Rectangle((x - 6.5, y - 6.5), 13, 13, fc=ORANGE, ec="white", lw=1, zorder=9))

def journey():
    X = [58 + 110.5 * j for j in range(9)]; Y = 170
    name = ["your node"] + [f"relay {j}" for j in range(1, 7)] + ["Dandelion++", "everyone"]
    know = ["", "knows you,\nnot the tx"] + ["knows\nneither"] * 4 + ["knows the tx,\nnot you", "as today", "as today"]
    pick = ["", "the peer\nyou keep", "by work", "by address", "by work", "by work", "by address"]
    move, hold = 6, 5; per = move + hold; frames = 8 * per + 14; f, a = canvas(1000, 420)
    def draw(i):
        a.clear(); a.set_xlim(0, 1000); a.set_ylim(420, 0); a.axis("off")
        a.text(24, 34, "A transaction's way out", size=17, weight="bold"); a.text(24, 58, "Every relay removes one layer. No single relay sees both you and the transaction.", size=11, color=MUTED)
        leg = min(i // per, 7); k = i - leg * per; done = i >= 8 * per; at = 8 if done else leg + (k >= move); moving = not done and k < move
        a.add_patch(FancyBboxPatch((113, 92), 664, 252, boxstyle="round,pad=0,rounding_size=12", fc="#f3f7fe", ec="#c9dafa", lw=1, zorder=0)); a.text(128, 113, "onion route: 6 Monero nodes, normal internet connections", size=10, color=BLUE)
        for j in range(8): a.plot([X[j], X[j + 1]], [Y, Y], color=GRID if j < 6 else "#d8dbe0", lw=3, zorder=1)
        for j, x in enumerate(X):
            here = j == at and not moving; col = ORANGE if j == 0 else BLUE if j < 7 else GREEN
            a.add_patch(Circle((x, Y), 27, fc="white", ec=col, lw=4 if here else 2, zorder=3)); a.text(x, Y + 47, name[j], ha="center", size=10.5, weight="bold"); a.text(x, Y + 64, know[j], ha="center", va="top", size=9.5, color=MUTED)
            if 1 <= j <= 6:
                by = GREEN if pick[j] == "by address" else ORANGE if pick[j] == "by work" else BLUE
                a.text(x, Y + 119, pick[j], ha="center", va="center", size=9.5, weight="bold", color=by, linespacing=1.0)
                on = here and k >= move; box(a, x - 43, Y + 138, 86, 24, PURPLE if on else "white", PURPLE, 1.4); a.text(x, Y + 150.5, "HashWX", ha="center", va="center", size=8.8, color="white" if on else PURPLE, zorder=5)
        if done:
            for r in range(3): a.add_patch(Circle((X[8], Y), 30 + ((i * 3 + r * 14) % 42), fc="none", ec=ORANGE, lw=1.5, alpha=.5, zorder=2))
            packet(a, X[8], Y, 0)
        else:
            t = k / move if moving else 1; t = t * t * (3 - 2 * t); layers = max(0, 6 - leg) if moving else max(0, 6 - leg - (k >= move + 2)); packet(a, X[leg] + (X[leg + 1] - X[leg]) * t, Y, layers)
        a.text(24, 372, "By work", size=10.5, color=ORANGE, weight="bold"); a.text(96, 372, "= more P2Pool mining, more chances.", size=10.5); a.text(386, 372, "By address", size=10.5, color=GREEN, weight="bold"); a.text(482, 372, "= every address range has the same chance. Spies need both.", size=10.5)
        a.text(24, 396, "HashWX", size=10.5, color=PURPLE, weight="bold"); a.text(96, 396, "= a small puzzle your node solved for that relay, checked when the relay is busy. Each relay also waits 3 to 10 s.", size=10.5)
    FuncAnimation(f, draw, frames=frames).save("images/journey.gif", writer=PillowWriter(fps=9)); plt.close(f)

def picks():
    """P2Pool mining -> tickets -> the wheel -> six hops. An example with 8 relays."""
    from matplotlib.patches import Wedge, Polygon
    names, tickets = "ABCDEFGH", [16, 9, 6, 4, 3, 2, 0, 0]; total = sum(tickets)
    route = [(7, "kept"), (0, "work"), (6, "address"), (2, "work"), (1, "work"), (4, "address")]
    mine, turn, first, spin, hold, end = 34, 12, 14, 15, 8, 26; f, a = canvas(1000, 560); WX, WY, WR = 745, 238, 118
    order = [(t, r) for r in range(8) for t in range(tickets[r])]; order.sort(key=lambda q: (q[0] + .5) / tickets[q[1]] + q[1] * .003)
    start = mine + turn; spins = start + first; frames = spins + 5 * (spin + hold) + end
    def draw(i):
        a.clear(); a.set_xlim(0, 1000); a.set_ylim(560, 0); a.axis("off")
        a.text(24, 34, "How P2Pool mining picks the hops", size=17, weight="bold")
        if i < start: hop, k, step = -1, 0, "1  Relays mine with their own P2Pool. Every 10 million hashes or so earn one ticket." if i < mine else "2  The tickets become slices of a wheel. More mining, bigger slice."
        elif i < spins: hop, k, step = 0, spin, "3  Hop 1 is no draw: it is the peer your node always keeps."
        else:
            q = min((i - spins) // (spin + hold), 4); hop = q + 1; k = i - spins - q * (spin + hold)
            step = {"work": f"3  Hop {hop + 1}: spin the work wheel. More tickets, more chances.", "address": f"3  Hop {hop + 1}: spin the address wheel. Mining does not count here."}[route[hop][1]]
            if i >= frames - end: step = "Your route. A spy needs a lot of mining and many addresses to get into all of it."
        a.text(24, 60, step, size=12, color=INK)
        landed = hop if k >= spin else hop - 1; used = {route[h][0]: h for h in range(landed + 1)}; now = len(order) if i >= mine else int(len(order) * i / (mine - 5)); got = [0] * 8
        for _, r in order[:now]: got[r] += 1
        a.text(24, 98, "relay", size=10, color=MUTED); a.text(76, 98, "its P2Pool", size=10, color=MUTED); a.text(176, 98, "tickets, at most 16 count, each lasts 24 hours", size=10, color=MUTED)
        for r in range(8):
            y = 122 + r * 33; a.add_patch(Circle((40, y), 12.5, fc=BLUE if r in used else "white", ec=BLUE, lw=1.8, zorder=3)); a.text(40, y + .5, names[r], ha="center", va="center", size=10.5, weight="bold", color="white" if r in used else INK, zorder=4)
            if tickets[r]:
                a.add_patch(Rectangle((76, y - 9), 78, 18, fc="#fff1e6", ec=ORANGE, lw=1)); w = 4 + r % 3
                for q in range(5): a.add_patch(Rectangle((82 + q * 14, y - 4), 9, 8, fc=ORANGE if i < mine and (i * 2 + r * 3) % 5 == q else "#ffc299", ec="none", zorder=3))
            else: a.text(76, y, "not mining", size=9.5, color=MUTED, va="center")
            for q in range(got[r]): a.add_patch(Rectangle((176 + q * 19, y - 7), 15, 14, fc=ORANGE, ec="white", lw=1, zorder=3))
            if r in used: a.text(490, y, f"hop {used[r] + 1}", size=10.5, weight="bold", color=BLUE, va="center")
        kind = "work" if hop < 1 else route[hop][1]
        if i >= mine:
            share = [t / total for t in tickets] if kind == "work" else [1 / 8] * 8; show = min(1, (i - mine + 1) / turn); edge = [sum(share[:r]) * 360 for r in range(9)]; rot = 0
            if hop >= 1:
                goal = route[hop][0]; stop = -(edge[goal] + share[goal] * 360 * (.35 + .3 * (hop % 2))); t = min(1, (k + 1) / spin); rot = stop - 360 * 3 * (1 - t) ** 3
            col = ("#ff8533", "#ffb380") if kind == "work" else ("#3f9c78", "#8cc7ae"); before = {route[h][0] for h in range(max(hop, 0))}
            for r in range(8):
                if share[r] == 0: continue
                p, q = -90 + rot + edge[r] * show, -90 + rot + edge[r + 1] * show; win = hop >= 1 and k >= spin and r == route[hop][0]
                a.add_patch(Wedge((WX, WY), WR + (8 if win else 0), p, q, fc="#e4e7eb" if r in before else BLUE if win else col[r % 2], ec="white", lw=2, zorder=5 if win else 3))
                m = math.radians((p + q) / 2); a.text(WX + 88 * math.cos(m), WY + 88 * math.sin(m), names[r], ha="center", va="center", size=12, weight="bold", color="white" if win else MUTED if r in before else INK, zorder=6)
            a.add_patch(Circle((WX, WY), 34, fc="white", ec="none", zorder=7)); a.text(WX, WY, kind if kind == "work" else "address", ha="center", va="center", size=10.5, weight="bold", color="#b34700" if kind == "work" else GREEN, zorder=8)
            a.add_patch(Polygon([(WX - 11, WY - WR - 24), (WX + 11, WY - WR - 24), (WX, WY - WR - 2)], fc=INK, zorder=9)); a.text(WX, WY + WR + 27, "grey = already in the route", ha="center", size=9.5, color=MUTED)
        a.text(24, 412, "Your route", size=11, weight="bold"); X = [172 + 142 * h for h in range(6)]; Y = 450
        a.add_patch(Circle((50, Y), 20, fc="white", ec=ORANGE, lw=2.5, zorder=3)); a.text(50, Y + 38, "you", ha="center", size=10, weight="bold")
        for h, (r, how) in enumerate(route):
            on = h <= landed; prev = 50 if h == 0 else X[h - 1]; a.plot([prev + 21, X[h] - 21], [Y, Y], color=BLUE if on else GRID, lw=3 if on else 2, zorder=1)
            a.add_patch(Circle((X[h], Y), 20, fc=BLUE if on else "white", ec=BLUE if on else "#c4cad1", lw=2, zorder=3)); a.text(X[h], Y + .5, names[r] if on else "?", ha="center", va="center", size=12, weight="bold", color="white" if on else MUTED, zorder=4)
            a.text(X[h], Y + 38, f"hop {h + 1}", ha="center", size=10, weight="bold"); a.text(X[h], Y + 54, {"kept": "the peer you keep", "work": "by mining", "address": "by address"}[how], ha="center", size=9.5, color={"kept": BLUE, "work": "#b34700", "address": GREEN}[how])
        a.text(24, 540, "Example with 8 relays. In the prototype no relay gets more than 5% of the work wheel, and it is only used from 100 tickets up.", size=9.8, color=MUTED)
    FuncAnimation(f, draw, frames=frames).save("images/picks.gif", writer=PillowWriter(fps=9)); plt.close(f)

def hashwx():
    f, a = canvas(1000, 350); a.text(24, 34, "Where HashWX is used", size=17, weight="bold"); a.text(24, 58, "Relays cannot read what they pass on, so every packet has to cost its sender some work.", size=11, color=MUTED)
    col = [(24, "1  Your node solves", "6 puzzles per packet,\none for each relay", "0.6 s of work on one\nlaptop core", ORANGE), (270, "2  Hides the answers", "each inside the layer that\nthe relay before opens", "a relay sees only the\nanswer for the next one", BLUE),
           (516, "3  Each relay checks", "its own puzzle first, but\nonly when it is busy", "0.000012 s, 8 times less\nthan opening a packet", PURPLE), (762, "4  Wrong or missing?", "the packet is dropped", "spam costs far more to\nsend than to reject", GREEN)]
    for i, (x, h, t, n, c) in enumerate(col):
        box(a, x, 86, 214, 178, "white", c, 2); a.text(x + 14, 114, h, size=11.5, weight="bold", color=c); a.text(x + 14, 136, t, size=10.5, va="top"); a.plot([x + 14, x + 200], [200, 200], color=GRID); a.text(x + 14, 212, n, size=10.5, va="top", color=MUTED)
        if i < 3: a.annotate("", (x + 243, 175), (x + 217, 175), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.6))
    a.text(24, 296, "Status: in the prototype.", size=11, weight="bold", color=PURPLE); a.text(246, 296, "The network simulations ran without it, and a spam attack has not been simulated.", size=11)
    a.text(24, 322, "HashWX is by tevador. Speeds measured on one laptop, not yet on a Raspberry Pi. Relays also limit packets per address.", size=10, color=MUTED); f.savefig("images/hashwx.png"); plt.close(f)

def heartbeat():
    f, a = canvas(1000, 354); a.text(24, 34, "Your transaction replaces a decoy", size=17, weight="bold"); a.text(24, 58, "Your node sends one packet at a random moment in every 2 minutes, whether you have a transaction or not.", size=11, color=MUTED)
    at = [.62, .21, .83, .44, .70, .13]; x0, w = 170, 133
    for row, (y, lab) in enumerate(((120, "what happens"), (222, "what a spy sees"))):
        a.text(24, y + 26, lab, size=11, weight="bold", va="center")
        for i in range(6):
            a.add_patch(Rectangle((x0 + i * w, y), w - 5, 52, fc="#f6f8fa", ec=GRID)); x = x0 + i * w + 14 + at[i] * (w - 34); real = i == 3 and row == 0
            a.add_patch(Rectangle((x - 9, y + 17), 18, 18, fc=ORANGE if real else "#8c959f", ec="white", zorder=4))
            if row == 0: a.text(x0 + i * w + 4, y - 7, f"{2 * i}-{2 * i + 2} min", size=9, color=MUTED)
    a.annotate("your transaction", (x0 + 3 * w + 14 + .44 * (w - 34), 158), (x0 + 3 * w + 14 + .44 * (w - 34), 196), ha="center", size=10, color=ORANGE, weight="bold", arrowprops=dict(arrowstyle="-", color=ORANGE))
    a.text(24, 306, "The moment is picked before your node knows if a transaction is waiting. Same size, same timing, all encrypted.", size=10.5, color=MUTED); a.text(24, 330, "After a transaction the node sends every 20 seconds for 5 minutes. It also does that at random times without one.", size=10.5, color=MUTED); f.savefig("images/heartbeat.png"); plt.close(f)

def results():
    R = {k: [json.load(open(p)) for p in sorted(glob.glob(f"results/1000-nodes/{k}-seed*.json"))] for k in ("dpp", "onion")}; shares = ["14%", "35%", "49%"]
    f, a = plt.subplots(figsize=(10, 4.8), dpi=100); f.subplots_adjust(left=.07, right=.98, top=.76, bottom=.15)
    for j, (k, c, lab) in enumerate((("dpp", "#8c959f", "Dandelion++ (Monero today)"), ("onion", ORANGE, "Onion route, then Dandelion++"))):
        for i, s in enumerate(shares):
            v = [max(r[s]["dpp_rule"], r[s]["onion_rule"]) for r in R[k]]; m = st.mean(v); x = i + (j - .5) * .37
            a.bar(x, m, .34, color=c, label=lab if i == 0 else None, zorder=2); a.scatter([x + (q - (len(v) - 1) / 2) * .04 for q in range(len(v))], v, s=16, color=INK, zorder=3); a.text(x, max(v) + 1.2, f"{m:.1f}%", ha="center", weight="bold", size=12)
    a.set_xticks(range(3), [f"{s} of reachable nodes are spies" for s in shares]); a.set_ylim(0, 54); a.set_yticks(range(0, 51, 10), [f"{y}%" for y in range(0, 51, 10)]); a.grid(axis="y", color=GRID, zorder=0); a.tick_params(length=0, colors=MUTED); a.spines[["top", "right", "left"]].set_visible(False)
    f.text(.024, .935, "How often spies name the right sender", size=17, weight="bold"); f.text(.024, .88, "Lower is better. Older version with 4 relays. 1,000 real nodes, 226 transactions per run. Spies only watch. Dot = one network.", size=10.5, color=MUTED)
    f.legend(loc="upper left", bbox_to_anchor=(.015, .865), ncol=2, frameon=False); f.savefig("images/results.png"); plt.close(f)

def attack():
    """Spies that drop packets on purpose. Txs sent 12 to 43 min into the run, and one still stuck behind a spy counts as named."""
    R = [json.loads(l) for p in glob.glob("results/attack/*.jsonl") for l in open(p)]; same = re.findall(r"(\w+)-seed\d with the \d+ spies of (\w+): .* named ([\d.]+)% \| sender at least once ([\d.]+)%", open("results/attack/same-spies.txt").read())
    def v(run, spies, key): return [r[key] for r in R if r["run"].startswith(run) and r["sent_until"] == 2600] if run == spies else [float(q[2 + (key == "once_worst")]) for q in same if q[:2] == (run, spies)]
    f, ax = plt.subplots(1, 2, figsize=(10, 5), dpi=100, sharey=True); f.subplots_adjust(left=.07, right=.98, top=.70, bottom=.12, wspace=.06)
    for a, key, title in ((ax[0], "named_worst", "One transaction"), (ax[1], "once_worst", "At least once in about 7 transactions")):
        for i, on in enumerate(("spies14", "spies35")):
            for j, (run, c, lab) in enumerate((("dpp", "#8c959f", "Dandelion++ (Monero today)"), ("fixed", BLUE, "Dandelion++ that keeps its first peer"), (on, ORANGE, "Onion route, under attack"))):
                q = v(run, on, key); assert len(q) == 2; m = st.mean(q); x = i + (j - 1) * .29
                a.bar(x, m, .26, color=c, zorder=2, label=lab if i == 0 and key == "named_worst" else None); a.scatter([x - .03, x + .03], q, s=16, color=INK, zorder=3); a.text(x, max(q) + 1.8, f"{m:.0f}%", ha="center", weight="bold", size=12)
        a.set_title(title, loc="left", size=12, weight="bold", color=INK); a.set_xticks(range(2), ["about 14% spies", "about 35% spies"]); a.set_ylim(0, 84); a.set_yticks(range(0, 81, 20), [f"{y}%" for y in range(0, 81, 20)]); a.grid(axis="y", color=GRID, zorder=0); a.tick_params(length=0, colors=MUTED); a.spines[["top", "right", "left"]].set_visible(False)
    f.text(.024, .94, "When spies also block transactions: how often they name the sender", size=16, weight="bold"); f.text(.024, .888, "Older version with 4 relays, 1,000 real nodes, 340 transactions per run. Same spies for all three. Dot = one network. Stuck = named.", size=9.8, color=MUTED)
    f.legend(loc="upper left", bbox_to_anchor=(.015, .87), ncol=3, frameon=False); f.savefig("images/attack.png"); plt.close(f)

def waiting():
    """The price of the attack: how long txs take, and how many never got out."""
    R = [json.loads(l) for p in glob.glob("results/attack/spies*.jsonl") for l in open(p)]; rows = [("Dandelion++ today", 1, 3, 0), ("Onion, spies only watch", 107, 203, 0)]
    for k, lab in (("spies14", "Onion, about 14% spies block"), ("spies35", "Onion, about 35% spies block")):
        q = [r for r in R if r["run"].startswith(k) and r["sent_until"] == 2600]; rows.append((lab, st.mean(r["wait_s"]["median"] for r in q), st.mean(r["wait_s"]["p95"] for r in q), 100 * sum(r["stuck"] for r in q) / sum(r["txs"] for r in q)))
    f, a = plt.subplots(figsize=(10, 3.6), dpi=100); f.subplots_adjust(left=.27, right=.97, top=.74, bottom=.13); d = lambda s: f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min"
    for i, (lab, m, p, stuck) in enumerate(rows):
        c = "#8c959f" if i == 0 else ORANGE; a.plot([m / 60, p / 60], [i, i], color=c, lw=3, zorder=2, solid_capstyle="round"); a.scatter([m / 60], [i], s=90, color=c, zorder=3); a.scatter([p / 60], [i], s=70, facecolor="white", edgecolor=c, lw=2, zorder=3)
        a.text(p / 60 + .7, i, f"{d(m)} typical, slowest 5% over {d(p)}" + (f"\n{stuck:.0f}% still not public at the end" if stuck >= .5 else ""), va="center", size=10)
    a.set_yticks(range(4), [r[0] for r in rows]); a.set_ylim(3.6, -.6); a.set_xlim(-.6, 60); a.set_xticks(range(0, 41, 10), [f"{x} min" for x in range(0, 41, 10)]); a.grid(axis="x", color=GRID, zorder=0); a.tick_params(length=0, colors=MUTED); a.tick_params(axis="y", colors=INK); a.spines[["top", "right", "left"]].set_visible(False)
    f.text(.024, .92, "The price: how long until a transaction is public", size=16, weight="bold"); f.text(.024, .835, "Older version with 4 relays. Filled dot = typical, open dot = 95% are faster. Under attack each sender sends every 4 minutes.", size=10, color=MUTED); f.savefig("images/waiting.png"); plt.close(f)

def hops():
    """How we got to the number of relays, against 49% spies. Models, relays picked by address."""
    named, wait = {}, {}
    for l in open("results/six-relays/hops.txt"):
        w = l.split()
        if w[1] == "5": named.setdefault(int(w[0]), []).append(float(w[w.index("named") + 1]))
    for m in re.finditer(r"0\.49 (\d) relays wait (\d+) beat 120 fast 0/0: named ([\d.]+) .* median (\d+) s", open("results/six-relays/delay.txt").read()): wait.setdefault((int(m[1]), int(m[2])), []).append((float(m[4]), float(m[3])))
    H = sorted(named); f = plt.figure(figsize=(10, 8.9), dpi=100); a, b, c = f.add_axes([.03, .535, .94, .28]), f.add_axes([.065, .115, .40, .27]), f.add_axes([.54, .115, .43, .27])
    def bars(a, v, d):
        a.bar(H, v, .72, color=[ORANGE if h == 6 else "#8c959f" for h in H], zorder=2); a.set_xticks(H); a.set_yticks([]); a.set_ylim(0, max(v) * 1.12); a.set_xlabel("relays on the route", color=MUTED)
        for h, y in zip(H, v): a.text(h, y + max(v) * .025, d(y), ha="center", size=10.5, weight="bold")
    bars(a, [st.mean(named[h]) for h in H], lambda y: f"{y:.0f}%" if y >= 9.95 else f"{y:.1f}%"); bars(c, [100 * .51 ** (h - 1) for h in H], lambda y: f"{y:.0f}%" if y >= .95 else "<1%")
    for r, col in ((4, "#6b7580"), (6, ORANGE)):
        p = [tuple(map(st.mean, zip(*wait[r, w]))) for w in (1, 2, 3, 5, 10)]; b.plot(*zip(*p), color=col, lw=2, marker="o", ms=8, mec="white", mew=1.5, zorder=3); b.text(p[-1][0] + 1, p[-1][1] + 1, f"{r} relays", size=11, weight="bold", ha="right" if r == 6 else "left")
    b.set_xlim(0, 62); b.set_ylim(0, 20); b.set_yticks(range(0, 21, 5), [f"{y}%" for y in range(0, 21, 5)]); b.set_xticks(range(0, 61, 20), [f"{x} s" for x in range(0, 61, 20)]); b.grid(axis="y", color=GRID, zorder=0); b.set_xlabel("typical time on the route", color=MUTED)
    for x in (a, b, c): x.tick_params(length=0, colors=MUTED); x.spines[["top", "right", "left"]].set_visible(False)
    t = lambda x, y, q, **k: f.text(x, y, q, **({"size": 10.2, "color": MUTED} | k)); head = dict(size=12.5, weight="bold", color=INK)
    t(.024, .955, "How we got to the number of relays", size=17, weight="bold", color=INK); t(.024, .925, "49% of all relays are spies. Simple models, not real nodes, with relays picked by address. Orange = 6 relays, the prototype now.")
    t(.024, .872, "1  More relays hide the sender better", **head); t(.024, .845, "Share of senders named by spies who only watch, 5 s wait at each relay. Lower is better. With 1 relay it is as bad as Dandelion++.")
    t(.024, .444, "2  Six short waits beat four long ones", **head); t(.024, .417, "Senders named. Less waiting and still better hidden.")
    t(.525, .444, "3  But a blocking spy needs only one place", **head); t(.525, .417, "Random routes without a spy, if the first relay is honest.")
    t(.024, .022, "So: 6 for now. 8 would hide more, but suffers more from blocking. A test of 6 against 8 is next.", size=10.6, color=INK); f.savefig("images/hops.png"); plt.close(f)

def big_test():
    """1,000 nodes, the same 49% spies for every version, who watch or also block. Line = 95% range."""
    R = {r["run"]: r for r in map(json.loads, open("results/six-relays/1000-nodes/scores.jsonl"))}
    rows = [("Dandelion++ (Monero today)", "dpp", "#8c959f"), ("6 relays, spies watch", "watch-addr6", ORANGE), ("8 relays, spies watch", "watch-addr8", ORANGE), ("6 relays, spies block", "block-addr6", BLUE), ("6 relays + tickets, spies block", "block-tick6", BLUE), ("8 relays, spies block", "block-addr8", BLUE)]
    f, ax = plt.subplots(1, 2, figsize=(10, 4.6), dpi=100, sharey=True); f.subplots_adjust(left=.265, right=.965, top=.72, bottom=.06, wspace=.12)
    for a, key, title in ((ax[0], "at worst", "Sender named, or stuck behind a spy"), (ax[1], "public", "Public within 10 minutes")):
        for i, (_, run, c) in enumerate(rows):
            m, lo, hi = R[run][key]; a.barh(i, m, .6, color=c, zorder=2); a.plot([lo, hi], [i, i], color=INK, lw=1.4, zorder=3); a.text(max(m, hi) + 2.5, i, f"{m:.0f}%", va="center", weight="bold", size=12)
        a.set_title(title, loc="left", size=12, weight="bold", color=INK); a.set_xlim(0, 118 if key == "public" else 75); a.set_xticks([]); a.set_yticks(range(6), [r[0] for r in rows]); a.set_ylim(5.6, -.6); a.tick_params(length=0, colors=INK); a.spines[["top", "right", "bottom"]].set_visible(False)
    f.text(.024, .93, "Against 49% spies", size=17, weight="bold"); f.text(.024, .862, "1,000 real nodes, 98 transactions per version, the same network and spies for all. One network. Black line = 95% range.", size=10, color=MUTED); f.savefig("images/big-test.png"); plt.close(f)

if __name__ == "__main__": big_test(); results(); attack(); waiting(); hashwx(); heartbeat(); journey(); picks(); hops()
