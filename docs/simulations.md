# The simulations

In the order we ran them, from 26 to 28 December 2026. "Named" is the share of transactions where spies name the right sender. Lower is better. *p* is the share of spies.

Three kinds of test, from rough to realistic:

- **Model:** a small program with simplified rules.
- **Replay:** the same, on the connections and delays of 8 recorded networks of 1,000 `monerod` nodes from [txrelay-v2-sim](https://github.com/plowsof/txrelay-v2-sim).
- **Real nodes:** actual `monerod` with the prototype.

## Overview

| | Kind | Question | Answer |
|---|---|---|---|
| 1 | Model | Can an onion route help at all? | Yes, but only with decoys |
| 2 | Replay | Does that hold on realistic networks? | Yes: 49.0% to 29.5% at 49% spies. Almost nothing against spies that drop packets |
| 3 | Model | Which changes help most? | More honest relays. More tries do not help |
| 4 | Replay | What if spies flood the network with fake relays? | Worse than Dandelion++, unless the first hop stays the same |
| 5 | Replay | Is sending in groups better than an onion? | On paper yes, but it needs much more, and members must stay online |
| 6 | Replay | What about spies as an observatory sees them? | 14% to 6-11% if few of your peers are spies |
| 7 | Model | Can spies win by dropping packets? | **Yes. This broke the first version** |
| 8 | Model | Can test packets fix that? | Partly, and not with very many spies |
| 9 | Model | Do more decoys or longer waits help? | A random wait at every relay helps most |
| 10 | Model | 3, 4 or 5 relays? | 4: half as many senders named as with 3 |
| 11 | Real, 10 nodes | Does the code work? | Yes, every transaction on the first try |
| 12 | Real, 51 nodes | Does it work in the simulator? | Yes. Too small for good numbers |
| 13 | **Real, 1,000 nodes** | **Does it hide senders?** | **Yes: 44.1% to 9.6% at 49% spies** |
| 14 | **Real, 1,000 nodes** | **What if 14% of relays drop packets?** | **Nothing is lost, but the waits are too long** |
| 15 | Model | What if only some nodes have upgraded? | **The first relay was a spy far too often. Rule changed** |
| 16 | Model | Can spies push you off an honest first relay? | **Yes, easily. Rule changed** |

Tests 1 to 9 used the first version, with 3 relays. Tests 7 to 10 led to the current one, with 4 relays, random waits and one packet per 2-minute window. [Proposal, section 6](proposal.md#6-analysis) has the full tables for 1 to 6.

## 1. Can an onion route help at all?

[`model.py`](../sims/model.py). With 10% spies, matching times alone still named 6.9% of senders without decoys, and 0.4% with decoys from 14,000 nodes. So decoys became part of the design.

## 2. Realistic networks

[`replay.py`](../sims/replay.py), [results](../results/replay-out). 97% of nodes cannot accept connections, as on the real network.

| Spies | 10% | 20% | 36% | 49% |
|---|---:|---:|---:|---:|
| Dandelion++ | 10.2% | 20.1% | 36.6% | 49.0% |
| Onion, spies watch | 1.6% | 6.0% | 17.2% | 29.5% |
| Onion, spies drop packets | 2.0% | 8.2% | 27.6% | 47.9% |

The last row turned out to be too good. See test 7.

## 3. Which changes help most?

[`tweaks.py`](../sims/tweaks.py). At 49% spies, ten tries instead of three changed nothing. If only 15% of the later relays were spies, 10.4% would be named instead of 30.0%. We do not count on that, because fake relays are cheap.

## 4. A flood of fake relays

[`replay-fixed.py`](../sims/replay-fixed.py), [results](../results/replay-fixed-out). 49% of first hops are spies, and 95% of all later relays are fake.

| | One transaction, spies drop | At least once in ten |
|---|---:|---:|
| Dandelion++ | 49.0% | 99% |
| Onion, new first hop every time | 90.4% | 100% |
| Onion, same first hop | 47.2% | 48% |

So a node now keeps its first hop. **Over ten transactions most of the gain comes from that, not from the onion:** Dandelion++ with a kept first hop gets 49% too.

## 5. Group sending

[`group.py`](../sims/group.py), [`group-check.py`](../sims/group-check.py), [results](../results/group-out/summary.txt). In a group of 20 every member sends noise, and the transaction appears without showing who added it (a DC-net). At 49% spies: 10.8% named if spies watch, 15.6% with proofs and 3 hosts, 76.2% if spies can ruin rounds and the sender falls back to Dandelion++. It needs a proof on every message and members who are always online, so we did not build it.

## 6. The network as an observatory sees it

[`replay-observer.py`](../sims/replay-observer.py), [results](../results/observer-out). Spies can be a smaller share of your own peers than of all reachable nodes.

| Spies among peers / all reachable | Dandelion++ | Kept first hop + onion: watch, drop |
|---|---:|---:|
| 14% / 35% | 14.3% | 5.9%, 6.4% |
| 14% / 46% | 14.5% | 7.9%, 10.5% |
| 35% / 35% | 35.1% | 16.4%, 15.1% |
| 46% / 46% | 46.0% | 28.4%, 25.7% |

The "drop" numbers are too good here as well.

## 7. Spies that drop packets on purpose

[`dropping.py`](../sims/dropping.py), [results](../results/dropping.csv). A spy that is your first hop can drop every packet it cannot follow, until your node gives up and hands it the plain transaction. **Then the first version was no better than Dandelion++ with a kept first hop** (14.1% at 14% spies). Trying other first hops after a failure made it worse over ten transactions: 39.5%.

## 8. Finding first hops that drop packets

[`dropping-tests.py`](../sims/dropping-tests.py), [results](../results/dropping-tests.csv), [`dropping-fix.py`](../sims/dropping-fix.py), [`badcase.py`](../sims/badcase.py), [`automatic.py`](../sims/automatic.py). Decoys double as test packets, and a first hop that loses many more than the others is replaced.

- 14% spies among peers, 46% among relays: 14% named became about 9%.
- 35% and 35%: 35% became 23%, but over ten transactions it rose from 36% to about 50%.
- 46% and 46%: no help. Spies can make honest first hops look bad.
- Any automatic last resort lets a dropping first hop win in the end. This is still open.

## 9. More decoys or longer waits?

[`timing.py`](../sims/timing.py), [results](../results/timing.txt), [`heartbeat.py`](../sims/heartbeat.py), [results](../results/heartbeat.txt). 49% spies that watch, 3 relays.

| | Named |
|---|---:|
| Random decoys, wait only at the last relay | 30% |
| One packet per 2-minute window, wait only at the last relay | 27% |
| One packet per window, 10 s average wait at the middle relay too | 19% |

## 10. How many relays?

[`relays.py`](../sims/relays.py), [results](../results/relays.txt). Spies that watch, 10 s average wait at every relay.

| Spies | 3 relays | **4 relays** | 5 relays |
|---|---:|---:|---:|
| 14% | 1.5% | **0.6%** | 0.1% |
| 35% | 8.5% | **4.9%** | 1.6% |
| 49% | 19.1% | **9.8%** | 5.9% |

Five would hide more, but every relay adds waiting, traffic and a chance to lose the packet.

## 11. Ten real nodes

[`small-net.sh`](../sims/small-net.sh). `monerod` nodes on one computer, each with its own address. First version: 15 of 15 transactions arrived on the first try. Current version: 5 of 5, and 120 of 120 test packets were confirmed. With the new rules of tests 15 and 16: 3 of 3 on the first try. The unit tests check that a transaction does not change when packets are sent, and that a dropping first hop is replaced.

## 12. First runs in the simulator

51 nodes in [Shadow](https://shadow.github.io/) with [monerosim](https://github.com/Fountain5405/monerosim). At 49% spies, 18.5% named with the first version (66 transactions) and 17.6% with the current one (71 transactions). Only 12 wallets sent, so these are rough. The purpose was to check the code and the scoring before renting a server.

## 13. 1,000 nodes, spies that watch

[`onion-config.py`](../sims/onion-config.py) makes the networks (it needs `gen.py` from txrelay-v2-sim and the [simulation patch](../patches/simulation-only.patch)), [`onion_privacy.py`](../sims/onion_privacy.py) scores them, [results](../results/1000-nodes). 110 nodes accept connections, 50 wallets send, 226 transactions per run are scored. Spies share all they see and always name their best guess.

| Spies | Dandelion++ (3 networks) | Onion (4 networks) | Right and over 90% sure |
|---|---:|---:|---:|
| 14% | 12.1% | **0.4%** | 0.0% |
| 35% | 30.9% | **3.9%** | 0.9% |
| 49% | 44.1% | **9.6%** | 4.4% |

Test 10 predicted 0.6%, 4.9% and 9.8%, so the model and the real code agree. The typical wait was 1 min 47 s, and 95% were public within 3 min 23 s.

## 14. 1,000 nodes, 14% of relays drop packets

Same networks 1 to 3. The droppers swallow every packet they should pass on, and pool what they see. [Results](../results/1000-nodes/drop-complete.jsonl), scored with [`drop-complete.py`](../sims/drop-complete.py). It only counts transactions that had time for all four tries. Leaving out the slow ones, as `onion_privacy.py` does near the end of a run, would hide the worst cases.

| | Network 1 | Network 2 | Network 3 |
|---|---:|---:|---:|
| Transactions, all became public | 118 | 118 | 118 |
| Typical wait | 254 s | 183 s | 180 s |
| Longest wait | 1328 s | 1173 s | 1410 s |
| Fell back to plain Dandelion++ | 13 | 9 | 13 |
| Named by the droppers | 5.9% | 4.2% | 6.8% |

That is below Dandelion++ with as many watching spies (12.1%), but the waits are not acceptable. Runs of an hour are too short to see dropping first hops being replaced.

## 15. Only some nodes have upgraded

[`adoption.py`](../sims/adoption.py), [results](../results/adoption.txt). How often is the first relay a spy, if all spies have upgraded but only some honest nodes? The prototype used to leave a first peer without the onion route for one that has it.

| Spies | Honest nodes upgraded | Dandelion++ | Old rule | New rule |
|---:|---:|---:|---:|---:|
| 14% | 10% | 14% | 59% | **14%** |
| 14% | 50% | 14% | 24% | **14%** |
| 49% | 10% | 49% | 91% | **49%** |
| 49% | 50% | 49% | 66% | **49%** |

So the old rule could have made early users **easier** to find than plain Dandelion++. Now a node keeps its first peer, and uses plain Dandelion++ if that peer has no onion route. This only covers the first relay. A full test with real nodes is still to do. Tests 13 and 14 ran before this change, with all nodes upgraded, where the two rules do the same.

## 16. When to replace the first relay

[`replacement.py`](../sims/replacement.py), [results](../results/replacement.txt). A first relay that drops packets must go. But spies can drop packets of an **honest** first relay, so that the node leaves it, maybe for a spy. For every rule the spies use the worst mix we could find of dropping as first relay, dropping only the packets of one honest first relay, and dropping everything later in the route.

| Spies | Rule | Named, one transaction | Named at least once in ten | Honest first relay lost per week |
|---:|---|---:|---:|---:|
| 14% | Dandelion++ today | 14.0% | 78% | - |
| 14% | Onion, old rule | 1.4% | 9% | 0.3% |
| 14% | **Onion, new rule** | **2.4%** | **11%** | **0.0%** |
| 35% | Dandelion++ today | 35.0% | 99% | - |
| 35% | Onion, old rule | 35.1% | 65% | 69% |
| 35% | **Onion, new rule** | **35.2%** | **39%** | **0.2%** |
| 49% | Dandelion++ today | 49.0% | 100% | - |
| 49% | Onion, old rule | 50.3% | 94% | 99% |
| 49% | **Onion, new rule** | **50.3%** | **63%** | **1.7%** |

- **The old rule let spies push nearly every node off an honest first relay** at 35% and 49%.
- **At 35% and more, spies that drop everything cancel the gain for a single transaction.** It is then about as good as Dandelion++, up to 1.3 points worse. The onion only helps there against spies that watch.
- **Over ten transactions it stays clearly better than Dandelion++ today,** because the first relay is kept.
- **Dandelion++ that simply keeps its first peer is as good or better over ten transactions** at 35% (35%) and 49% (49%). So that small change is worth having on its own ([patch](../patches/fixed-first-peer.patch)).

This is a model. It uses one transaction per week, and takes some rates from test 13. Smart droppers have not run against real nodes yet. Tests 13 and 14 used the old rule, but they were too short for any replacement.

## Limits of all of them

- One transaction at a time. Nothing here follows a sender over weeks.
- 110 reachable nodes, where the real network has thousands. 89% of nodes are unreachable in tests 13 and 14, against about 97% in reality.
- The spies are ours. Better ones may exist.
- No spam, no fake keys, no network where only some nodes have upgraded.
