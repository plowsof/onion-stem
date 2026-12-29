#!/bin/bash
# usage: restart-net.sh x [NODES]   Restart node 1 five times: does it go back to the same first relay? Real nodes, each with its own IP address in its own /16.
# Needs no root: everything runs in a private user and network namespace, and is gone afterwards.
[[ $IN_NS ]] || { export IN_NS=1; exec systemd-run --user --scope -q -p MemoryMax=7G -p CPUQuota=200% unshare -Urnm --pid --fork --mount-proc --kill-child "$0" "$@"; }
W=$1; N=${2:-10}; HERE=$(cd "$(dirname "$0")" && pwd); M=${MONEROD:-$HERE/monero/build/bin/monerod}; T=${OUT:-$HERE/restart-net}
rm -rf "$T"/n* "$T"/wallet*; mkdir -p "$T"; mount -t tmpfs tmpfs /run
ip link add sw0 type bridge; ip addr add 10.200.0.1/8 dev sw0; ip link set sw0 up; ip link set lo up
PID=(); PEERS=(); for i in $(seq $N); do PEERS+=(--add-peer "10.$i.0.1:18080"); done
start() { local i=$1
    ip netns exec n$i "$M" --regtest --fixed-difficulty 1 --data-dir "$T/n$i" --non-interactive --no-igd --no-zmq --allow-local-ip \
        --p2p-bind-ip 10.$i.0.1 --p2p-bind-port 18080 --rpc-bind-ip 10.$i.0.1 --rpc-bind-port 18081 --confirm-external-bind --disable-dns-checkpoints --check-updates disabled \
        --out-peers 4 --db-sync-mode fastest --max-concurrency 1 "${PEERS[@]}" ${OPTIONS---onion-stem} \
        --log-level 0,net.p2p.onion:DEBUG,net.p2p.tx:DEBUG,net.cn:DEBUG,net.p2p:INFO,txpool:DEBUG,verify:DEBUG >> "$T/n$i.out" 2>&1 & PID[$i]=$!; }
for i in $(seq $N); do
    ip netns add n$i; ip link add v$i type veth peer name e0 netns n$i; ip link set v$i master sw0 up
    ip -n n$i addr add 10.$i.0.1/8 dev e0; ip -n n$i link set e0 up; ip -n n$i link set lo up
    start $i
done
outs() { curl -s -m 10 "http://10.1.0.1:18081/json_rpc" -d '{"jsonrpc":"2.0","id":"0","method":"get_connections"}' | jq -r '[.result.connections[]?|select(.incoming==false)|.address]|sort|join(" ")'; }
F="$T/n1/fake/onion_first_hop.txt"; sleep "${WARM:-140}"
for r in 0 1 2 3 4 5; do
  kill -INT ${PID[1]}; wait ${PID[1]} 2>/dev/null; [ -f "$F" ] || F=$(find "$T/n1" -name onion_first_hop.txt | head -1)
  echo "stop $r: saved first relay $(cat "$F" 2>/dev/null)"; [ $r = 5 ] && break
  if [ $r -ge 3 ] && [ -n "$F" ]; then for i in $(seq 2 $N); do [[ " $o " == *" 10.$i.0.1:18080 "* ]] || { echo "10.$i.0.1:18080" > "$F"; echo "  changed the file to 10.$i.0.1:18080, not one of its peers"; break; }; done; fi
  start 1; for t in $(seq 14); do sleep 1; o=$(outs); [ "$(wc -w <<< "$o")" -ge 4 ] && break; done; S=$(cat "$F"); [[ " $o " == *" $S "* ]] && echo "  start: connected to $o -> OK, saved relay is back" || echo "  start: connected to $o -> WRONG"; sleep 3
done
grep -h 'saved first hop' "$T/n1.out" | head -3; kill $(jobs -p); wait 2>/dev/null
