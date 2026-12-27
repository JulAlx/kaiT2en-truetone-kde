#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Julian A. <46179911+JulAlx@users.noreply.github.com>
#
# Builds Fedora RPMs (t2-truetone + t2-truetone-kwin) into dist/.
# Pass --offline to build using the local Cargo cache without network access.
set -euo pipefail

ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
SPEC="$ROOT_DIR/packaging/rpm/t2-truetone.spec"
NAME="t2-truetone"
VERSION=$(awk '/^Version:/ { print $2; exit }' "$SPEC")
OUT_DIR="$ROOT_DIR/dist"

RPMBUILD_ARGS=()
if [[ "${1:-}" == "--offline" ]]; then
    RPMBUILD_ARGS+=(--define "cargo_offline 1")
fi

TOPDIR=$(mktemp -d /tmp/t2-truetone-rpmbuild.XXXXXX)
trap 'rm -rf "$TOPDIR"' EXIT
mkdir -p "$TOPDIR"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS,tmp}

echo "==> Creating source tarball ${NAME}-${VERSION}.tar.gz..."
tar -czf "$TOPDIR/SOURCES/${NAME}-${VERSION}.tar.gz" \
    --exclude='.git' \
    --exclude='target' \
    --exclude='kwin-plugin/build' \
    --exclude='dist' \
    --transform "s,^\.,${NAME}-${VERSION}," \
    -C "$ROOT_DIR" .

cp "$SPEC" "$TOPDIR/SPECS/"

echo "==> Running rpmbuild..."
rpmbuild -ba \
    --define "_topdir $TOPDIR" \
    --define "_tmppath $TOPDIR/tmp" \
    "${RPMBUILD_ARGS[@]}" \
    "$TOPDIR/SPECS/${NAME}.spec"

mkdir -p "$OUT_DIR"
find "$TOPDIR/RPMS" "$TOPDIR/SRPMS" -name '*.rpm' -exec cp -v {} "$OUT_DIR/" \;

echo "==> Built RPMs in $OUT_DIR:"
ls -lh "$OUT_DIR"/*.rpm
