#!/bin/bash
# Double-click to start AI Pulse on a Mac. (It also works on Linux.)
# The first start downloads what it needs into the .runtime folder next to this one.
# Nothing is installed anywhere else on the computer.

UV_VERSION="0.11.32"

fail() {
  echo
  echo "  $1"
  echo
  [ -t 0 ] && read -r -p "  Press Return to close this window. "
  exit 1
}

cd "$(dirname "$0")/.." || fail "Couldn't open the AI Pulse folder."
[ -f backend/pyproject.toml ] || fail "Some files are missing. Please download AI Pulse again."

RUNTIME="$PWD/.runtime"
UV="$RUNTIME/uv-$UV_VERSION/uv"
export UV_CACHE_DIR="$RUNTIME/cache"
export UV_PYTHON_INSTALL_DIR="$RUNTIME/python"
export UV_PROJECT_ENVIRONMENT="$RUNTIME/env"
export UV_PYTHON_PREFERENCE="only-managed"
export UV_NO_PROGRESS=1

if [ ! -x "$UV" ]; then
  case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) NAME="uv-aarch64-apple-darwin" SUM="ed336d0ba49db8ef89b2b41fffa372ce63bd032f22a56f001c265891aec32829" ;;
    Darwin-x86_64) NAME="uv-x86_64-apple-darwin" SUM="77f5ca26c0de20e992a3677a174fe1121ee25c36f9b1434a863f75bf077a05eb" ;;
    Linux-x86_64) NAME="uv-x86_64-unknown-linux-gnu" SUM="aab924fd522efd06f1c5f3b93a243864fc453132c94b2dc49f1371b528a4b967" ;;
    Linux-aarch64) NAME="uv-aarch64-unknown-linux-gnu" SUM="4d4fa08d95b06642e5800df6a22bd71455f23f988269e18da2847971d8c0bf31" ;;
    *) fail "Sorry, AI Pulse doesn't support this kind of computer yet." ;;
  esac

  echo
  echo "  Getting AI Pulse ready. This only happens once and may take a few minutes."
  TMP="$RUNTIME/download"
  rm -rf "$TMP" && mkdir -p "$TMP" || fail "Couldn't write to the AI Pulse folder. Try moving it to your Documents folder."
  curl -fsSL --retry 3 -o "$TMP/uv.tar.gz" \
    "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/$NAME.tar.gz" ||
    fail "Couldn't download what AI Pulse needs. Check your internet connection and try again."

  if command -v shasum >/dev/null; then
    ACTUAL="$(shasum -a 256 "$TMP/uv.tar.gz")"
  else
    ACTUAL="$(sha256sum "$TMP/uv.tar.gz")"
  fi
  [ "${ACTUAL%% *}" = "$SUM" ] || fail "The download was damaged. Please try again."

  tar -xzf "$TMP/uv.tar.gz" -C "$TMP" || fail "Couldn't unpack the download. Please try again."
  mkdir -p "$(dirname "$UV")" && mv "$TMP/$NAME/uv" "$UV" || fail "Couldn't finish setting up. Please try again."
  rm -rf "$TMP"
fi

cd backend || fail "Some files are missing. Please download AI Pulse again."
"$UV" sync --quiet --frozen --no-dev ||
  fail "Couldn't finish setting up. Check your internet connection and try again."
"$UV" run --quiet --frozen --no-dev --no-sync python -m app "$@" ||
  fail "AI Pulse stopped unexpectedly. Please try starting it again."
