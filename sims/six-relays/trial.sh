#!/bin/bash
# In the container: unpack the package once, then run each named trial.
set -u; cd /root
[ -e /root/monerosim/run_sim.sh ] || tar -C / --no-same-owner --no-overwrite-dir -xf /sim/layer.tar
install -m 755 ${BIN:-/build/bin/monerod} /root/.monerosim/bin/monerod-onionsim; /root/.monerosim/bin/monerod-onionsim --version
ulimit -n "$(ulimit -Hn)"; ulimit -n
export MONEROSIM_READY_CHAIN=/root/ready MONEROSIM_SKIP_MONERO_CHECK=1; mkdir -p /sim/out; cd /root/monerosim
for v in "$@"; do
  date -u +%T; timeout ${LIMIT:-2400} ./run_sim.sh --config /sim/configs/trial-$v.yaml --no-monitor --no-build --run-dir-file /sim/out/$v.dir > /sim/out/$v.log 2>&1; echo "$v exit $?"
  R=$(cat /sim/out/$v.dir); rm -rf /sim/out/$v; mkdir -p /sim/out/$v; cp $R/shadow_agents.yaml /sim/out/$v/; [ -d $R/daemon_logs ] && cp -r $R/daemon_logs /sim/out/$v/ || for f in /tmp/monerosim-*trial-$v/monero-*/bitmonero.log; do mkdir -p /sim/out/$v/daemon_logs/$(basename $(dirname $f)); cp $f /sim/out/$v/daemon_logs/$(basename $(dirname $f))/; done; chmod -R a+rwX /sim/out
done; date -u +%T
