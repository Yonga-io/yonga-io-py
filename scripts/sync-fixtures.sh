#!/bin/sh
# Copies the canonical fixture set from yonga-js into fixtures/.
#
#   ./scripts/sync-fixtures.sh          copy
#   ./scripts/sync-fixtures.sh --check  fail if fixtures/ differs from yonga-js
#
# Source: $YONGA_JS_DIR, else ../yonga-io-js, else a shallow clone of
# github.com/kozmozio/yonga-io-js.
set -eu

cd "$(dirname "$0")/.."
SRC="${YONGA_JS_DIR:-../yonga-io-js}"
TMP=""
if [ ! -d "$SRC/fixtures" ]; then
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  git clone --quiet --depth 1 https://github.com/kozmozio/yonga-io-js.git "$TMP/yonga-io-js"
  SRC="$TMP/yonga-io-js"
fi

if [ "${1:-}" = "--check" ]; then
  if diff -r "$SRC/fixtures" fixtures >/dev/null; then
    echo "fixtures/ matches yonga-js"
  else
    diff -rq "$SRC/fixtures" fixtures || true
    echo "fixtures/ is out of date: run ./scripts/sync-fixtures.sh" >&2
    exit 1
  fi
else
  rm -rf fixtures
  cp -R "$SRC/fixtures" fixtures
  echo "Copied fixtures from $SRC"
fi
