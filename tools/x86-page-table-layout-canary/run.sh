#!/usr/bin/env bash
# Compile Cathedral's pure x86 paging-word geometry without executing or
# granting any privileged operation.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CANARY_ROOT="$REPO_ROOT/tools/x86-page-table-layout-canary"
OMEGA_REPO="${OMEGA_REPO:-$REPO_ROOT/../Omega}"

run_omega() {
  if [[ -n "${OMEGA_BIN:-}" && -x "${OMEGA_BIN:-}" ]]; then
    "$OMEGA_BIN" "$@"
  elif command -v omega >/dev/null 2>&1; then
    omega "$@"
  elif [[ -x "$OMEGA_REPO/target/debug/omega" ]]; then
    "$OMEGA_REPO/target/debug/omega" "$@"
  elif command -v cargo >/dev/null 2>&1 && [[ -f "$OMEGA_REPO/Cargo.toml" ]]; then
    cargo run -q --manifest-path "$OMEGA_REPO/Cargo.toml" -p omega -- "$@"
  else
    echo "error: no 'omega' toolchain or sibling Omega workspace" >&2
    exit 2
  fi
}

run_omega run --psi-work-budget 100000000 "$CANARY_ROOT/check-schema/build.omg" < /dev/null
run_omega packages update --project "$CANARY_ROOT"
run_omega --check "$CANARY_ROOT/build.omg"

echo "Cathedral x86 page-table policy field source check passed; native geometry NOT MEASURED"
