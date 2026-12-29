#!/bin/bash
# On the rented machine: build, run the tests, five small networks, then ten runs of 1,000 nodes at once. Stops and waits for help if a step fails.
finish() { touch /root/CHAIN_DONE /root/onion/CHAIN_DONE; }; trap finish EXIT
t() { echo "$(date -u +%T) $1"; }; left() { echo $(( $(cat /root/deadline) - $(date +%s) )); }
hold() { t "HOLD: $1"; for ((i = 0; i < 150; i++)); do [ -e /root/GO ] && { rm /root/GO; return; }; sleep 10; done; t "nobody came"; exit 1; }
ulimit -n "$(ulimit -Hn)"; N=$(nproc)
until [ -e /root/SRC_OK ]; do sleep 2; done; t "installing"; /root/sim/package/deps.sh build > /root/deps.log 2>&1 || hold "packages failed"
/root/install2.sh > /root/install.log 2>&1 & I=$!
build() { mkdir -p $1/b_$2 && cd $1/b_$2 && cmake -DCMAKE_BUILD_TYPE=Release -DARCH=x86-64 -DMANUAL_SUBMODULES=1 -DBUILD_TESTS=$3 -DCMAKE_CXX_FLAGS="$4" .. && make -j$((N / 4)) $5; }
one_build() { build "$@" > /root/build-$2.log 2>&1 && t "built $2" || { t "BUILD FAILED $2"; touch /root/BUILD_BAD; }; }
S=/root/src; ln -s b_main $S/monero/build
until_ok() { while :; do rm -f /root/BUILD_BAD; one_build $S/monero main ON "" "daemon unit_tests" & a=$!; for h in 6 8 10; do one_build $S/monero-sim h$h OFF "-DSIM_HOPS=$h" daemon & b="$b $!"; done; wait $a $b; [ -e /root/BUILD_BAD ] || return; hold "build failed"; done; }
until_ok; while :; do /root/onion/tests.sh > /root/onion/tests.txt 2>&1; tail -12 /root/onion/tests.txt; grep -q ALL_TESTS_OK /root/onion/tests.txt && break; hold "tests failed"; until_ok; done; t "tests passed"
wait $I; grep -q INSTALL_OK /root/install.log || hold "install failed"
for h in 6 8 10; do install -m 755 $S/monero-sim/b_h$h/bin/monerod /root/.monerosim/bin/monerod-onionsim$h; /root/.monerosim/bin/monerod-onionsim$h --version | head -1; done; (cd /root/.monerosim/bin; sha256sum monerod-onionsim*)
sysctl -qw vm.swappiness=5; swapon --show | grep -q /swapfile || { fallocate -l 40G /swapfile && chmod 600 /swapfile && mkswap /swapfile > /dev/null && swapon /swapfile; }
(while sleep 60; do echo "$(date -u +%T) $(free -g | awk 'NR==2{print $3, $7}') $(df -BG --output=avail / | tail -1)"; done >> /root/mem.log) &
export MONEROSIM_READY_CHAIN=/root/ready MONEROSIM_SKIP_MONERO_CHECK=1; cd /root/monerosim
one() {
  taskset -cp "$2" $BASHPID > /dev/null; timeout -k 30 $(( $(left) - 900 )) ./run_sim.sh --config /root/onion/$3/$1.yaml --ksm --no-monitor --no-build --run-dir-file /root/onion/$1.dir > /root/onion/$1.log 2>&1; t "$1 exit $?"
  /root/onion/reduce.sh $1 >> /root/onion/reduce.log 2>&1; t "$1 packed $?"
}
t "small networks"; i=0; p=; for a in $(ls /root/onion/small | sed s/.yaml//); do one $a $((i*N/5))-$((i*N/5+N/5-1)) small & p="$p $!"; i=$((i+1)); sleep 3; done; wait $p; t "SMALL DONE"
hold "look at the small networks"
t "networks of 1,000 nodes"; i=0; p=; s=$((N/$(ls /root/onion/big | wc -l))); for a in $(ls /root/onion/big | sed s/.yaml//); do one $a $((i*s))-$((i*s+s-1)) big & p="$p $!"; i=$((i+1)); sleep 20; done; wait $p; t "chain done"
