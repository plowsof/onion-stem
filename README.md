# Onion stem for Monero

**Hide who sent a transaction from the very first node that sees it.** An onion-encrypted start in front of Dandelion++, using only Monero nodes and normal internet connections. No Tor, no I2P, no hard fork.

> **Draft and prototype. Do not use it with real money.** It runs in simulations only.
>
> **The prototype has six relays and HashWX puzzles, and P2Pool tickets as an option: [docs/six-relays.md](docs/six-relays.md).** The [proposal](docs/proposal.md) still describes the older version with four relays.

## Results: 49% spies, 1,000 nodes

![How often spies name the sender, and how many transactions become public](images/big-test.png)

- **Spies that only watch named the sender 3% of the time instead of 41%.** Every transaction arrived, typically after 68 s.
- **When those spies also block, only 51% of transactions were public within 10 minutes.** Given at least 20 minutes it was 86%, partly because the node falls back to plain Dandelion++. We had aimed for 90%. Counting everything stuck behind a spy as named, no version is clearly better than Dandelion++.
- **8 relays are not worth it:** no clear gain against watching spies, and far worse against blocking ones.

[Numbers](results/six-relays/1000-nodes/README.md), and [what we had set as a pass beforehand](results/six-relays/1000-nodes/pass-marks.md). It is one network, so differences of a few percent mean nothing. Spies that block Dandelion++ itself were not simulated.

This is the version before the short tests below.

## New nodes under attack: better, but only shown in small networks

A new node does not know yet which relays pass packets on. In the big test, 77% of nodes had not found a single trusted relay after 30 minutes. That is where transactions got stuck.

**Now a node tests relays one at a time:** a packet goes to one of its own peers, over the relay, to another of its own peers. The relay cannot tell that it is a test, and nobody reports anything back. Reports would tell spies who sent the packet.

56 nodes, old and new version against the same blocking spies, two networks each:

| Spies that block | | Before | With short tests |
|---|---|---:|---:|
| 35% | transactions public | 157 of 168 | **168 of 168** |
| 48% | transactions public | 111 of 168 | **168 of 168** |
| 48% | nodes with a trusted group after 20 min | 34 of 70 | **65 of 70** |
| 48% | sender named | 4 of 72 | **0 of 72** |

- **Our first attempt was worse than the old version.** It wasted most tests on pairs of own peers. [All numbers, also the bad ones](results/six-relays/short-tests/README.md)
- **These networks have only 40 to 44 open relays.** With 200, a model says a new node needs 60 to 90 minutes at 49%. The big test has not been repeated.
- **Counting relays cannot work once spies run half of them.**

## How it works

![A transaction's way through six relays](images/journey.gif)

The picture shows the version with tickets. By default, all relays after the first are picked by address.

## TL;DR

Today your node hands your transaction to one other node. If that node is a spy, it knows it came from you. No timer setting can fix that.

Here your node wraps the transaction in six layers of encryption first. The first relay knows you but not the transaction. The last one knows the transaction but not you. Then Dandelion++ takes over as it does today.

### Results of the older version with four relays

![How often spies name the right sender](images/results.png)

**With 49% spies, they named the sender 9.6% of the time instead of 44.1%.** That is real `monerod` code with 1,000 nodes, against spies that only watch.

**Spies that also block transactions do better,** but still name fewer senders than they do today:

![How often spies that block name the sender](images/attack.png)

**The price is waiting, and under attack it is far too long:**

![How long until a transaction is public](images/waiting.png)

| What it costs | |
|---|---|
| Wait until a transaction is public | typically 1 min 47 s, against about 1 s |
| Traffic of a node that relays, with 97% of nodes unreachable | about 95 GB per month, each way |
| Traffic of a node that does not | about 0.7 GB per month upload |

## Why six relays?

![More relays hide the sender better, short waits save time, but each relay is another place for a blocking spy](images/hops.png)

We started with 3, went to 4, and then to 6 with shorter waits. Against spies who only watch, more is always better. Each extra relay also costs traffic, a puzzle, and one more place where a spy can block. Once a node knows which relays pass packets on, blocking matters much less. In the [1,000-node test](#results-49-spies-1000-nodes), 8 relays did far worse than 6 when spies blocked. [Numbers](results/six-relays/hops.txt), [model](sims/six-relays/hops.py)

## Optional: P2Pool mining picks some of the hops

**Off by default, `--onion-tickets` turns it on.** A ticket proves that mining was done for one relay, which can be anyone's. So it does not show that the relay's owner mines. If honest miners stay away, spies can take over the wheel with about 12 kH/s: in a small network where spies held 86% of the tickets, they sat in about 9 of 10 places picked that way and named 4 of 84 senders.

![Relays earn tickets by mining, and the tickets decide how often the wheel picks them](images/picks.gif)

Anyone can start many fake relays, so with tickets half of the route goes by mining. A miner with an own P2Pool mines tickets for relays, and more tickets mean a bigger slice of the wheel, up to a limit. Two hops go by address instead, so mining alone is not enough either. Hop 1 is the peer your node always keeps. P2Pool itself is not changed.

**Which relays?** Miners can name their own in order: `--onion-mine-for <IP:port>`, once for each. When one has enough tickets, the next is used. After that, or without a list, the node picks random relays that passed its own tests.

**A ticket can probably be traced to the miner's P2Pool wallet,** because P2Pool's payouts are public. It does not contain the miner's IP address, and it leaves through an onion route like a transaction. How well many tickets from one miner stay hidden has not been measured. Mining for other relays has only been checked in unit tests so far.

The proof format of our tickets is based on sech1's zero-fee transaction design. sech1 has not reviewed it.

## Your transaction hides among decoys

![A transaction takes the place of a decoy](images/heartbeat.png)

## HashWX against spam

![Where HashWX is used](images/hashwx.png)

A relay cannot check a transaction that it cannot read, so spam must cost something. We use tevador's [HashWX](https://github.com/tevador/hashwx), the successor to Equi-X, which protects Tor's onion services. It is fast to check, and graphics cards gain little from it. A strong computer could still flood a single relay, so relays need limits per connection too. [Details](docs/proposal.md#48-limiting-abuse)

**It is in the prototype.** Relays check the puzzles only when they are busy. A spam attack has not been simulated.

## What this builds on

The packet format is based on [Sphinx](https://cypherpunks.ca/~iang/pubs/Sphinx_Oakland09.pdf) by George Danezis and Ian Goldberg (2009). Lightning uses a format derived from Sphinx for its payments too ([lightning-onion](https://github.com/lightningnetwork/lightning-onion)). We share no code with it. [What we learned from Lightning](docs/proposal.md#66-lessons-from-lightning)

We [changed some parts](docs/proposal.md#44-packet-format), so Sphinx's security proof does not simply carry over. The flaws later found in Sphinx [are taken into account](docs/proposal.md#44-packet-format). Our version has not been reviewed by anyone outside.

## What does not work yet

**The rule we want to meet: spies must never name you more often than with plain Dandelion++, whatever they do.** We have not shown that for every attack yet.

Known problems, most of them found with the four-relay version. [The six-relay list](docs/six-relays.md#what-does-not-work-yet) comes on top.

- **Relays that drop packets.** With 35% spies blocking, a typical transaction took 10 minutes and 1 in 10 was not public when the test ended. In a model with even harsher droppers, a single transaction was no safer than with Dandelion++ from 35% spies up. [Test 17](docs/simulations.md#17-1000-nodes-spies-that-block-on-purpose), [test 16](docs/simulations.md#16-when-to-replace-the-first-relay)
- **Many transactions from one sender.** With 35% spies blocking, 38% of senders were named at least once in about 7 transactions, against 59% with Dandelion++. Spies that follow you for weeks will do better.
- **Being online.** If a transaction only ever appears while your node is on, that alone points at you over time. Decoys do not hide it.
- **Spam** from many addresses has not been tested.
- **A few early users.** It only protects when most honest nodes relay. [Why](docs/proposal.md#7-deployment)
- **Fake relay keys.** Nodes now compare keys with three peers. No attack on that has been simulated.

Not tested yet:

- **Delays.** Spies could hold packets back, or surround a relay with their own, to make one packet stand out.
- **Replayed and marked packets.** Relays reject both, and [unit tests](docs/simulations.md#19-replays-floods-and-restarts) check it, but no attack on a whole network has been simulated.
- **Framing.** Spies could drop packets so that your node leaves an honest first relay for another one. The rule against it has only been tried in a model, because our runs are too short for a replacement.
- **Several transactions at once.** They wait in line, and we have not studied what the exits learn.
- **Going offline.** If your node stops before a transaction is public, nobody else can resend it. Saving it over a restart is not built.
- **An observer of the internet itself,** such as a large provider, is outside the goals.

## What is here

| | |
|---|---|
| [docs/proposal.md](docs/proposal.md) | The full design and analysis |
| [docs/simulations.md](docs/simulations.md) | Every simulation: why we ran it and what came out, also the bad news |
| [docs/six-relays.md](docs/six-relays.md) | The newer version, with results so far |
| [patches/](patches) | The `monerod` prototype |
| [sims/](sims) and [results/](results) | Scripts and numbers |

## Try the prototype

The patch is for `monerod` at commit [83d90c7cc](https://github.com/monero-project/monero/commit/83d90c7cc).

```
git clone --recursive https://github.com/monero-project/monero && cd monero
git checkout 83d90c7cc && git submodule update --init --recursive
git submodule add https://github.com/tevador/hashwx external/hashwx
git -C external/hashwx checkout 74b567a31276a4c5d7cb232a5b7639467f49f961
git apply ../onion-stem/patches/six-relays/onion-stem.patch
make release-test
```

`monerod --onion-stem` turns it on. It needs other nodes that run it, so use a private test network. `sims/six-relays/small-net6.sh` starts one with 12 nodes. The older version is `patches/onion-stem.patch`.
