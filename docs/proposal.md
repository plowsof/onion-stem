# Onion stem: hiding the sender from the first hop

**Status:** draft, with a working prototype for simulations ([patch](../patches/onion-stem.patch)). Not in the prototype yet: HashWX and the total limit (4.8), daily keys and witnesses (4.2), saving unsent transactions over a restart (4.7). [simulations.md](simulations.md) lists every simulation and its result.

## 1. Summary

With Dandelion++, a node hands its transaction to one peer. If that peer is a spy, the spy guesses "whoever gave me this" and is right. Spies that run a share *p* of the nodes therefore name about *p* of all senders. No timer or fluff setting changes this, because the leak happens at the first hop.

This proposal puts a short onion route in front of Dandelion++. The sender wraps the transaction in four layers of encryption. The first relay knows who sent the packet but not what is in it. The last relay knows the transaction but not who sent it.

| Spies among reachable nodes | Dandelion++ | Onion stem | Onion stem, over 90% sure and right |
|---:|---:|---:|---:|
| 14% | 12.1% | **0.4%** | 0.0% |
| 35% | 30.9% | **3.9%** | 0.9% |
| 49% | 44.1% | **9.6%** | 4.4% |

*Share of transactions where spies name the right sender. Real `monerod`, 1,000 nodes, 110 of them reachable, 28 December 2026 (section 6.12). These spies only watch and look at one transaction at a time.*

**Spies that drop packets are the main open problem.** With 14% of relays dropping, one transaction in ten used up its four tries and went out by plain Dandelion++, and the slowest took over 20 minutes. With 35% spies that block on purpose, one in ten was still not public when the test ended, although spies named fewer senders than with Dandelion++ ([test 17](simulations.md#17-1000-nodes-spies-that-block-on-purpose)).

- It needs no Tor and no hard fork. `monerod` already contains everything the encryption needs (X25519, ChaCha20, Blake2b). The spam puzzle, HashWX, would be new.
- It works for nodes that cannot accept incoming connections. They are the worst protected today, and one public [observatory](https://observer.monerodevs.org/) estimates that they make up about 97% of the ordinary network.
- A transaction becomes public after about 2 minutes, because it takes the place of a decoy and waits at every relay.
- It costs bandwidth: at 97% unreachable nodes about 95 GB per month in each direction for a relay, half of it for test packets. A node that does not relay uploads about 0.7 GB per month (section 6.4).
- **It depends on decoy packets.** Without them, the first version still let 10% of spies name 8.0% of senders (section 6.2).
- **Only the sender can rescue a lost packet.** A node that shuts down right after sending may leave its transaction undelivered (section 4.7).
- **It needs fixed entries.** With a new entry for every transaction, an attacker who floods the network with fake relays makes it worse than Dandelion++ (section 6.9).
- **It must not be switched on too early.** While few honest nodes support it, it is worse than Dandelion++ (section 7).

## 2. Goals

**Adversary.** One party runs a share *p* of the reachable nodes and pools everything they see. It knows this protocol, sees when each transaction becomes public, and may drop, delay or replay packets.

**Goals**

1. No single node learns both the sender's address and the transaction.
2. A sender whose packet is dropped is never forced to broadcast the transaction itself.
3. A node that cannot use the onion stem gets exactly what it has today.

**Not goals**

- Protection from an adversary that watches most of the internet's links.
- Protection from an adversary that alters a node's own connection. Such an adversary can replace keys, because P2P links are not authenticated.
- Hiding that a computer runs a Monero node.
- Protecting a wallet from the remote node it uses.

## 3. Overview

```
sender S ──▶ entry E ──▶ middle M1 ──▶ middle M2 ──▶ exit X ──▶ Dandelion++ stem ──▶ fluff
         sealed        sealed        sealed       sealed      readable by X and later nodes
```

1. S picks a route of four nodes and seals the transaction for X, then M2, M1 and E.
2. Each relay removes one layer, learns only the next address, waits a random time, and passes on a packet of the same size.
3. X waits a random time, then sends the transaction into Dandelion++ as if it had arrived over Tor or I2P.
4. S keeps the transaction private and waits to see it become public. If it does not, S tries again over a new route.
5. Every node sends one packet in every 2-minute window, at a random moment. A transaction takes the place of a decoy, so sending a packet means nothing.

**Dandelion++ stays.** It hides X, which would otherwise look like the sender of every transaction it receives. Its embargo timers also cover a spy that swallows the transaction after X.

## 4. Specification

### 4.1 Parameters

| Name | Value | Meaning |
|---|---:|---|
| `HOPS` | 4 | relays per route |
| `PACKET` | 16384 | packet size in bytes |
| `HDR` | 96 | bytes used per hop |
| `T_WINDOW` | 120 s | one packet in every window, at a random moment |
| `T_RELAY` | 10 s | average delay at every relay, at most 60 s |
| `T_EXIT` | 10 s | average delay at the exit |
| `T_RETRY` | 180 s + Exp(15 s) | wait before trying a new route |
| `TRIES` | 4 | routes tried before plain Dandelion++ |
| `POW` | 2<sup>15</sup> | average puzzle attempts per hop |

`Exp(t)` is an exponential distribution with mean `t`. All random values come from the system's secure generator.

### 4.2 Relay keys

A reachable node that supports the onion stem sets a new support flag. Each UTC day it creates a new X25519 key pair (*k*, *K*) and adds *K* and the day number to its handshake data. It accepts packets for today's and yesterday's keys, then erases the old secret key. Packets recorded by a spy cannot be opened after that.

`KeyID(K)` is the 8-byte Blake2b hash of *K*.

**Keys are learned first-hand.** A node only uses a key it received directly from that relay's address. No new traffic is needed: `gray_peerlist_housekeeping` already makes a full handshake with one random gray-list peer per minute. Taking keys only from peer lists would let a spy attach its own key to an honest node's address.

**Keys must also have witnesses.** First-hand keys alone allow a serious attack:

> A spy relay gives every node that asks a *different* key. When a packet arrives sealed to key number 1234, the relay knows who sealed it.

Two rules prevent this:

1. Peer list entries carry the `KeyID` and day that the sending peer saw first-hand. A sender uses a relay only if at least two of its outgoing peers, in different /16 subnets, report the same `KeyID`, and more peers agree than disagree.
2. Before passing on a packet, a relay checks that the next node announces the expected `KeyID`. It asks for the key without saying which one it expects. If they differ, it drops the packet.

### 4.3 Choosing a route

- **Entry:** one random outgoing peer, chosen **before** checking if it supports the onion stem. The node keeps it for all its packets, also for retries. If it does not support the onion stem, the node uses plain Dandelion++ through that same peer. It must not look for another peer that does: spies upgrade first, so they would be most of those (section 7). The entry is replaced only if test packets show that it drops them (section 4.6).
- **Middles and exit:** pick a random /24 subnet from the usable relays, then a random relay inside it. Skip the sender's current peers.
- All four must be different nodes.
- Addresses on the node's ban list are never used.
- A node with fewer than 50 usable relays sends its transactions by Dandelion++.

Picking the subnet first matters. The same observatory counts far more surveillance addresses than ordinary reachable ones, and many share subnets. If relays were picked by address, spies would win most routes. In this document, *p* means the chance that a relay picked by these rules is a spy.

### 4.4 Packet format

A packet is always `PACKET` bytes:

| Bytes | Field |
|---:|---|
| 32 | `A`, one-time X25519 public key |
| 16 | `tag`, covers the whole body |
| 16336 | `body`, encrypted |

For a packet sealed to *K* with one-time secret *a*:

```
ss       = X25519(a, K)                                    reject if all zero
kc || km = Blake2b-512("monero_onion_kdf", ss || A || K)
tag      = Blake2b-128(key = km, "monero_onion_mac", body)
stream   = ChaCha20(key = kc, nonce = 0)                   each key is used once
```

The strings are Blake2b personalisation values. The first 96 bytes of the decrypted body are the header:

| Type | Header content |
|---|---|
| 1, relay | next address (16-byte IPv6 or mapped IPv4, 2-byte port), next `KeyID` (8), next puzzle nonce (8), next `A` (32), next `tag` (16) |
| 2, exit | transaction length (4) |
| 3, decoy | none |

Unused header bytes are zero.

**Opening a packet.** The relay checks `tag`, then:

```
plain     = (body || 96 zero bytes) XOR stream
header    = plain[0 .. 96)
next body = plain[96 .. 96 + 16336)
```

The next packet is the next `A`, the next `tag` and the next body. Every packet has the same size and looks random, so a relay cannot tell its position in the route from the format.

**Building a packet.** The sender works from the exit back to the entry. The bytes that relays will append are known in advance, so each `tag` can cover them. This is Sphinx's filler technique. `onion.py` has the details.

**Differences from Sphinx.** The format is based on Sphinx. With these changes its security proof does not simply carry over, and nobody outside has reviewed them.

- Every hop has a fresh one-time key inside the encrypted header, so no key blinding is needed. This costs 32 bytes per hop.
- Every `tag` covers the whole packet, including the payload. A spy cannot damage a packet at the entry and recognise it at the exit, because the next honest relay drops it. Sphinx cannot do this because it supports replies. This protocol has none.

**Known flaws in Sphinx.** Sphinx appeared at a peer-reviewed conference (IEEE S&P 2009), but later papers found gaps in it.

- The last relay could learn the length of the route from zero padding ([Kuhn et al.](https://arxiv.org/abs/1910.13772), IEEE S&P 2020). We fill unused space with random bytes.
- Changes to the payload were only noticed at the end, so spies could mark packets. The same paper proves a variant without replies in which every relay checks the payload. Ours works like that too, but it handles keys differently, so that proof does not cover it.
- The original proof used too weak an assumption ([Scherer et al.](https://arxiv.org/abs/2312.08028), PoPETs 2024).

The largest transaction is 16336 − 4 × 96 = **15952 bytes**. Larger ones use Dandelion++.

**Packet size.** All packets have one size, or a decoy could be told from a transaction. Traffic grows directly with it. Of 10,595 transactions from 250 random blocks of the 30 days before 28 December 2026, this share would fit:

| Packet | 4 KiB | 8 KiB | 12 KiB | **16 KiB** |
|---|---:|---:|---:|---:|
| Transactions that fit | 94.5% | 98.0% | 98.8% | **99.1%** |

Transactions become larger with FCMP++. One test network measurement puts a transaction with 2 inputs and 2 outputs at about 8.8 KB, against 2.2 KB today. We have not checked it. If it holds, 8 KiB is too small, and 12 KiB would save a quarter of the traffic.

### 4.5 Relay rules

On receiving a packet and its puzzle nonce, a relay does the following. If any step fails, it drops the packet silently.

1. Check the size and the connection's rate limit.
2. Check the puzzle (section 4.8).
3. Check that `tag` was not seen before under a key that is still valid. Then remember it.
4. Open the packet.
5. **Relay:** wait `Exp(T_RELAY)`. The next address must be in the node's own peer lists. Use an existing connection to it if there is one, otherwise open a short one. Check the `KeyID` and send.
6. **Exit:** wait `Exp(T_EXIT)`, check the transaction, then send it into Dandelion++.
7. **Decoy:** do nothing.

A relay must not disconnect or penalise a peer because the *content* of a packet was invalid. That peer could not have known. Punishing it would let a spy turn honest nodes against each other.

### 4.6 Decoys and test packets

Every node that can send onions sends exactly one packet in every window of `T_WINDOW`, at a random moment. The moment is picked before the node knows if a transaction is waiting. If one is, it takes the place of the decoy. A decoy is built like a real packet, and only its exit can tell the difference.

So sending a transaction does not change when a node sends packets, or how many. The price is a wait of about 2 minutes. Several transactions at once go out one window after another.

**Finding first hops that drop packets.** Every decoy ends at another outgoing peer of the sender and carries a random number. The sender later asks that peer if the number arrived. In every window the node also sends one more test packet through one of its other peers, to compare them. It replaces its entry only if all of this is true:

- it lost at least 80% of its last 40 test packets,
- that is over 30 points more than the median peer,
- the last replacement was at least a week ago.

The new entry is any other outgoing peer, picked at random. Picking one with good test results would help spies, who can make themselves look good.

Both limits are needed. Spies right after an honest entry know which one it was and can drop only its packets, but that alone rarely reaches 80%. Spies later in every route can drop everything, but then the median is just as bad. `replacement.py` compares the rules (test 16 in [simulations.md](simulations.md)).

### 4.7 The sender

- The transaction stays in the `local` state. It is not shown to peers or over restricted RPC.
- Seeing the transaction become public ends the process.
- After `T_RETRY` without that, the node seals it again, with new one-time keys and a new route behind the same entry.
- After `TRIES` routes, it sends the transaction into the Dandelion++ stem. It never starts by broadcasting it.

An onion packet has no embargo timer at the relays. They cannot read the transaction, so they have nothing to broadcast. Only the sender can recover, and a new route keeps that recovery private.

**Shutting down.** This is the largest step back from Dandelion++, where any node on the stem can publish a stuck transaction. Here, if the sender goes offline while a packet is lost, nobody else can help. Therefore:

- `monerod` saves its unsent transactions and starts again with a new route after a restart.
- RPC reports a transaction as "sending" until it has been seen in public, so wallets can show this.
- When asked to stop, `monerod` must not publish the transaction directly to save time.

Everything is automatic. Nothing depends on a user reading a warning.

### 4.8 Limiting abuse

**We use [HashWX](https://github.com/tevador/hashwx)**, tevador's successor to Equi-X, the puzzle that Tor uses against floods of its onion services. It is **not in the prototype yet**.

A relay cannot check a transaction it cannot read, so packets need a cost. Each hop has a client puzzle:

```
C = Blake2b-256("monero_onion_pow", K || A || tag)
find a 64-bit N such that HashWX(C, N) < 2^64 / POW
```

The puzzle is bound to one packet and one relay. The nonce for each later hop is inside the encrypted header, so the sender solves all four. Its author reports verification in under 10 µs. A 16-thread Ryzen 3700X reaches 4.4 million hashes per second, and an RTX 5060 Ti only 5.6 million, so graphics cards help an attacker little.

| | Cost at those speeds |
|---|---|
| Honest node, one thread | about 0.5 s of work per packet, or 1% of one thread for 2 packets per window |
| Attacker, whole CPU, full routes | about 33 packets per second, or 2.2 MB/s spread over the network |
| Attacker, whole CPU, aimed at one relay | about 130 packets per second |

The last row is about 17 Mbit/s, too much for one relay. **A puzzle alone does not protect a single relay.** So a relay also needs:

- a rate limit per connection and a total limit for all onion packets,
- a separate low-priority queue for checking transactions from onions, with a fixed CPU share,
- cheap checks first: fee, size, and key images already spent.

Still to decide or check:

- Raising the difficulty only while a relay is flooded, as Tor does, would spare small computers. Relays would have to announce it, and spies must not be able to use that to steer senders.
- Flooding honest relays could push senders back to plain Dandelion++. Limits protect the node, not the sender's privacy.
- HashWX is new, and we know of no outside review. Its licence is LGPL-3.0, and Monero's is BSD.

Rule 5 in section 4.5 stops relays from being used to connect to arbitrary addresses.

## 5. Use of existing code

| Need | Already in `monerod` |
|---|---|
| X25519, ChaCha20, Blake2b | `src/crypto` (`mx25519`, `chacha20`, `blake2b`) |
| Learning keys first-hand | `gray_peerlist_housekeeping`, one handshake per minute |
| Sender holds its transaction privately | `relay_method::local` |
| Exit delays, then starts the public stem | `relay_method::forward`, used today for Tor and I2P |
| Own transaction returns through the stem | handled in `tx_memory_pool::add_tx` |
| Fallback | Dandelion++, unchanged |

New code: the packet format, the relay table, the P2P messages, the window and retry timers, the test packets, HashWX (to do), and a different resend rule for `local` transactions. `forward` uses a Poisson delay today and would need an exponential one here (section 6.2).

## 6. Analysis

> **Sections 6.1 to 6.9 are about the first version:** 3 relays, a wait only at the exit, and decoys about every 10 minutes. They are kept because they explain why the design changed. **Section 6.12 has the results of the current version.**
>
> The "drop" results in them are too good. They did not let a spy first hop drop every route it cannot follow and then receive the plain Dandelion++ fallback. Against that attack the first version was no better than a fixed first peer alone (14% with 14% spies among peers). Test packets bring that to about 9% in the model (`dropping-fix.py`). They do not help when 46% of peers and relays are spies.

Sections 6.1 and 6.2 explain the design with a simple model. Section 6.7 replays it on recorded networks, with stronger spies.

### 6.1 Linking by position

Spies link a transaction to its sender in two ways:

- **Entry and exit are spies.** Both know the middle relay, so they can match their packets even if the middle is honest. The chance is *p*².
- **Entry, middle and the exit's next Dandelion++ peer are spies.** They know that S reached X, and see X pass on the transaction. The chance is *p*³(1 − *p*).

| Spies | 5% | 10% | 20% | 33% |
|---|---:|---:|---:|---:|
| 2 hops | 0.5% | 1.9% | 7.2% | 18.2% |
| **3 hops** | **0.3%** | **1.1%** | **4.6%** | **13.3%** |
| 4 hops | 0.3% | 1.0% | 4.1% | 11.7% |

**Dropping packets.** Spies can also drop every packet they cannot link, and hope the retry goes better for them:

| Spies, 3 tries, then Dandelion++ | 5% | 10% | 20% | 33% |
|---|---:|---:|---:|---:|
| 2 hops | 0.5% | 2.1% | 8.6% | 23.5% |
| **3 hops** | **0.3%** | **1.4%** | **6.8%** | **21.7%** |
| 4 hops | 0.3% | 1.5% | 8.5% | 28.0% |

A fourth hop makes this worse, because it gives spies another chance to drop the packet. That is why the first version used 3. The current one uses 4, because watching spies gain most from holding both ends of a short route (section 6.12).

**Without witnesses** (section 4.2), a spy middle and exit are enough, even behind an honest entry. With dropping, 10% of spies then name 2.4% instead of 1.4%, and 33% name 29.4% instead of 21.7%.

### 6.2 Linking by time

Suppose only the entry is a spy. It sees S send a packet, and a few seconds later a transaction becomes public. With about 0.3 transactions per second on the whole network, few others fit. This is why an onion route alone achieves little:

| Linked by time only | 5% | 10% | 20% | 33% |
|---|---:|---:|---:|---:|
| No decoys | 4.1% | 6.9% | 10.0% | 11.1% |
| Decoys from 3,000 nodes | 1.3% | 1.4% | 1.4% | 1.2% |
| **Decoys from 14,000 nodes** | **0.4%** | **0.4%** | **0.3%** | **0.3%** |
| Decoys from 100,000 nodes | 0.1% | 0.1% | 0.0% | 0.0% |

What matters is how many packets the network sends during the exit delay. For *N* nodes, the leak shrinks roughly with *N* · `T_EXIT` / `T_DECOY`. So decoys protect better as more nodes run them, and either timer can be adjusted.

How many nodes are online at once is uncertain. The observatory sees about 2,950 ordinary reachable nodes. Its estimates of unreachable ones run from about 11,000 (one 8-hour window) to over 98,000 (all addresses seen over a longer time, which counts a node again when its address changes). This document uses the low end, 14,000 in total.

The delay must be exponential. It has no memory, so for any two packets sent early enough, the spies learn only that the later one is slightly more likely. A Poisson delay clusters around its average and would point at packets of the right age.

The same problem has already been exploited elsewhere. [Shi et al.](https://arxiv.org/abs/2607.07062) identify Monero senders over Tor because a node passes only its *own* transactions to its Tor peers. A path that only senders use gives the sender away. Decoys make every node use the path.

### 6.3 Nodes that cannot be reached

Dandelion++ passes stem transactions only to outgoing peers. A node behind a home router has no incoming peers, so it never relays for others. Any stem transaction it sends is its own, as [noted by Boog900](https://github.com/monero-project/research-lab/issues/160).

So for these nodes the first hop does not have to guess. If it can tell that the node is unreachable, **it knows**. At an estimated 97% of the ordinary network, this is the normal case. The privacy that Dandelion++ gets from mixing own and relayed transactions exists mostly for the few reachable nodes.

With the onion stem, an unreachable node still cannot relay, but it sends decoys, so its packets prove nothing. These nodes are also what makes the decoys work: each one adds cover for all the others.

The cost is that few nodes relay for many. Section 6.4 shows that the load is acceptable.

### 6.4 Cost

One packet per window, plus one test packet, with 4 relays and 16 KiB packets:

| | Traffic per month, each way |
|---|---:|
| Relay, 97% of nodes unreachable | about 95 GB |
| Same, without the extra test packets | about 47 GB |
| Node that does not relay, upload | about 0.7 GB |

In the 1,000-node simulation, with 89% unreachable, a relay received 9 KB/s, or about 24 GB per month. That agrees with the estimate.

### 6.5 Delivery

A route works only if all three relays are online and pass the packet on. The worst case is spies that drop everything, without trying to link anyone:

| Spies | 5% | 10% | 20% | 33% |
|---|---:|---:|---:|---:|
| First route fails | 14% | 27% | 49% | 70% |
| All three routes fail | 0.3% | 2% | 12% | 34% |

Relays that are simply offline have the same effect as spies here. Each failure costs about 75 seconds. After the third, the sender uses plain Dandelion++, so the transaction still goes out, with today's privacy and today's risk of being swallowed again.

Sending over two routes at once would be faster and more reliable, but gives spies two chances to link the sender. This proposal does not do it.

### 6.6 Lessons from Lightning

Lightning uses the same kind of onion packet, and studies have found that it often fails to hide the sender. The encryption was not broken. The routes gave the sender away.

| Finding | Cause | Here |
|---|---|---|
| The top 1% of nodes name the sender of about half of all payments ([Sharma et al.](https://arxiv.org/abs/2201.11860)) | Payments follow the cheapest route, through a few large hubs | Relays are picked at random. There are no hubs or fees |
| Anonymity fell as the network grew (same study) | Growth made the hubs more central | More nodes send more decoys |
| Response times reveal the endpoints ([Rohrer and Tschorsch](https://arxiv.org/abs/2006.12143)) | Messages go back and forth quickly along the route | One-way packets, a random delay at the exit, decoys |
| Guessing that the previous node is the sender works ([Kappos et al.](https://arxiv.org/abs/2003.12470)) | Routes are short | An entry can still suspect its peer, but not tell which transaction was inside, or if there was one |

Timing is the weakness both designs share. This is why decoys and the exit delay are part of the design and not optional. Network operators that see many links at once are a problem for Lightning too, and remain outside the goals here.

Sharma et al. also studied Dandelion++. With 20% spies, they found that spies intercept about 70% of transactions and are left with about 32 possible senders for a typical one. As far as we can tell, they assume that every node relays, so section 6.3 suggests that the real result is worse. Their method, which gives a probability to every possible sender, is stricter than counting right guesses and section 6.7 uses it for this design.

### 6.7 Replay on recorded networks

`replay.py` uses the connections and hop times of 8 networks of 1000 `monerod` nodes, recorded in simulation. In those, 59% of nodes were unreachable. To match the real network better, each unreachable node was then replaced by 22 with similar connections, which gives about 13,500 nodes with 97% unreachable.

**The spies are stronger than in our earlier tests.** They know every connection and all delay distributions, and give each node its exact probability of being the sender, in the way of Sharma et al.

**How many spies are there?** Nobody knows. Public observatory data from December 2026 suggests that 36% to 49% of the choices `monerod` makes when it picks peers could be suspicious nodes. These are suspects, not proven spies. We use 49% as the main example because it is the harder case.

| 97% unreachable, spies | 10% | 20% | 36% | 49% |
|---|---:|---:|---:|---:|
| Dandelion++ | 10.2% | 20.1% | 36.6% | 49.0% |
| Dandelion++ with fixed first peers | 10.5% | 20.2% | 36.7% | 49.2% |
| **Onion stem** | **1.6%** | **6.0%** | **17.2%** | **29.5%** |
| Onion stem, spies drop packets | 2.0% | 8.2% | 27.6% | 47.9% |
| Onion stem without decoys | 7.9% | 15.1% | 28.4% | 39.9% |
| Onion route without Dandelion++ | 2.2% | 7.3% | 21.0% | 34.5% |

The 95% intervals between networks are at most ±2.1 points.

- **The replay agrees with the simple model.** For 36% spies the model gives 15.9%, or 26.2% with dropping, before time matching.
- **It agrees with real `monerod`.** With 59% unreachable, Dandelion++ gives 10.7% and 20.5% for 10% and 20% spies. Simpler spies in the full simulation got 9.5% and 18.5%.
- **Unreachable nodes make spies more certain, not more often right.** At 36% spies, Dandelion++ lets them name a sender with over 90% certainty for 25% of transactions when 59% of nodes are unreachable, and for 36% when 97% are.
- **Decoys and Dandelion++ both earn their place.** Removing either makes the result worse.
- **With few unreachable nodes and many dropping spies, the onion stem can be worse than Dandelion++.** At 59% unreachable and 49% spies it gave 53.8% against 49.2%.

**Fixed first peers** are a separate, small change: keep the same stem peers for weeks. A single transaction is no safer. But today, at 36% spies, 97% of users have at least one of ten transactions sent straight to a spy. With fixed peers, 37% do, although those users then have all ten exposed. Fixed peers also make routes easier to learn.

### 6.8 Changes worth testing next

These numbers come from the simple model (`tweaks.py`), for 49% spies among entries. None of these changes is part of the specification yet.

| Spies among middle and exit relays | Named, spies watch | Named, spies drop packets |
|---:|---:|---:|
| 49% (relays are reachable nodes only) | 30.0% | 53.2% |
| 25% | 16.8% | 23.5% |
| **15% (about 14,000 unreachable nodes relay too)** | **10.4%** | **12.8%** |
| 5% | 3.6% | 3.8% |

- **Let unreachable nodes relay.** A packet would reach them through a connection they already opened. Most honest nodes are unreachable, so spies become a much smaller share of relays. But fake unreachable nodes are cheap, and proof of work would not stop an attacker with a few servers. This gain cannot be relied on.
- **Fixed entries, tested with loops.** Replayed in section 6.9. Loops cannot test thousands of middle and exit relays, so spies there can still drop packets.
- **A fourth hop** helps against spies that watch (30.0% to 27.0%), but gives spies one more place to drop packets (53.2% to 63.2%). It is not worth it at 49% spies.
- **More tries do not help.** Ten routes instead of three gave 47.1% in the replay, against 47.9%.

### 6.9 Replay with fixed entries and fake relays

`replay-fixed.py` follows 60 senders for ten transactions each on every network, with 97% unreachable nodes. With a fixed entry, a node uses the same entry for all its packets, also when it falls back to Dandelion++. The spies know which nodes sit behind their own entries. In the last rows they add fake relays at no cost. Spies are 49% of entries.

| Version | Spies among middles and exits | Named per transaction: watch, drop | Named at least once in ten: watch, drop |
|---|---:|---:|---:|
| Dandelion++ | - | 49.0% | 99% |
| Dandelion++, fixed first peers | - | 49.2% | 49% |
| Onion stem, new entries | 49% | 29.6%, 46.8% | 95%, 100% |
| **Onion stem, fixed entry** | **49%** | **30.7%, 32.2%** | **49%, 51%** |
| Onion stem, new entries | 95% | 48.0%, 90.4% | 100%, 100% |
| **Onion stem, fixed entry** | **95%** | **52.6%, 47.2%** | **54%, 48%** |

- **An onion with new entries fails under a flood.** Dropping spies then name 90% of senders, far worse than Dandelion++. This design should not be used without fixed entries.
- **With a fixed entry, a flood does no more harm than Dandelion++ does today.** Users with an honest entry were named for at most 1% of their transactions, in every case.
- **Most of the protection over ten transactions comes from the fixed entry, not the onion.** Dandelion++ with fixed first peers gets the same 49%, and is far simpler.
- **What the onion adds** is for users with a spy entry: 63% of their transactions are named instead of all of them. Under a flood of 95% this gain is gone.

A fixed entry has to change at some point, and each change is a new draw. Over many changes, most users will have had a spy entry for a while. The replay does not cover this, or spies that follow one entry for months.

### 6.10 Group sending instead of an onion

In a group (a DC-net), every member sends noise that is shared in pairs with the others. Added up, the noise cancels and only the transaction is left, without showing who added it. [Mödinger et al.](https://arxiv.org/abs/1807.11338) proposed this in front of normal spreading. `group.py` attacks it on the same 8 networks with 97% unreachable nodes. Groups are fixed and drawn at random. Hosts are reachable nodes that pass the messages on. 90% of honest members are online.

Sender named, with 49% spies among members and hosts:

| Attack and defence | Group of 10 | Group of 20 | Group of 50 |
|---|---:|---:|---:|
| Spies only watch | 21.8% | 10.8% | 4.4% |
| Spies ruin rounds, jammers are not found, sender falls back to Dandelion++ | 83.1% | 76.2% | 67.0% |
| Spies ruin rounds, jammers are found and removed | 22-26% | 12-20% | 7-23% |
| Same, and spy hosts push honest members out one by one, 1 host | 42-46% | 34-38% | 28-40% |
| Messages carry proofs, 1 host | 42.1% | 32.1% | 25.9% |
| **Messages carry proofs, 3 hosts** | **26.7%** | **15.6%** | **9.7%** |
| **Messages carry proofs, 5 hosts** | **22.7%** | **12.2%** | **5.7%** |

Ranges are for 0.1% and 1% of honest members leaving during each repeated round. For comparison, the onion stem with a fixed entry gave 30.7% to 32.2%, and Dandelion++ 49.0%.

- **A spy member can read a transaction and still ruin the round for everybody else.** Falling back to Dandelion++ after that is much worse than Dandelion++ alone, because the spies already know the group. There must be no fallback.
- **Repeated rounds leak.** Whoever leaves when the transaction stops coming back is the sender. Rounds must therefore be impossible to ruin, which needs a proof on every message.
- **One host is not enough.** Each member must send to several.
- **Fake members still win.** With 95% fake members and proofs, 3 hosts of which 49% are spies, a group of 20 names 70.2%. If 95% of hosts are fake too, it is 95.3%.
- **Members must stay online.** If spies know that ten transactions have one sender, and they only watch, a group of 20 names 9.8% when everybody is always online, 27.4% at 90% online, and 99.5% at 50% online.

A booking message every 30 seconds and 16 KiB per transaction cost each member about 5 MB per day in each direction, for a group of 20 with 3 hosts. The size and computing time of the proofs are not included.

This is a simulation of the rules, not of a real protocol. Finding jammers, the proofs, the limit on pushed-out members (20%) and random groups that attackers cannot choose are all assumed to work.

### 6.11 Limits of the results

- The spies do not combine several tries of one transaction, or several transactions of one sender. Either would help them.
- The witness rule (section 4.2) is assumed to work. Spies among the sender's own peers weaken it.
- The recorded networks have 407 reachable nodes, and the real one has thousands. Each relay therefore carries more packets in the replay than it would in reality, which hides senders slightly better.
- The copied nodes are not real ones, and the time to open a connection is estimated as three recorded hops.
- The spy share is an estimate. The number of nodes and 0.3 transactions per second are assumptions.
- The replays did not use onion code in `monerod`. Section 6.12 does.


### 6.12 The current version, in real monerod

1,000 nodes ran in a [Shadow](https://shadow.github.io/) simulation, 110 of them reachable. 50 wallets sent 246 transactions per run. Dandelion++ ran on 3 networks, the onion stem on the same 3 and one more, and the onion stem with dropping relays on the first 3. Each run covers 58 minutes. `onion_privacy.py` then picks random sets of spies that share everything they see, follow packets through their own relays, and weigh all possible senders behind honest ones.

**Spies that only watch**

| Spies | Dandelion++ | Onion stem | Over 90% sure and right | Predicted by `relays.py` |
|---:|---:|---:|---:|---:|
| 14% | 12.1% | 0.4% | 0.0% | 0.6% |
| 35% | 30.9% | 3.9% | 0.9% | 4.9% |
| 49% | 44.1% | 9.6% | 4.4% | 9.8% |

Every transaction that had time to arrive did so on the first try. The typical one was public after 1 minute 47 seconds, and 95% were after 3 minutes 23 seconds. With Dandelion++ it takes about a second.

**14% of relays drop every packet they should pass on**

| | Network 1 | Network 2 | Network 3 |
|---|---:|---:|---:|
| Transactions (only those with time for all tries) | 118 | 118 | 118 |
| Became public | 118 | 118 | 118 |
| Typical wait | 254 s | 183 s | 180 s |
| Slowest 5% | 19 min | 17 min | 19 min |
| Used up all tries, sent by plain Dandelion++ | 13 | 9 | 13 |
| The droppers name the sender | 5.9% | 4.2% | 6.8% |

- **Nothing was lost, but the waits are too long.** One dropping relay out of four is enough to lose a packet, so 45% of first tries should fail at 14% droppers.
- **The droppers still name fewer senders** than 14% watching spies do with Dandelion++ (12.1%), but far more than the 0.4% of spies that only watch.
- The runs are too short for a node to replace a bad entry, which can take hours of tests.

**Not tested here:** spies who follow one sender over many transactions or weeks, spies that delay packets, floods, fake relay keys, and a network where only some nodes have upgraded.

## 7. Deployment

Spies can upgrade on the first day. If *a* is the share of honest nodes that have upgraded, the spy share among *relays* is

```
q = p / (p + (1 − p) · a)
```

With *p* = 10% and *a* = 20%, *q* is 36%, and the first version with 3 relays would be worse than Dandelion++. The share of honest nodes it needed to break even, against spies that drop packets and before counting time matching:

| Spies | 5% | 10% | 20% | 33% |
|---|---:|---:|---:|---:|
| Honest nodes upgraded | 25% | 37% | 54% | 74% |

**The entry does not have this problem.** It is chosen among all peers, not only upgraded ones, so it is a spy with chance *p* at any *a*. Until 28 December 2026 the prototype switched to an upgraded peer instead. `adoption.py` shows what that would have done with 14% spies:

| Honest nodes upgraded | 10% | 25% | 50% | 100% |
|---|---:|---:|---:|---:|
| First relay is a spy, old rule | 59% | 39% | 24% | 14% |
| **First relay is a spy, new rule** | **14%** | **14%** | **14%** | **14%** |

The later relays can still only be upgraded nodes, so the onion hides less while few have upgraded. So this needs two releases:

1. **Relay only.** Nodes announce keys, exchange witnesses, and relay packets. They send neither decoys nor transactions through it, except for testing.
2. **Send.** Once at least 90% of reachable nodes relay, a later release turns on decoys and sending for everyone. A hard fork release is a natural moment, since it brings nearly all nodes along, but no consensus rule changes.

## 8. Alternatives considered

**Tuning Dandelion++ timers.** Changes how long a swallowed transaction waits, and how often timers fire early. Does not change who sees the transaction first.

**Requiring Tor or I2P.** Protects well against local observers, but most users will not set it up, it can be blocked, and it has the path problem in section 6.2. It remains available and takes priority when configured.

**Sending through one proxy node.** The simplest option. The proxy would see both the sender and the transaction, so the result is *p* again.

**A mixnet such as Loopix.** Delays at every hop resist stronger observers, but need far more traffic or minutes of delay at Monero's transaction rate.

**Building a circuit hop by hop, as Tor does.** Gives forward secrecy at once, but needs several round trips and state at every relay. Daily keys are enough for a single message.

**Longer routes.** Better against spies that watch, worse against spies that drop packets. In the model, 5 relays bring 9.8% down to 5.9% at 49% spies.

**Onion routing in other networks.** The idea is not new. [Kelen et al.](https://info.ilab.sztaki.hu/~kdomokos/OnionRoutingP2PEthereumPrivacy.pdf) proposed it for Ethereum validators in 2023, between ordinary nodes, with dummy traffic. The [libp2p Mix protocol](https://forum.research.logos.co/t/introducing-the-mix-protocol-enhancing-privacy-across-libp2p-networks/348) puts Sphinx packets and random delays in front of libp2p protocols. Lightning and Session use onion packets between their own nodes. We found no earlier design that puts one in front of Dandelion++.

## 9. Open questions

1. How can droppers be made to lose more? Test packets find bad entries, but not bad middles and exits.
2. Can test packets be fewer? They are half of the traffic.
3. How well does the witness rule hold up with real peer lists, and how many relays would a new node find usable after an hour?
4. What limits keep a small relay usable under an attacker who pays for puzzles?
5. Is a wait of about 2 minutes acceptable to merchants and wallets that watch the pool?
6. What can spies learn from many transactions of one sender?

## 10. Next steps

1. Shorter waits under attack: a new try should not have to queue behind the sender's other transactions.
2. Punish dropping relays, and test it with 14%, 35% and 49% droppers.
3. HashWX, then a test that floods relays from many addresses.
4. Daily keys and witnesses. Unsent transactions saved over a restart.
5. 12 KiB packets, once FCMP++ sizes are certain.

## References

- G. Fanti et al., [Dandelion++: Lightweight Cryptocurrency Networking with Formal Anonymity Guarantees](https://arxiv.org/abs/1805.11060), 2018
- G. Danezis and I. Goldberg, [Sphinx: A Compact and Provably Secure Mix Format](https://cypherpunks.ca/~iang/pubs/Sphinx_Oakland09.pdf), 2009
- N. Borisov et al., Denial of Service or Denial of Security?, 2007 (dropping packets to improve the odds of linking)
- A. Piotrowska et al., The Loopix Anonymity System, 2017
- P. K. Sharma, D. Gosain and C. Diaz, [On the Anonymity of Peer-To-Peer Network Anonymity Schemes Used by Cryptocurrencies](https://arxiv.org/abs/2201.11860), NDSS 2023
- E. Rohrer and F. Tschorsch, [Counting Down Thunder: Timing Attacks on Privacy in Payment Channel Networks](https://arxiv.org/abs/2006.12143), 2020
- G. Kappos et al., [An Empirical Analysis of Privacy in the Lightning Network](https://arxiv.org/abs/2003.12470), 2021
- R. Shi et al., [Deanonymizing Monero Transactions in Tor Network](https://arxiv.org/abs/2607.07062), 2026
- [HashWX](https://github.com/tevador/hashwx), client puzzle
- Boog900, [Proving maximum outbound connection count](https://github.com/monero-project/research-lab/issues/160), research-lab issue 160
- vtnerd, [P2P encryption and authentication discussion](https://github.com/monero-project/monero/issues/7078), monero issue 7078
- [Monero P2P Observatory](https://observer.monerodevs.org/), node estimates, 26 December 2026
- [Transaction relay simulations](https://github.com/plowsof/txrelay-v2-sim), source of the Dandelion++ numbers
