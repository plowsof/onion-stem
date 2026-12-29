# 1,000 nodes, the same 96 spies of 196 open relays (49%), one network, 29 Dec 2026
98 txs of 50 honest senders, sent from minute 30 to 46, 10 minutes to become public. Brackets: 95% range by drawing senders again.
| version | spies | public in 10 min | named | at worst (stuck behind a spy counts as named) | typical wait |
|---|---|---|---|---|---|
| Dandelion++ | watch | 100% | 40.8% (31-53) | 40.8% | 1 s |
| 6 relays | watch | 100% | 3.1% (0-6) | 3.1% | 68 s |
| 8 relays | watch | 100% | 2.0% (0-5) | 2.0% | 68 s |
| 6 relays | block | 51% (41-63) | 5.1% (1-10) | 32.7% (20-46) | 84 s |
| 6 relays + tickets | block | 54% (42-67) | 4.1% (1-8) | 40.8% (28-55) | 91 s |
| 8 relays | block | 9% (3-17) | 0% | 41.8% (28-56) | 287 s |
Given 16.6 min: public 83 / 86 / 52%; named in the end 14 / 15 / 14 of 98 (many by plain Dandelion++ after the onion gave up).
6 relays, blocked, sender already had 20+ trusted relays: 31 of 38 in 10 min, 38 of 38 in 16.6 min, 3 named. Sender with none: 19 of 60, 43 of 60, 11 named.
Nodes without any trusted relay at minutes 30/45/55: 6 relays 77/52/39%, 8 relays 97/92/88%, tickets 77/51/34%. Spies in the lists about 13%.
Pass marks: 1 met (6 against 8 cannot be told apart); 2 not shown (8 relays one point above Dandelion++, all ranges overlap); 3 (90% of txs sent at least 20 min before the end are public): 6 relays 73 of 85 = 86%, missed; 6 relays + tickets 77 of 81 = 95%, met; 8 relays 88 of 129 = 68%, missed; 4 met; 5 no first hop changed with 6, but 11 of 1,000 nodes changed theirs with 8 relays and watching spies, cause not looked at.
Limits: one network; blocking of Dandelion++ itself not simulated; nodes only 30 min old; watch-tick6, watch-tick8, block-tick8, watch-addr10 not run.
