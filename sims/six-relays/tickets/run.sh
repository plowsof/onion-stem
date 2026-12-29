#!/bin/bash
# 3 monerods with --onion-stem on a private regtest chain, P2Pool on node A only. A and B connect to each other, C only to B.
# Each node has its own loopback address: monerod opens one connection per address.
# Everything stops by itself after ${2:-15} minutes. usage: run.sh THREADS MINUTES
cd "$(dirname "$0")"; D=$(pwd); M=../monero/build/bin/monerod; END=$((${2:-15} * 60))
mkdir -p a b c pool api
node() { # name ip p2p rpc extra...
  local n=$1 ip=$2 p=$3 r=$4; shift 4
  timeout $END nice $M --regtest --keep-fakechain --fixed-difficulty 20000 --data-dir $n --p2p-bind-ip $ip --p2p-bind-port $p --rpc-bind-port $r \
    --allow-local-ip --max-connections-per-ip 5 --no-igd --non-interactive --disable-rpc-ban --onion-stem --log-file $n/log --log-level 0,net.p2p.onion:DEBUG "$@" > $n.out 2>&1 &
  echo $! > $n.pid
  for i in $(seq 60); do curl -s -m 2 127.0.0.1:$r/get_info | grep -q height && return; sleep 1; done; echo "$n did not start"; }
node a 127.0.0.1 38080 38081 --zmq-rpc-bind-port 38082 --zmq-pub tcp://127.0.0.1:38083 --onion-p2pool-api $D/api --add-exclusive-node 127.0.0.2:38180
node b 127.0.0.2 38180 38181 --zmq-rpc-bind-port 38182 --add-exclusive-node 127.0.0.1:38080
node c 127.0.0.3 38280 38281 --zmq-rpc-bind-port 38282 --add-exclusive-node 127.0.0.2:38180
timeout $END python3 pass.py > pass.out 2>&1 & echo $! > pass.pid
echo '{"name":"relaytest","password":"x","block_time":10,"min_diff":'${MINDIFF:-100000}',"pplns_window":2160,"uncle_penalty":20}' > side.json
timeout $END nice systemd-run --user --scope -q -p MemoryMax=3G ~/p2pool --host 127.0.0.1 --rpc-port 38091 --zmq-port 38083 \
  --wallet $(cat address) --sidechain-config side.json --data-dir pool --data-api $D/api --light-mode --p2p 127.0.0.1:38089 \
  --stratum 127.0.0.1:38333 --no-dns --no-igd --merge-mine 127.0.0.1:38081 relay --start-mining ${1:-1} --loglevel 3 < /dev/null > pool.out 2>&1 &
echo $! > pool.pid
