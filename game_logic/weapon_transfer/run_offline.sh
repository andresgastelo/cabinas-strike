#!/bin/sh
# Fixed Linux cloud suite. Never discover or run extra sources by glob.
set -eu
cd "$(dirname "$0")"
build=$(mktemp -d)
trap 'rm -f "$build/test" "$build/diagnostic"; rmdir "$build"' EXIT
for src in PendingLootTest.cpp WeaponTransferTest.cpp WeaponRequestTest.cpp \
           WeaponAmmoTest.cpp WeaponReplicaTest.cpp WeaponCommandTest.cpp \
           WeaponDeliveryTest.cpp AmmoDeliveryTest.cpp SlotReplicaTest.cpp VisibleAmmoTest.cpp PendingDropsTest.cpp DropRotationTest.cpp DropRecheckTest.cpp DropPlacementTest.cpp DropRetryTest.cpp DropLoadTest.cpp
do
    if g++ -std=c++17 -DNDEBUG -fsyntax-only "$src" 2>"$build/diagnostic"; then
        echo "$src accepted disabled assertions" >&2
        exit 1
    fi
    grep -q '#error Enable assertions' "$build/diagnostic" || {
        cat "$build/diagnostic" >&2
        exit 1
    }
    for mode in optimized ubsan; do
        case "$mode" in
            optimized) set -- -O2 ;;
            ubsan) set -- -O1 -fsanitize=undefined -fno-sanitize-recover=all ;;
        esac
        g++ -std=c++17 -Wall -Wextra -Werror -pedantic "$@" "$src" -o "$build/test"
        "$build/test"
        echo "PASS $src ($mode)"
    done
done
