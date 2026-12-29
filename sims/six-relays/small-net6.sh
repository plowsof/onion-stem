#!/bin/bash
# usage: small-net.sh WALLET_RPC [NODES]   A regtest network of real nodes, each with its own IP address in its own /16.
# Needs no root: everything runs in a private user and network namespace, and is gone afterwards.
[[ $IN_NS ]] || { export IN_NS=1; exec systemd-run --user --scope -q -p MemoryMax=7G -p CPUQuota=200% unshare -Urnm --pid --fork --mount-proc --kill-child "$0" "$@"; }
W=$1; N=${2:-10}; HERE=$(cd "$(dirname "$0")" && pwd); M=${MONEROD:-$HERE/monero/build/bin/monerod}; T=${OUT:-$HERE/small-net}
rm -rf "$T"/n* "$T"/wallet*; mkdir -p "$T"; mount -t tmpfs tmpfs /run
ip link add sw0 type bridge; ip addr add 10.200.0.1/8 dev sw0; ip link set sw0 up; ip link set lo up
PEERS=(); for i in $(seq $N); do PEERS+=(--add-peer "10.$i.0.1:18080"); done
for i in $(seq $N); do
    ip netns add n$i; ip link add v$i type veth peer name e0 netns n$i; ip link set v$i master sw0 up
    ip -n n$i addr add 10.$i.0.1/8 dev e0; ip -n n$i link set e0 up; ip -n n$i link set lo up
    ip netns exec n$i "$M" --regtest --fixed-difficulty 1 --data-dir "$T/n$i" --non-interactive --no-igd --no-zmq --allow-local-ip \
        --p2p-bind-ip 10.$i.0.1 --p2p-bind-port 18080 --rpc-bind-ip 10.$i.0.1 --rpc-bind-port 18081 --confirm-external-bind --disable-dns-checkpoints --check-updates disabled \
        --out-peers 4 --db-sync-mode fastest --max-concurrency 1 "${PEERS[@]}" ${OPTIONS---onion-stem} \
        --log-level 0,simtx:INFO,net.p2p.onion:DEBUG,net.p2p.tx:DEBUG,net.cn:DEBUG,net.p2p:INFO,txpool:DEBUG,verify:DEBUG > "$T/n$i.out" 2>&1 &
done
rpc() { curl -s -m 60 "http://10.$1.0.1:18081/json_rpc" -d "{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"$2\",\"params\":$3}"; }
wal() { curl -s -m 60 "http://10.200.0.1:18090/json_rpc" -d "{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"$1\",\"params\":$2}"; }
for t in $(seq 40); do sleep 1; [[ $(rpc $N get_info '{}' | jq .result.height) == 1 ]] && break; done
"$W" --rpc-bind-ip 10.200.0.1 --confirm-external-bind --rpc-bind-port 18090 --disable-rpc-login --wallet-dir "$T" --daemon-address 10.1.0.1:18081 --trusted-daemon --allow-mismatched-daemon-version --log-file "$T/wallet.log" > "$T/wallet.out" 2>&1 &
sleep 4; wal create_wallet '{"filename":"wallet","language":"English"}' >/dev/null; A=$(wal get_address '{"account_index":0}' | jq -r .result.address)
echo "wallet ${A:0:9}..."; rpc 1 generateblocks "{\"amount_of_blocks\":80,\"wallet_address\":\"$A\"}" | jq -c '.result.height // .'
sleep "${WARM:-65}"; for i in 1 2 $N; do rpc $i get_info '{}' | jq -c "[\"node $i\",.result.height,.result.outgoing_connections_count,.result.incoming_connections_count,.result.white_peerlist_size]"; done
wal refresh '{}' | jq -c .result
for k in $(seq "${TXS:-3}"); do echo "sent $(date +%T.%3N) $(wal transfer "{\"destinations\":[{\"amount\":100000000000,\"address\":\"$A\"}]}" | jq -c '.result.tx_hash // .error')"; done
sleep "${WAIT:-35}"
for i in $(seq $N); do echo "node $i pool $(curl -s -m 10 http://10.$i.0.1:18081/get_transaction_pool | jq '.transactions|length')"; done
