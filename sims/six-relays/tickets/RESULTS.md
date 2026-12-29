# Local test: P2Pool + 3 nodes (29 Dec 2026)

Private regtest chain, fixed difficulty 20000. P2Pool v4.14 unmodified, light mode, 1 thread, on node A only.
monerod gives P2Pool the ticket jobs itself (`--merge-mine 127.0.0.1:<rpc> relay`); pass.py only renames the network
for P2Pool's normal RPC. A and B connect to each other, C only to B. Ticket difficulty 5000, sharing every 20 s.

Run 1 (P2Pool share difficulty 100000): 2 tickets mined on A, both reached B, then C through B.
Every node checked them fully (RandomX included): 0 refused. No share in the run.

Run 2 (share difficulty 10000): one solution was also a P2Pool share. monerod refused it and dropped its job.
A ticket from the same job, stored 2 s earlier, was removed with it before the one-minute hold ended, so it was
never shared.

Logs: run1/, run2/. Start again with `run.sh THREADS MINUTES` (MINDIFF=... for the share difficulty).
