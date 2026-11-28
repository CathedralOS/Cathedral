#!/usr/bin/env bash
# Execute the timer wake handoff in both Omega engines.
set -euo pipefail

CANARY_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OMEGA_BIN="${OMEGA_BIN:-$(command -v omega || true)}"
if [[ -z "$OMEGA_BIN" || ! -x "$OMEGA_BIN" ]]; then
    echo "error: set OMEGA_BIN to a compiler executable, or install omega on PATH" >&2
    exit 2
fi
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) target=linux_x86_64 ;;
    Linux-aarch64) target=linux_arm64 ;;
    Darwin-arm64) target=macos_arm64 ;;
    MINGW*-x86_64|MSYS*-x86_64) target=windows_x86_64 ;;
    *) echo "No native timer canary entry for this host" >&2; exit 2 ;;
esac

"$OMEGA_BIN" packages update --project "$CANARY_ROOT" --target "$target"
"$OMEGA_BIN" run --target "$target" "$CANARY_ROOT/build.omg"
mkdir -p "$CANARY_ROOT/build"
native_out="$(mktemp -d "$CANARY_ROOT/build/native-XXXXXXXX")"
trap 'rm -rf -- "$native_out"' EXIT
"$OMEGA_BIN" build --target "$target" --build-dir "$native_out" "$CANARY_ROOT/build.omg"
if [[ "$target" == windows_x86_64 ]]; then
    "$native_out/omega-program.exe"
else
    "$native_out/omega-program"
fi
echo "Cathedral timer wake publication and consumption passed"
