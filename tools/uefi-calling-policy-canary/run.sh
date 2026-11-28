#!/usr/bin/env bash
# Exercise the production UEFI policies on a hosted Linux x86-64 target.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
project="$root/tools/uefi-calling-policy-canary"
omega_repo="${OMEGA_REPO:-$root/../Omega}"
if [[ -n "${OMEGA_BIN:-}" ]]; then
  compiler=("$OMEGA_BIN")
elif [[ -x "$omega_repo/target/debug/omega" ]]; then
  compiler=("$omega_repo/target/debug/omega")
elif command -v omega >/dev/null 2>&1; then
  compiler=(omega)
else
  compiler=(mbx run --locked --manifest-path "$omega_repo/Cargo.toml" -p omega --)
  cd "$omega_repo"
fi

mkdir -p "$root/build"
artifacts="$(mktemp -d "$root/build/uefi-policy.XXXXXXXX")"
trap 'rm -rf "$artifacts"' EXIT
"${compiler[@]}" packages update --target linux_x86_64 --project "$project"
"${compiler[@]}" build --target linux_x86_64 --build-dir "$artifacts" "$project/build.omg"
"$artifacts/omega-program"
echo "PASS UEFI calling policies on native Linux x86-64"
"${compiler[@]}" run --target linux_x86_64 "$project/build.omg"
echo "PASS UEFI calling policies on Psi"
