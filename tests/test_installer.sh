#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
target=$(mktemp -d)
outside=$(mktemp -d)
target_link=$(mktemp -d)
trap 'rm -rf "$target" "$outside" "$target_link"' EXIT

installer="$root/scripts/install-agents.sh"
# This compatibility command reports status. Only the separately approved
# profile flow may write. Check the refusal code and the unchanged target.
status=0
sh "$installer" --target "$target" 2>"$target_link/refusal" || status=$?
[ "$status" -eq 2 ]
grep -q 'profiles install preview' "$target_link/refusal"
[ -z "$(ls -A "$target")" ]
sh "$installer" --check --target "$target" > "$target_link/missing"
[ "$(grep -c '^missing ' "$target_link/missing")" -eq 4 ]
[ -z "$(ls -A "$target")" ]
cp "$root"/agents/laneorchestrator-*.toml "$target/"
chmod 600 "$target"/*.toml
count=$(find "$target" -name 'laneorchestrator-*.toml' -type f | wc -l | tr -d ' ')
[ "$count" = 4 ]
sh "$installer" --check --target "$target" > "$target_link/current"
[ "$(grep -c '^unchanged ' "$target_link/current")" -eq 4 ]
printf 'name = "foreign"\n' > "$target/laneorchestrator-router.toml"
if sh "$installer" --check --target "$target" >"$target_link/conflict" 2>&1; then
  printf '%s\n' 'installer accepted a conflicting profile' >&2
  exit 1
fi
grep -q 'name = "foreign"' "$target/laneorchestrator-router.toml"
grep -q 'conflict .*laneorchestrator-router.toml' "$target_link/conflict"
cp "$root/agents/laneorchestrator-router.toml" "$target/"

rm "$target/laneorchestrator-sol-reviewer.toml"
ln -s "$outside/escaped-profile.toml" "$target/laneorchestrator-sol-reviewer.toml"
if sh "$installer" --check --target "$target" >"$target_link/conflict" 2>&1; then
  printf '%s\n' 'installer accepted a dangling profile symlink' >&2
  exit 1
fi
[ ! -e "$outside/escaped-profile.toml" ]
grep -q 'conflict .*laneorchestrator-sol-reviewer.toml' "$target_link/conflict"

ln -s "$outside" "$target_link/agents"
if sh "$installer" --check --target "$target_link/agents" >"$target_link/refusal" 2>&1; then
  printf '%s\n' 'installer accepted a symlinked target directory' >&2
  exit 1
fi
grep -q 'symbolic links' "$target_link/refusal"
[ -z "$(find "$outside" -type f -name 'laneorchestrator-*.toml' -print -quit)" ]
printf 'installer fixture passed\n'
