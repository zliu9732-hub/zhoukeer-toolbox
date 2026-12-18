#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if grep -Ei 'steamgriddb|游戏封面更换' "$ROOT"/main*.sh "$ROOT/core/gui.sh" "$ROOT/modules/plugin_store.sh" "$ROOT/modules/decky_bundle.sh" "$ROOT/scripts/sync_gitee_mirrors.sh" "$ROOT/scripts/mirror_gitee_assets.sh"; then
    echo 'FAIL: SteamGridDB retained in an install path' >&2
    exit 1
fi
echo 'PASS: SteamGridDB removed from install paths'
