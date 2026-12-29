# The six-relay version

This is newer than the [proposal](proposal.md), which still describes four relays. Work in progress.

## What is new

- **Six relays** instead of four. Each waits 3 to 10 seconds, less when it is busy.
- **Picked by address.** By default, all hops after the first are picked evenly by address range, so nobody has to mine.
- **Tickets, only with `--onion-tickets`.** A miner merge mines for any relay with an own P2Pool. The ticket names the relay's address. A ticket is about 10 million hashes, at most 16 count, and each lasts 24 hours. The proof format is based on sech1's zero-fee transaction design; sech1 has not reviewed it. P2Pool is not changed.
- **Two wheels, only with tickets.** Hop 1 is the peer you keep. Hops 2, 4 and 5 are picked by tickets, hops 3 and 6 evenly by address range. A spy then needs both mining power and many addresses. Below 100 tickets, all hops go by address.
- **Short tests.** Own peer, one relay, own peer. Each shows whether that relay passes packets on, and it cannot tell that it is a test. The results are kept over a restart and when relays change their keys.
- **Trusted camp.** Relays that passed short tests between the same own peers form a camp, and transactions only use that camp. It must let clearly more address ranges pass than it refuses, because spies that only work with each other form a camp too.
- **Miners choose.** `--onion-mine-for <IP:port>`, repeated, gives an order. Each relay is used until it has 16 tickets. Then random relays from the trusted camp.
- **Tickets leave through an onion route** in place of a decoy, and a node never shows its own ticket before another node does.
- **Daily keys**, kept over a restart.
- **HashWX puzzles** in every packet, one per relay. A relay only checks them when it is busy. Making a packet took 0.6 s of one laptop core, checking it 12 µs.
- **A first hop that drops packets** is replaced once there is a camp. Own transactions that get lost count too.

## Results so far

**1,000 nodes, 96 of 196 open relays are spies (49%).** [All numbers](../results/six-relays/1000-nodes/README.md), [scripts](../sims/six-relays/1000-nodes)

| Version | Spies | Public within 10 min | Named | Named, or stuck behind a spy | Typical wait |
|---|---|---:|---:|---:|---:|
| Dandelion++ | watch | 100% | 41% | 41% | 1 s |
| 6 relays | watch | 100% | 3% | 3% | 68 s |
| 8 relays | watch | 100% | 2% | 2% | 68 s |
| 6 relays | block | **51%** | 5% | 33% | 84 s |
| 6 relays + tickets | block | **54%** | 4% | 41% | 91 s |
| 8 relays | block | **9%** | 0% | 42% | 287 s |

Of the transactions sent at least 20 minutes before the end, 86% became public with 6 relays under blocking, 95% with tickets and 68% with 8 relays. Some of them went out by plain Dandelion++ after the onion route gave up.

98 transactions per version, one network, nodes 30 minutes old when the first is sent. Tickets are assigned instead of mined, and puzzles are off.

The numbers above are from before the short tests.

**Short tests against the old version**, 56 nodes, blocking spies, two networks each ([all numbers](../results/six-relays/short-tests/README.md)):

| Spies | | Before | With short tests |
|---|---|---:|---:|
| 14 of 40 relays | public | 157 of 168 | 168 of 168 |
| 14 of 40 relays | trusted camp after 20 min | 77 of 84 | 81 of 84 |
| 14 of 40 relays | trusted camp at the end | 84 of 84 | 82 of 84 |
| 21 of 44 relays | public | 111 of 168 | 168 of 168 |
| 21 of 44 relays | trusted camp after 20 min | 34 of 70 | 65 of 70 |
| 21 of 44 relays | trusted camp at the end | 57 of 70 | 66 of 70 |

**Small networks before the short tests**, 12 of 39 relays are spies, 84 transactions each ([numbers](../results/six-relays/small-networks-4.txt)):

| Version | Spies | Public | Named |
|---|---|---:|---:|
| 6 relays | block | 84 | 0 |
| 6 relays + tickets | block | 84 | 0 |
| 8 relays | block | 82 | 1 |
| 8 relays + tickets | block | 76 | 0 |
| 6 relays + tickets, spies hold 86% of the tickets | watch | 84 | 4 |

With 6 relays, every sender that started with a blocking spy as first hop replaced it.

### Earlier versions

**Small networks of 56 `monerod` nodes in Shadow.** They show whether it works. The percentages are rough: one run each, 33 to 39 relays. Tickets are assigned instead of mined, and puzzles are off.

| Network | Public | Spies named | Notes |
|---|---|---|---|
| [No attackers](../results/six-relays/no-attackers-address-wheel.txt) | 84 of 84 | | Typically 75 s. Too few tickets, so only the address wheel was used |
| [Top 5 relays taken over](../results/six-relays/top-5-taken-over.txt), 12 of 39 relays watch, with 37% of the tickets | 83 of 84 | 5 of 83 | Never with more than 90% certainty |
| [Blocking spies](../results/six-relays/blocking-spies-1.txt), 12 of 39 relays, about a third of the tickets | **29 of 84** | 2 of 29 | Camps formed too slowly, and some transactions got stuck |
| [The same after the first fixes](../results/six-relays/blocking-spies-2-camp-fixes.txt) | 55 of 84 | 2 of 55 | Camps for 90% of senders by minute 18, without spies |
| [With the check of the first hop](../results/six-relays/blocking-spies-3-first-hop-check.txt) | 66 of 84 | 0 of 66 | First hop honest: 65 of 76. First hop a spy: 1 of 8 |

The last fix was meant to replace a first hop that drops packets. **It never did so in this run.** The newest version does. One sender kept a spy as first hop to the end. The better result comes at least partly from luck: only 1 of 10 senders started with a spy, against 4 of 10 before.

**12 real nodes, no simulator, real puzzles:** 3 of 3 transactions arrived through six relays on the first try, public after 48, 72 and 83 s. Tickets were assigned and there was no real proof of work.

**P2Pool and 3 nodes on a private chain:** tickets were mined by an unmodified P2Pool, passed on and checked. [Details](../sims/six-relays/tickets/RESULTS.md)

**Model of two wheels** ([`mix.py`](../sims/six-relays/mix.py)), spies that only watch, share of senders named:

| Spies | Address only | Tickets only | Both |
|---|---:|---:|---:|
| 49% of relays, no mining | 4.5% | 0.0% | 0.1% |
| 10% of relays, 49% of counted tickets | 0.0% | 1.2% | 0.1% |
| 49% of both | 4.5% | 3.5% | 4.2% |

## What does not work yet

- **New nodes under attack in a large network.** Short tests helped in networks with 44 relays. With 200, a model gives 26% of nodes a trusted camp after 60 minutes at 49% blocking spies, and 76% after 90. Thousands of relays would take far longer.
- **Spies that work with both sides.** A spy that passes packets for honest relays and for other spies can join both camps into one. Then spies are trusted. Nothing stops this yet.
- **Tickets can probably be matched to a P2Pool wallet.** Only a 32-bit number is missing to compute the hidden part again from public P2Pool data. We read this from the source code and have not tried it. Many tickets of one miner also give spies many chances to find the sender.
- With 8 relays, 11 of 1,000 nodes changed their first hop although nobody blocked. We have not looked into why.
- **With few honest miners,** spies can take over the mining wheel with about 12 kH/s. [More](../README.md#optional-p2pool-mining-picks-some-of-the-hops)
- Relays with many tickets are public, so they are targets.
- Splitting mining over many relays counts fully, while a big miner with one relay is capped. In the model, about 31% of all mining gives 49% of the counted tickets.
- Nothing measured on a Raspberry Pi.
- HashWX is LGPL-3.0, Monero is BSD-3. That needs an answer before any real use.

## Try it

```
git checkout 83d90c7cc && git submodule update --init --recursive
git submodule add https://github.com/tevador/hashwx external/hashwx
git -C external/hashwx checkout 74b567a31276a4c5d7cb232a5b7639467f49f961
git apply ../onion-stem/patches/six-relays/onion-stem.patch
```

Mining tickets needs `--onion-stem --onion-tickets --onion-p2pool-api <P2Pool's --data-api folder>`, and P2Pool started with `--merge-mine 127.0.0.1:<rpc port> relay`. `simulation-only.patch` goes on top and is only for simulations. The runs with short tests used the same code without the newest ticket changes, which are off by default. The network generator needs `gen.py` from [txrelay-v2-sim](https://github.com/plowsof/txrelay-v2-sim).
