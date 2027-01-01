#!/bin/sh
# Linux cloud only. Argument is the reviewed inventory branch's weapon_transfer directory.
set -eu
inventory=$(realpath "${1:?Supply the inventory header directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -f "$work"/*.h "$work"/*.cpp "$work/test"; rmdir "$work"' EXIT
for header in WeaponTransfer.h WeaponReplica.h PendingLoot.h SlotReplica.h; do
    cp "$inventory/$header" "$work/"
done
cp ../WeaponSupply.h SupplyPickup.h SupplyPickupTest.cpp SupplyLoot.cpp SupplyRaceTest.cpp "$work/"
cd "$work"
for src in SupplyPickupTest.cpp SupplyLoot.cpp SupplyRaceTest.cpp; do
    for mode in optimized ubsan; do
        case "$mode" in
            optimized) set -- -O2 ;;
            ubsan) set -- -O1 -fsanitize=undefined -fno-sanitize-recover=all ;;
        esac
        g++ -std=c++17 -Wall -Wextra -Werror -pedantic "$@" "$src" -o test
        ./test
        echo "PASS $src ($mode)"
    done
done
