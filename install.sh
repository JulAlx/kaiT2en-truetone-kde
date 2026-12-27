#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 André Eikmeyer <andre.eikmeyer@kait2en.org>
# Copyright (C) 2026 Julian A. <46179911+JulAlx@users.noreply.github.com>
#
# Standalone build & install script for T2 TrueTone (KDE Plasma 6 & GNOME).
# Run as your normal user: ./install.sh (will invoke sudo only for install).
set -euo pipefail

APP_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)

if [[ $EUID -eq 0 ]]; then
    echo "error: run ./install.sh as your normal user (not root); it will call sudo for installation." >&2
    exit 1
fi

if ! ls /sys/bus/hid/devices/*:05AC:8262.* >/dev/null 2>&1; then
    echo "warning: Apple T2 ambient light sensor (05ac:8262) not currently detected in /sys/bus/hid/devices" >&2
fi

echo "==> Building T2 TrueTone (Rust daemon + GUI + KWin plugin)..."
make -C "$APP_DIR" build

echo "==> Installing system files (requires sudo)..."
sudo make -C "$APP_DIR" install

# On KDE Plasma 6, disable KWin's built-in automatic brightness on the internal
# panel so it does not compete with T2 TrueTone's auto-brightness curve.
if command -v kscreen-doctor >/dev/null 2>&1 && [[ "${XDG_CURRENT_DESKTOP:-}${XDG_SESSION_DESKTOP:-}" =~ [Kk][Dd][Ee]|[Pp]lasma ]]; then
    INTERNAL_OUT=$(kscreen-doctor -o 2>/dev/null \
        | sed 's/\x1b\[[0-9;]*m//g' \
        | awk '/^Output:/ { if ($3 ~ /^(eDP|LVDS)/) { print $3; exit } }' || true)
    if [[ -n "$INTERNAL_OUT" ]]; then
        if kscreen-doctor "output.${INTERNAL_OUT}.autoBrightness.disable" >/dev/null 2>&1; then
            echo "==> Disabled KDE built-in automatic brightness on ${INTERNAL_OUT}"
        fi
    fi
fi

echo "==> Reloading user systemd units..."
systemctl --user daemon-reload
if systemctl --user is-active --quiet t2-truetone.service; then
    systemctl --user restart t2-truetone.service
    echo "==> Restarted running t2-truetone.service"
else
    echo "==> Installed! Start it via the 'T2 TrueTone' app or run:"
    echo "    systemctl --user enable --now t2-truetone.service"
fi
