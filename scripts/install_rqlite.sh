#!/usr/bin/env bash
# Idempotent: downloads pinned rqlite binary into <repo>/bin/rqlited.
set -euo pipefail

VERSION="v10.1.0"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BIN_DIR="${REPO_ROOT}/bin"
TARGET="${BIN_DIR}/rqlited"

if [[ -x "${TARGET}" ]]; then
    echo "rqlited already present at ${TARGET}"
    exit 0
fi

OS="$(uname -s | tr '[:upper:]' '[:lower:]')"
ARCH="$(uname -m)"
case "${ARCH}" in
    x86_64)  ARCH="amd64" ;;
    aarch64|arm64) ARCH="arm64" ;;
    *) echo "unsupported arch: ${ARCH}" >&2; exit 1 ;;
esac

ASSET="rqlite-${VERSION}-${OS}-${ARCH}.tar.gz"
URL="https://github.com/rqlite/rqlite/releases/download/${VERSION}/${ASSET}"
TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT

echo "downloading ${URL}"
curl -fSL "${URL}" -o "${TMP}/${ASSET}"
tar -xzf "${TMP}/${ASSET}" -C "${TMP}"
mkdir -p "${BIN_DIR}"
mv "${TMP}/rqlite-${VERSION}-${OS}-${ARCH}/rqlited" "${TARGET}"
mv "${TMP}/rqlite-${VERSION}-${OS}-${ARCH}/rqlite" "${BIN_DIR}/rqlite"
chmod +x "${TARGET}" "${BIN_DIR}/rqlite"
echo "installed ${TARGET}"
