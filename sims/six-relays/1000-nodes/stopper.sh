#!/bin/bash
# On the server: 19 minutes before the end, stop the simulations themselves. Their start scripts then archive and pack the logs as usual.
until [ "$(date +%s)" -ge $(( $(cat /root/deadline) - 1140 )) ]; do sleep 5; done
for p in $(pgrep -x shadow); do kill -TERM $p; done; echo "$(date -u +%T) stopped the simulations"
