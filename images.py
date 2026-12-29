"""usage: images.py   Draws images/ for the README from results/. Needs matplotlib."""
import glob, json, re, statistics as st
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle
INK, MUTED, GRID, ORANGE, BLUE, GREEN, PURPLE = "#1f2328", "#59636e", "#e4e7eb", "#ff6600", "#2a6fdb", "#1a7f5a", "#7b4fc9"
LAYERS = ["#2a6fdb", "#5b8fe6", "#8fb3f0", "#c3d6f8"]
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "axes.edgecolor": GRID, "font.size": 11})

def canvas(w, h):
    f = plt.figure(figsize=(w / 100, h / 100), dpi=100); a = f.add_axes([0, 0, 1, 1]); a.set_xlim(0, w); a.set_ylim(h, 0); a.axis("off"); return f, a
def box(a, x, y, w, h, fc, ec, lw=1.5, z=2): p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=9", fc=fc, ec=ec, lw=lw, zorder=z); a.add_patch(p); return p

def packet(a, x, y, layers, real=True):
    """a tx with that many layers of encryption around it"""
    for i in range(layers): s = 13 + 6 * (layers - i); a.add_patch(Rectangle((x - s / 2, y - s / 2), s, s, fc=LAYERS[4 - layers + i], ec="white", lw=1, zorder=8))
    a.add_patch(Rectangle((x - 6.5, y - 6.5), 13, 13, fc=ORANGE, ec="white", lw=1, zorder=9))

def journey():
    X = [85, 245, 385, 525, 665, 815, 935]; Y = 170
    name = ["your node", "relay 1", "relay 2", "relay 3", "relay 4", "Dandelion++", "everyone"]
    know = ["", "knows you,\nnot the tx", "knows\nneither", "knows\nneither", "knows the tx,\nnot you", "as today", "as today"]
    move, hold = 7, 6; per = move + hold; frames = 6 * per + 14; f, a = canvas(1000, 400)
    def draw(i):
        a.clear(); a.set_xlim(0, 1000); a.set_ylim(400, 0); a.axis("off")
        a.text(24, 34, "A transaction's way out", size=17, weight="bold"); a.text(24, 58, "Every relay removes one layer. No single node sees both you and the transaction.", size=11, color=MUTED)
        leg = min(i // per, 5); k = i - leg * per; done = i >= 6 * per; at = 6 if done else leg + (k >= move); moving = not done and k < move
        a.add_patch(FancyBboxPatch((180, 92), 552, 222, boxstyle="round,pad=0,rounding_size=12", fc="#f3f7fe", ec="#c9dafa", lw=1, zorder=0)); a.text(196, 113, "onion route: 4 Monero nodes, normal internet connections", size=10, color=BLUE)
        for j in range(6): a.plot([X[j], X[j + 1]], [Y, Y], color=GRID if j < 4 else "#d8dbe0", lw=3, zorder=1)
        for j, x in enumerate(X):
            here = j == at and not moving; col = ORANGE if j in (0,) else BLUE if j < 5 else GREEN
            a.add_patch(Circle((x, Y), 27, fc="white", ec=col, lw=4 if here else 2, zorder=3)); a.text(x, Y + 47, name[j], ha="center", size=10.5, weight="bold"); a.text(x, Y + 66, know[j], ha="center", va="top", size=9.5, color=MUTED)
            if 1 <= j <= 4:
                on = here and k >= move; box(a, x - 52, Y + 106, 104, 24, PURPLE if on else "white", PURPLE, 1.4)
                a.text(x, Y + 118.5, "HashWX ok" if on else "HashWX check", ha="center", va="center", size=8.8, color="white" if on else PURPLE, zorder=5)
        if done:
            for r in range(3): a.add_patch(Circle((X[6], Y), 30 + ((i * 3 + r * 14) % 42), fc="none", ec=ORANGE, lw=1.5, alpha=.5, zorder=2))
            packet(a, X[6], Y, 0)
        else:
            t = k / move if moving else 1; t = t * t * (3 - 2 * t); layers = max(0, 4 - leg) if moving else max(0, 4 - leg - (k >= move + 2)); packet(a, X[leg] + (X[leg + 1] - X[leg]) * t, Y, layers)
        a.text(24, 350, "Purple", size=10.5, color=PURPLE, weight="bold"); a.text(82, 350, "= a small puzzle (HashWX) your node solved for that relay. No valid answer, no relaying. Designed, not in the code yet.", size=10.5, color=INK)
        a.text(24, 376, "Each relay also waits a random time, 10 s on average, so that spies cannot match packets by the clock.", size=10.5, color=MUTED)
    FuncAnimation(f, draw, frames=frames).save("images/journey.gif", writer=PillowWriter(fps=9)); plt.close(f)

def hashwx():
    f, a = canvas(1000, 350); a.text(24, 34, "Where HashWX is used", size=17, weight="bold"); a.text(24, 58, "Relays cannot read what they pass on, so every packet has to cost its sender some work.", size=11, color=MUTED)
    col = [(24, "1  Your node solves", "4 puzzles per packet,\none for each relay", "about 0.5 s of work\non one CPU thread", ORANGE), (270, "2  Hides the answers", "each inside the layer that\nthe relay before opens", "a relay sees only the\nanswer for the next one", BLUE),
           (516, "3  Each relay checks", "its own puzzle first,\nbefore any decryption", "under 0.00001 s", PURPLE), (762, "4  Wrong or missing?", "the packet is dropped", "spam costs far more to\nsend than to reject", GREEN)]
    for i, (x, h, t, n, c) in enumerate(col):
        box(a, x, 86, 214, 178, "white", c, 2); a.text(x + 14, 114, h, size=11.5, weight="bold", color=c); a.text(x + 14, 136, t, size=10.5, va="top"); a.plot([x + 14, x + 200], [200, 200], color=GRID); a.text(x + 14, 212, n, size=10.5, va="top", color=MUTED)
        if i < 3: a.annotate("", (x + 243, 175), (x + 217, 175), arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.6))
    a.text(24, 296, "Status: designed, not in the code yet.", size=11, weight="bold", color=PURPLE); a.text(356, 296, "The simulations below ran without it and do not test spam.", size=11)
    a.text(24, 322, "Speeds from tevador's published HashWX figures for a Ryzen 3700X. Limits per connection are needed as well.", size=10, color=MUTED); f.savefig("images/hashwx.png"); plt.close(f)

def heartbeat():
    f, a = canvas(1000, 330); a.text(24, 34, "Your transaction replaces a decoy", size=17, weight="bold"); a.text(24, 58, "Your node sends one packet at a random moment in every 2 minutes, whether you have a transaction or not.", size=11, color=MUTED)
    at = [.62, .21, .83, .44, .70, .13]; x0, w = 170, 133
    for row, (y, lab) in enumerate(((120, "what happens"), (222, "what a spy sees"))):
        a.text(24, y + 26, lab, size=11, weight="bold", va="center")
        for i in range(6):
            a.add_patch(Rectangle((x0 + i * w, y), w - 5, 52, fc="#f6f8fa", ec=GRID)); x = x0 + i * w + 14 + at[i] * (w - 34); real = i == 3 and row == 0
            a.add_patch(Rectangle((x - 9, y + 17), 18, 18, fc=ORANGE if real else "#8c959f", ec="white", zorder=4))
            if row == 0: a.text(x0 + i * w + 4, y - 7, f"{2 * i}-{2 * i + 2} min", size=9, color=MUTED)
    a.annotate("your transaction", (x0 + 3 * w + 14 + .44 * (w - 34), 158), (x0 + 3 * w + 14 + .44 * (w - 34), 196), ha="center", size=10, color=ORANGE, weight="bold", arrowprops=dict(arrowstyle="-", color=ORANGE))
    a.text(24, 306, "The moment is picked before your node knows if a transaction is waiting. Same size, same timing, all encrypted.", size=10.5, color=MUTED); f.savefig("images/heartbeat.png"); plt.close(f)

def results():
    R = {k: [json.load(open(p)) for p in sorted(glob.glob(f"results/1000-nodes/{k}-seed*.json"))] for k in ("dpp", "onion")}; shares = ["14%", "35%", "49%"]
    f, a = plt.subplots(figsize=(10, 4.8), dpi=100); f.subplots_adjust(left=.07, right=.98, top=.76, bottom=.15)
    for j, (k, c, lab) in enumerate((("dpp", "#8c959f", "Dandelion++ (Monero today)"), ("onion", ORANGE, "Onion route, then Dandelion++"))):
        for i, s in enumerate(shares):
            v = [max(r[s]["dpp_rule"], r[s]["onion_rule"]) for r in R[k]]; m = st.mean(v); x = i + (j - .5) * .37
            a.bar(x, m, .34, color=c, label=lab if i == 0 else None, zorder=2); a.scatter([x + (q - (len(v) - 1) / 2) * .04 for q in range(len(v))], v, s=16, color=INK, zorder=3); a.text(x, max(v) + 1.2, f"{m:.1f}%", ha="center", weight="bold", size=12)
    a.set_xticks(range(3), [f"{s} of reachable nodes are spies" for s in shares]); a.set_ylim(0, 54); a.set_yticks(range(0, 51, 10), [f"{y}%" for y in range(0, 51, 10)]); a.grid(axis="y", color=GRID, zorder=0); a.tick_params(length=0, colors=MUTED); a.spines[["top", "right", "left"]].set_visible(False)
    f.text(.024, .935, "How often spies name the right sender", size=17, weight="bold"); f.text(.024, .88, "Lower is better. Real monerod, 1,000 nodes, 226 transactions per run. Spies only watch. Dot = one simulated network.", size=10.5, color=MUTED)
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
    f.text(.024, .94, "When spies also block transactions: how often they name the sender", size=16, weight="bold"); f.text(.024, .888, "Lower is better. 1,000 real nodes, 340 transactions per run. Same spies for all three. Dot = one network. Stuck behind a spy = named.", size=9.8, color=MUTED)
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
    f.text(.024, .92, "The price: how long until a transaction is public", size=16, weight="bold"); f.text(.024, .835, "Filled dot = typical, open dot = 95% are faster. In the attack runs each sender sends every 4 minutes, which makes the queue longer.", size=10, color=MUTED); f.savefig("images/waiting.png"); plt.close(f)

if __name__ == "__main__": results(); attack(); waiting(); hashwx(); heartbeat(); journey()
