# Onion stem for Monero

**Hide who sent a transaction from the very first node that sees it.** An onion-encrypted start in front of Dandelion++, using only Monero nodes and normal internet connections. No Tor, no I2P, no hard fork.

> **Draft and prototype. Do not use it with real money.** It runs in simulations only.
>
> **The prototype now has six relays, P2Pool tickets and HashWX puzzles: [docs/six-relays.md](docs/six-relays.md).** The 1,000-node results on this page and the [proposal](docs/proposal.md) are from the older version with four relays.

## The biggest open problem: miners would have to show themselves

The prototype picks three of the six relays by P2Pool mining. For that, a relay publishes its address together with proof of how much was mined for it.

- **Who wants that?** Today a pool, or a P2Pool peer that watches closely, may know that an address mines. With our tickets everyone would, with proof and a rough amount. The wallet and the payouts stay hidden.
- **If honest miners stay away, spies can take over the wheel.** It starts at 100 tickets a day, which takes only about 12 kH/s, one or two strong computers. We have not tested a network where mostly spies mine.

**What we are considering:** pick relays by address only, so that nobody has to mine, and keep mining as an optional extra. That protects less: in a simple model, spies with 49% of the relays but no mining named 4.5% of senders instead of 0.1%. A miner could also mine for a relay on another server, so that only the server's address is public. That is not built.

## How it works

![A transaction's way through six relays](images/journey.gif)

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

The six-relay version has only run in small networks so far: typically 75 s until a transaction is public. [Results](docs/six-relays.md#results-so-far)

## Why six relays?

![More relays hide the sender better, short waits save time, but each relay is another place for a blocking spy](images/hops.png)

We started with 3, went to 4, and then to 6 with shorter waits. Against spies who only watch, more is always better. Each extra relay also costs traffic, a puzzle, and one more place where a spy can block. Once a node knows which relays pass packets on, blocking matters much less. [Numbers](results/six-relays/hops.txt), [model](sims/six-relays/hops.py)

## P2Pool mining picks the hops

![Relays earn tickets by mining, and the tickets decide how often the wheel picks them](images/picks.gif)

Anyone can start many fake relays, so half of the route goes by mining. A relay mines with its own P2Pool and earns tickets, and more tickets mean a bigger slice of the wheel. Two hops go by address instead, so mining alone is not enough either. Hop 1 is the peer your node always keeps. P2Pool itself is not changed. **This has a [big open problem](#the-biggest-open-problem-miners-would-have-to-show-themselves).**

The proof format of our tickets is based on sech1's zero-fee transaction design. sech1 has not reviewed it.

## Your transaction hides among decoys

![A transaction takes the place of a decoy](images/heartbeat.png)

## HashWX against spam

![Where HashWX is used](images/hashwx.png)

A relay cannot check a transaction that it cannot read, so spam must cost something. We use tevador's [HashWX](https://github.com/tevador/hashwx), the successor to Equi-X, which protects Tor's onion services. It is fast to check, and graphics cards gain little from it. A strong computer could still flood a single relay, so relays need limits per connection too. [Details](docs/proposal.md#48-limiting-abuse)

**It is in the prototype.** Relays check the puzzles only when they are busy. A spam attack has not been simulated.

## What this builds on

The packet format is based on [Sphinx](https://cypherpunks.ca/~iang/pubs/Sphinx_Oakland09.pdf) by George Danezis and Ian Goldberg (2009). Lightning uses a format derived from Sphinx for its payments too ([lightning-onion](https://github.com/lightningnetwork/lightning-onion)). We share no code with it. [What we learned from Lightning](docs/proposal.md#66-lessons-from-lightning)

We [changed some parts](docs/proposal.md#44-packet-format), so Sphinx's security proof does not simply carry over. Our version has not been reviewed by anyone outside.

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
