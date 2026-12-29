#!/bin/bash
# On the server: if a run was stopped by the time limit before its logs were archived, save them anyway and pack them.
until [ "$(date +%s)" -ge $(( $(cat /root/deadline) - 840 )) ] || [ -e /root/onion/CHAIN_DONE ]; do sleep 5; done
for f in /root/onion/big/*.yaml; do a=$(basename "$f" .yaml); [ -s /root/onion/$a.sha256 ] && continue
  ( R=$(cat /root/onion/$a.dir); T=/tmp/monerosim-$(basename "$R"); for i in $(seq 24); do pgrep -f "big/$a.yaml" > /dev/null || break; sleep 2; done
    [ -s /root/onion/$a.sha256 ] && exit; pgrep -f "reduce.sh $a" > /dev/null && exit
    if [ ! -d "$R/daemon_logs" ] && [ -d "$T" ]; then mkdir "$R/daemon_logs"; mv "$T"/monero-* "$R/daemon_logs/"; fi
    /root/onion/reduce.sh $a && echo "$(date -u +%T) rescued $a" ) & done; wait; echo "$(date -u +%T) rescue finished"
