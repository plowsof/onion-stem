# Short tests: old and new version against blocking spies

56 `monerod` nodes in Shadow, 84 transactions per network. The spies refuse every packet from or to an honest relay. Both versions ran in the same networks with the same spies. Tickets and puzzles are off.

## Round 1: worse than before

| Spies among open relays | | Before | First short tests |
|---|---|---:|---:|
| 12 of 39 | public | 84 of 84 | 82 of 84 |
| 12 of 39 | trusted camp after 20 min | 44 of 44 | 35 of 44 |
| 22 of 44 | public | 49 of 84 | **13 of 84** |
| 22 of 44 | trusted camp at the end | 21 of 34 | **0 of 34** |
| 22 of 44 | camp that is mostly spies | 1 | 0 |

Two of three [pass marks](pass-marks-1.md) missed. The reasons:

- Two thirds of the test packets compared a node's own peers with each other.
- Each result took 3 minutes.
- The second network was meant to have 49% spies. Rounding made it a tie, and no count can decide a tie.

## Round 2: repaired

Now one working pair of own peers is enough, and everyone else is tested between them. A result takes 90 s. Two networks each, added up:

| Spies among open relays | | Before | Short tests |
|---|---|---:|---:|
| 14 of 40 (35%) | public | 157 of 168 | **168 of 168** |
| 14 of 40 | trusted camp after 10 min | 44 of 84 | 34 of 84 |
| 14 of 40 | trusted camp after 20 min | 77 of 84 | 81 of 84 |
| 14 of 40 | trusted camp at the end | 84 of 84 | 82 of 84 |
| 21 of 44 (48%) | public | 111 of 168 | **168 of 168** |
| 21 of 44 | trusted camp after 20 min | 34 of 70 | **65 of 70** |
| 21 of 44 | trusted camp at the end | 57 of 70 | 66 of 70 |
| 21 of 44 | camp that is mostly spies | 1 | 0 |

Of the transactions sent at least 10 minutes before the end:

| Spies | | Before | Short tests |
|---|---|---:|---:|
| 35% | public within 10 min | 65 of 72 | 70 of 72 |
| 35% | sender named | 3 of 72 | 1 of 72 |
| 48% | public within 10 min | 33 of 72 | **72 of 72** |
| 48% | sender named | 4 of 72 | 0 of 72 |

All [pass marks](pass-marks-2.md) met but one: at 35%, two nodes had no trusted camp at the end.

## What this does not show

The networks are small and there are only two of each kind. A large network has more relays to test, so it takes longer: [`start-probe.py`](../../../sims/six-relays/start-probe.py) is a model of that. [`report-leak.py`](../../../sims/six-relays/report-leak.py) shows why relays do not report back to the sender.

Raw scores: [round 1](round-1.txt), [round 2](round-2.txt), made with [`camp-score.py`](../../../sims/six-relays/camp-score.py).
