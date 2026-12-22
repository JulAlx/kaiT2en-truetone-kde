# T2 TrueTone for KDE Plasma (and GNOME)

Ambient white-point adaptation (**True Tone**), scheduled **Evening Mode**, and macOS-style learning **Auto Brightness** for Apple T2 Macs running Linux on **KDE Plasma 6 (KWin Wayland)** — while keeping full backwards compatibility with **GNOME (Mutter)**.

Based on upstream [`t2-truetone`](https://github.com/kaiT2en/KaiT2en-Fedora) by André Eikmeyer ([KaiT2en-Fedora](https://kait2en.org)), ported to KDE Plasma 6 with a native KWin color-pipeline plugin and automatic rebuild automation across KWin updates.

---

## How It Works on KDE Plasma 6

| Feature | How it integrates with KDE Plasma 6 |
| :--- | :--- |
| **Ambient Light Sensor** | Reads the T2 HID sensor (`05ac:8262`) directly via `hidraw` (`HIDIOCGINPUT`) for illuminance (lux), CCT, and CIE `x, y` chromaticity, filtered through a 5-sample (~2.5 s) rolling median to reject transient low-light sensor noise. |
| **True Tone White Point** | Runs the full 2D CIELAB / Bradford chromatic adaptation model at 10 Hz — with smooth low-light blending across the dim-room boundary (`1.5–5.0 lx` / `5500–6500 K`) to prevent sudden white-point flips — and sends linear RGB gains `[r, g, b]` to a lightweight KWin C++ plugin (`t2truetone_kwin.so`), which calls `KWin::BackendOutput::setChannelFactors()` on the **internal panel only**, composing cleanly with ICC profiles, wide gamut, and HDR. |
| **Night Light Handoff** | Inhibits KDE's built-in Night Light via `org.kde.KWin.NightLight.inhibit()` while active; if the daemon stops or crashes, KWin automatically releases the inhibition and resets channel factors to `(1, 1, 1)`. |
| **Auto Brightness** | Uses PowerDevil's `org.kde.ScreenBrightness` D-Bus API (`SetBrightnessWithContext` with `SuppressIndicator` so no OSD pops up, while keeping Plasma's brightness slider synced without any shell extension). Automatically disables KDE's built-in `autoBrightness` on the internal panel via `kscreen-doctor` (and restores it when stopped), and watches `BrightnessChanged` `source_client_context` so manual hotkey/slider adjustments pause automation and teach the curve while ignoring idle dimming (`DimDisplay`). |
| **KWin Update Automation** | A `systemd.path` watcher + pre-display-manager boot service automatically rebuilds `t2truetone_kwin.so` (~2 seconds) whenever Fedora updates `kwin` / `kwin-devel`. |

---

## Prerequisites (Fedora KDE / KaiT2en)

Install the complete build dependencies (including every CMake dependency required by `KWinConfig.cmake` on a clean Fedora KDE install):

```bash
sudo dnf install \
  cargo rust gcc gcc-c++ pkgconf-pkg-config \
  gtk4-devel libadwaita-devel \
  cmake ninja-build extra-cmake-modules \
  kwin-devel qt6-qtbase-devel qt6-qtbase-private-devel qt6-qtdeclarative-devel \
  kf6-kconfig-devel kf6-kcoreaddons-devel kf6-kwindowsystem-devel \
  wayland-devel libepoxy-devel libdrm-devel vulkan-loader-devel vulkan-headers
```

> **Note:** Keep `kwin-devel` and the CMake/Qt6/KF6 dev packages installed so the automatic rebuild service can recompile `t2truetone_kwin.so` whenever Fedora updates KWin. (If you install via the `t2-truetone-kwin` RPM below, `dnf` pulls all of these in automatically.)

---

## Quick Install

Clone this repository and run the installer as your normal user (it builds unprivileged and only prompts for `sudo` during installation):

```bash
git clone https://github.com/JulAlx/kaiT2en-truetone-kde.git
cd kaiT2en-truetone-kde
./install.sh
```

Or run the Makefile steps manually:

```bash
make build
sudo make install
systemctl --user daemon-reload
```

### Starting T2 TrueTone

Open the **T2 TrueTone** application from your application launcher and click **Start**, or enable the user service from the terminal:

```bash
systemctl --user enable --now t2-truetone.service
```

> On a freshly installed KDE session, the daemon automatically asks KWin to load `t2truetone_kwin` via `org.kde.KWin.Plugins.LoadPlugin`, so you normally do **not** need to log out or reboot.
>
> **Note on KDE Night Light toast:** When `t2-truetone.service` starts, KDE Plasma shows a brief *"Night Light Suspended / Disabled"* notification — this is normal and means True Tone has cleanly inhibited KDE's built-in Night Light so the two don't conflict. Stopping `t2-truetone` restores KDE Night Light automatically. If you use `t2-truetone`'s built-in **Evening Mode** instead, you can switch KDE Night Light off in *System Settings → Display & Monitor → Night Light* to silence the login notification.

---

## Automatic Rebuilds After KWin Updates (DKMS-Style Automation)

KWin binary plugins embed the exact KWin release string (`org.kde.kwin.PluginFactoryInterface<version>`), so `t2truetone_kwin.so` must be recompiled whenever `kwin` is updated.

`sudo make install` installs and enables two system units automatically:

1. **`t2-truetone-kwin-rebuild.path`** — watches `/usr/include/kwin/config-kwin.h` and `KWinConfigVersion.cmake`. Whenever `kwin-devel` is updated (via `dnf`, KDE Discover / PackageKit, or `kait2en-update`), systemd automatically triggers `/usr/local/libexec/t2-truetone-kwin-rebuild`.
2. **`t2-truetone-kwin-rebuild.service`** — also runs at boot (`Before=display-manager.service`) to catch offline updates before KWin starts. When the plugin already matches the installed KWin version, it exits immediately in milliseconds.

### Managing Automation Manually

```bash
# Check watcher & service status
systemctl status t2-truetone-kwin-rebuild.path t2-truetone-kwin-rebuild.service

# View rebuild logs
journalctl -u t2-truetone-kwin-rebuild.service

# Force a manual rebuild at any time
# (use /usr/libexec/t2-truetone-kwin-rebuild if installed via RPM)
sudo /usr/local/libexec/t2-truetone-kwin-rebuild --force
```

---

## Diagnostics & CLI

```bash
# Live status JSON from the running daemon
t2truetone status

# Raw ambient light sensor readings (lux, CIE x/y, CCT)
t2truetone sensor

# Daemon logs
journalctl --user -u t2-truetone.service -f

# Verify KWin loaded the plugin
busctl --user call org.kait2en.KWin.TrueTone /TrueTone org.kait2en.KWin.TrueTone Version
busctl --user call org.kait2en.KWin.TrueTone /TrueTone org.kait2en.KWin.TrueTone InternalOutputName
```

---

## Uninstall

```bash
systemctl --user disable --now t2-truetone.service
sudo make uninstall
```

---

## Building & Installing Fedora RPMs

This repository includes an RPM spec ([packaging/rpm/t2-truetone.spec](packaging/rpm/t2-truetone.spec)) that produces two packages:

- **`t2-truetone`** — the daemon, CLI, GTK4 GUI, udev rule, user systemd service, and GNOME Shell extension.
- **`t2-truetone-kwin`** (`noarch`) — the lightweight KWin C++ plugin source, rebuild helper, RPM `%triggerin -- kwin, kwin-devel` hooks, and `systemd.path` / boot rebuild service (so `t2truetone_kwin.so` rebuilds automatically on every KWin update, DKMS-style).

### Build the RPMs

Install the Rust/GTK build dependencies (plus `rpm-build`) and run the build script:

```bash
sudo dnf install rpm-build cargo rust gcc pkgconf-pkg-config gtk4-devel libadwaita-devel systemd-rpm-macros
./packaging/rpm/build-rpm.sh
```

The built `.rpm` files (`t2-truetone`, `t2-truetone-kwin`, and `.src.rpm`) are written to `dist/`.

### Install the RPMs (KDE Plasma 6)

> If you previously installed via `sudo make install`, run `sudo make uninstall` first so `/usr/local/bin` doesn't shadow `/usr/bin`.

```bash
sudo dnf install dist/t2-truetone-*.x86_64.rpm dist/t2-truetone-kwin-*.noarch.rpm
systemctl --user daemon-reload
systemctl --user enable --now t2-truetone.service
```

`dnf` automatically resolves and installs every development dependency needed by `t2-truetone-kwin` to compile `t2truetone_kwin.so` during installation and on future KWin updates.

---

## License & Credits

Licensed under **GPL-3.0-or-later** (see [LICENSE](LICENSE)).

- Upstream `t2-truetone` ambient light sensor decoder, macOS True Tone color model, Evening Mode, macOS brightness curve, and GTK4 UI: **André Eikmeyer / KaiT2en-Fedora** (`https://kait2en.org`).
- KDE Plasma 6 KWin plugin, PowerDevil `org.kde.ScreenBrightness` backend, Night Light inhibition, and systemd auto-rebuild automation: **T2 TrueTone KDE Contributors**.
