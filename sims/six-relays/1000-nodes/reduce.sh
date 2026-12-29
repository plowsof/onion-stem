#!/bin/bash
# usage: reduce.sh NAME   Keep only what the scoring reads from one finished run, then remove its raw logs.
set -e; a=$1; R=$(cat /root/onion/$a.dir); case "$R" in /root/monerosim/archived_runs/?*) ;; *) exit 1;; esac
L=$R/daemon_logs; K=/root/onion/keep/$a; rm -rf "$K"; mkdir -p "$K/daemon_logs"; cp "$R/shadow_agents.yaml" "$K/"; [ -d "$L" ]
export K; ls "$L" | xargs -P 16 -I{} sh -c 'mkdir -p "$K/daemon_logs/{}"; awk '"'"'/SIMTX (osend|oin|ofwd|oexit|odecoy|ogiveup|ogivevia|odrop|stem|ocamp|oroute|opick) / || /RPC.*added to pool/ || /using another one/ {print; next} /SIMTX ann </ {match($0, /SIMTX ann <[0-9a-f]+>/); k = substr($0, RSTART, RLENGTH); if (n[k]++ < 3) print}'"'"' "'"$L"'/{}/bitmonero.log" > "$K/daemon_logs/{}/bitmonero.log"'
[ "$(ls "$K/daemon_logs" | wc -l)" = "$(ls "$L" | wc -l)" ]
cp "$R/memory_samples.csv" "$K/" 2>/dev/null || true
tar -C /root/onion/keep -czf /root/onion/$a.tar.gz.new "$a"; mv /root/onion/$a.tar.gz.new /root/onion/$a.tar.gz; (cd /root/onion && sha256sum $a.tar.gz > $a.sha256); rm -rf "$L" "$K"
