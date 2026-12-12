#!/usr/bin/env bash
#
# gradlew_retry.sh — run ./gradlew with retry + backoff.
#
# These builds run Gradle with caching disabled (to avoid a corrupted-cache
# class of failure), so every job re-resolves plugins from plugins.gradle.org /
# Maven Central and is exposed to transient "HTTP 429 Too Many Requests" and
# flaky-network errors. Those are not build problems; they just need a retry.
#
# Run from the Gradle project directory (where ./gradlew lives), e.g.:
#   bash "$GITHUB_WORKSPACE/tools/backend-refresh/gradlew_retry.sh" zipRelease --console=plain
#
# Attempts: GRADLE_RETRY_MAX (default 5). Backoff: 30s, 60s, 90s, ...
#
set -uo pipefail

MAX=${GRADLE_RETRY_MAX:-5}
[ -x ./gradlew ] || { echo "::error::no ./gradlew in $(pwd)"; exit 1; }

n=0
while :; do
  n=$((n + 1))
  if ./gradlew "$@" --no-daemon; then
    exit 0
  else
    rc=$?
  fi
  if [ "$n" -ge "$MAX" ]; then
    echo "::error::gradlew $* failed after $n attempts (last exit $rc)"
    exit "$rc"
  fi
  wait=$((n * 30))
  echo "::warning::gradlew attempt $n/$MAX failed (exit $rc) — likely a transient 429/network error; retrying in ${wait}s"
  sleep "$wait"
done
