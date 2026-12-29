#!/bin/bash
# All onion, levin and p2p tests, the onion ones four times. Prints ALL_TESTS_OK only if nothing failed.
cd /root/src/monero/build/tests/unit_tests || exit 1; T=./unit_tests; D="--data-dir ../../../tests/data"
for i in 1 2 3 4; do timeout 300 $T $D --gtest_filter='onion_stem*:onion_ticket*' > /root/t-onion$i.log 2>&1 & done; timeout 600 $T $D --gtest_filter='levin*:node_server*' > /root/t-levin.log 2>&1 & wait
grep -hE '^\[  (PASSED|FAILED)|Failure' /root/t-*.log; [ "$(grep -l '^\[  PASSED' /root/t-*.log | wc -l)" = 5 ] && ! grep -q 'FAILED' /root/t-*.log && echo ALL_TESTS_OK
