#!/bin/bash
# usage: start-trial.sh NAME...   Run sim/configs/trial-NAME.yaml in Docker with 2 CPUs and 6 GB. LIMIT= seconds per run.
cd "$(dirname "$0")/.."; exec docker run -d --rm --name onion-trial --cpus 2 --memory 6g --shm-size 2g --security-opt seccomp=unconfined --ulimit nofile=1048576:1048576 \
  -e LIMIT="${LIMIT:-2400}" -e BIN="${BIN:-/build/bin/monerod}" -v "$PWD/sim:/sim" -v "$PWD/sim/runs:/root/monerosim/archived_runs" -v "$PWD/monero-sim/build:/build:ro" onion-sim:latest bash -c "/sim/trial.sh $* > /sim/out/trial.log 2>&1"
