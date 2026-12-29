#!/bin/bash
# usage: check6.sh NAME...   What a finished six-relay trial did: wheels, routes, camps, fallbacks, and what the spies found out
cd "$(dirname "$0")/.."
for v in "$@"; do L=$(mktemp); cat sim/out/$v/daemon_logs/*/bitmonero.log | grep -a SIMTX > $L; echo "=== $v"
  for k in osend oexit odecoy odrop ogiveup ogivevia; do printf '%s %s  ' $k "$(grep -c "SIMTX $k " $L)"; done; echo
  echo "wheel used: $(grep 'SIMTX opick' $L | sed 's/.*<00> //; s/,.*//' | sort | uniq -c | tr '\n' ' ')"
  grep 'SIMTX oroute' $L | sed 's/.*<00> //' | awk -F, '{for(i=1;i<=NF;i++){z[i]+=($i~/^.0$/);s[i]+=($i~/^s/)};n++;H=NF}END{for(i=1;i<=H;i++)printf "hop %d: no tickets %d%%, spy %d%%\n",i,100*z[i]/n,100*s[i]/n}'
  echo "camps at the end (known, camp, spies in it): $(grep 'SIMTX ocamp' $L | sort -k2,2 | tail -40 | sed 's/.*<00> //' | sort | uniq -c | sort -rn | head -4 | tr '\n' ';')"
  rm $L; nice python3 spies-score6.py sim/out/$v 2>&1 | tail -8 & nice python3 onion_privacy6.py --draws 20 sim/out/$v & wait; done
