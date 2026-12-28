# Onion stem for Monero

**Hide who sent a transaction from the very first node that sees it.** An onion-encrypted start in front of Dandelion++, using only Monero nodes and normal internet connections. No Tor, no I2P, no hard fork.

> **Draft and prototype. Do not use it with real money.** It runs in simulations only.

![A transaction's way through four relays](images/journey.gif)

## TL;DR

Today your node hands your transaction to one other node. If that node is a spy, it knows it came from you. No timer setting can fix that.

Here your node wraps the transaction in four layers of encryption first. The first relay knows you but not the transaction. The last one knows the transaction but not you. Then Dandelion++ takes over as it does today.

![How often spies name the right sender](images/results.png)

**With 49% spies, they named the sender 9.6% of the time instead of 44.1%.** That is real `monerod` code with 1,000 nodes, against spies that only watch.

| What it costs | |
|---|---|
| Wait until a transaction is public | typically 1 min 47 s, against about 1 s |
| Traffic of a node that relays, with 97% of nodes unreachable | about 95 GB per month, each way |
| Traffic of a node that does not | about 0.7 GB per month upload |

## Your transaction hides among decoys

![A transaction takes the place of a decoy](images/heartbeat.png)

## HashWX against spam

![Where HashWX is used](images/hashwx.png)

A relay cannot check a transaction that it cannot read, so spam must cost something. We use tevador's [HashWX](https://github.com/tevador/hashwx), the successor to Equi-X, which protects Tor's onion services. It is fast to check, and graphics cards gain little from it. A strong computer could still flood a single relay, so relays need limits per connection too. [Details](docs/proposal.md#48-limiting-abuse)

**HashWX and the limits are designed but not built yet.**

## What does not work yet

**The rule we want to meet: spies must never name you more often than with plain Dandelion++, whatever they do.** We have not shown that yet.

Known problems:

- **Relays that drop packets.** With 14% of relays dropping, every transaction still went out, but a typical one took 3 to 4 minutes, 1 in 10 fell back to plain Dandelion++, and the slowest took 23 minutes. Smart droppers have only been tried in a model. There, from 35% spies up, a single transaction was no safer than with Dandelion++. [Test 16](docs/simulations.md#16-when-to-replace-the-first-relay)
- **Many transactions from one sender.** Every result here looks at one transaction at a time. Spies that follow you for weeks will do better.
- **Being online.** If a transaction only ever appears while your node is on, that alone points at you over time. Decoys do not hide it.
- **Spam** has not been tested at all.
- **A few early users.** It only protects when most honest nodes relay. [Why](docs/proposal.md#7-deployment)
- **Fake relay keys.** The defence is designed but not built.

Not tested yet:

- **Delays.** Spies could hold packets back, or surround a relay with their own, to make one packet stand out.
- **Replayed and marked packets.** Relays reject both, but no attack has been simulated. A relay forgets what it has seen when it restarts.
- **Framing.** Spies could drop packets so that your node leaves an honest first relay for another one. The rule against it has only been tried in a model.
- **Several transactions at once.** They wait in line, one per 2 minutes, and we have not studied what the exits learn.
- **Going offline.** If your node stops before a transaction is public, nobody else can resend it. Saving it over a restart is not built.
- **An observer of the internet itself,** such as a large provider, is outside the goals.

## What is here

| | |
|---|---|
| [docs/proposal.md](docs/proposal.md) | The full design and analysis |
| [docs/simulations.md](docs/simulations.md) | Every simulation: why we ran it and what came out, also the bad news |
| [patches/](patches) | The `monerod` prototype |
| [sims/](sims) and [results/](results) | Scripts and numbers |

## Try the prototype

The patch is for `monerod` at commit [83d90c7cc](https://github.com/monero-project/monero/commit/83d90c7cc).

```
git clone --recursive https://github.com/monero-project/monero && cd monero
git checkout 83d90c7cc && git submodule update --init --recursive
git apply ../onion-stem/patches/onion-stem.patch
make release-test
```

`monerod --onion-stem` turns it on. It needs other nodes that run it, so use a private test network. `sims/small-net.sh` starts one with 10 nodes.
