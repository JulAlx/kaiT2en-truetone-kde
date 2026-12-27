# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Julian A. <46179911+JulAlx@users.noreply.github.com>

%global debug_package %{nil}

Name:           t2-truetone
Version:        0.1.0
Release:        2%{?dist}
Summary:        Ambient white point adaptation, evening mode, and auto brightness for T2 Macs

License:        GPL-3.0-or-later
URL:            https://github.com/JulAlx/kaiT2en-truetone-kde
Source0:        %{name}-%{version}.tar.gz

BuildRequires:  cargo
BuildRequires:  rust
BuildRequires:  gcc
BuildRequires:  pkgconf-pkg-config
BuildRequires:  gtk4-devel
BuildRequires:  libadwaita-devel
BuildRequires:  systemd-rpm-macros

Requires:       systemd-udev

%description
T2 TrueTone adapts the display white point of Apple T2 Macs to ambient light
(True Tone), provides a scheduled Evening Mode, and implements macOS-style
learning automatic brightness. Supports both KDE Plasma 6 (with the
t2-truetone-kwin package) and GNOME.

%package kwin
Summary:        Self-rebuilding KWin Wayland color plugin for T2 TrueTone
BuildArch:      noarch
Requires:       %{name} = %{version}-%{release}
Requires:       kwin
Requires:       kwin-devel
Requires:       kscreen
Requires:       cmake
Requires:       ninja-build
Requires:       gcc-c++
Requires:       pkgconf-pkg-config
Requires:       extra-cmake-modules
Requires:       qt6-qtbase-devel
Requires:       qt6-qtbase-private-devel
Requires:       qt6-qtdeclarative-devel
Requires:       kf6-kconfig-devel
Requires:       kf6-kcoreaddons-devel
Requires:       kf6-kwindowsystem-devel
Requires:       wayland-devel
Requires:       libepoxy-devel
Requires:       libdrm-devel
Requires:       vulkan-loader-devel
Requires:       vulkan-headers
Requires:       systemd

%description kwin
Installs the lightweight KWin Wayland plugin source and automatic rebuild
hooks (RPM triggers + systemd.path/service) so t2truetone_kwin.so is compiled
automatically whenever Fedora updates KWin.

%prep
%autosetup

%build
%{?cargo_offline:export CARGO_NET_OFFLINE=true}
cargo build --release --locked

%check
%{?cargo_offline:export CARGO_NET_OFFLINE=true}
cargo test --locked

%install
# Binaries
install -D -m 0755 target/release/t2-truetone %{buildroot}%{_bindir}/t2-truetone
install -D -m 0755 target/release/t2truetone %{buildroot}%{_bindir}/t2truetone

# Desktop entry & icon (rewrite /usr/local -> /usr for packaged install)
install -d %{buildroot}%{_datadir}/applications
sed 's|/usr/local/bin/|%{_bindir}/|g' org.t2truetone.gtk.desktop \
    > %{buildroot}%{_datadir}/applications/org.t2truetone.gtk.desktop
chmod 0644 %{buildroot}%{_datadir}/applications/org.t2truetone.gtk.desktop
install -D -m 0644 assets/icons/hicolor/scalable/apps/org.t2truetone.gtk.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.t2truetone.gtk.svg

# User systemd service (rewrite /usr/local -> /usr)
install -d %{buildroot}%{_userunitdir}
sed 's|/usr/local/bin/|%{_bindir}/|g' systemd/t2-truetone.service \
    > %{buildroot}%{_userunitdir}/t2-truetone.service
chmod 0644 %{buildroot}%{_userunitdir}/t2-truetone.service

# Udev rule for T2 ambient light sensor (05ac:8262)
install -D -m 0644 udev/70-t2-truetone.rules \
    %{buildroot}%{_udevrulesdir}/70-t2-truetone.rules

# GNOME Shell extension (for dual-DE / GNOME compatibility)
install -d %{buildroot}%{_datadir}/gnome-shell/extensions/kait2en-autobrightness@kait2en
install -m 0644 integration/gnome-shell/kait2en-autobrightness@kait2en/extension.js \
    integration/gnome-shell/kait2en-autobrightness@kait2en/metadata.json \
    %{buildroot}%{_datadir}/gnome-shell/extensions/kait2en-autobrightness@kait2en/

# KWin self-rebuilding plugin source, helper script, and systemd automation
install -d %{buildroot}%{_prefix}/src/t2-truetone-kwin
install -m 0644 \
    kwin-plugin/CMakeLists.txt \
    kwin-plugin/metadata.json \
    kwin-plugin/truetoneplugin.h \
    kwin-plugin/truetoneplugin.cpp \
    %{buildroot}%{_prefix}/src/t2-truetone-kwin/

install -D -m 0755 scripts/t2-truetone-kwin-rebuild \
    %{buildroot}%{_libexecdir}/t2-truetone-kwin-rebuild

install -d %{buildroot}%{_unitdir}
sed -e 's|/usr/local/src/|%{_prefix}/src/|g' \
    -e 's|/usr/local/libexec/|%{_libexecdir}/|g' \
    systemd/t2-truetone-kwin-rebuild.path \
    > %{buildroot}%{_unitdir}/t2-truetone-kwin-rebuild.path
sed -e 's|/usr/local/src/|%{_prefix}/src/|g' \
    -e 's|/usr/local/libexec/|%{_libexecdir}/|g' \
    systemd/t2-truetone-kwin-rebuild.service \
    > %{buildroot}%{_unitdir}/t2-truetone-kwin-rebuild.service
chmod 0644 \
    %{buildroot}%{_unitdir}/t2-truetone-kwin-rebuild.path \
    %{buildroot}%{_unitdir}/t2-truetone-kwin-rebuild.service

install -d %{buildroot}%{_sharedstatedir}/t2-truetone

%post
if [ -x /usr/bin/udevadm ]; then
    udevadm control --reload >/dev/null 2>&1 || :
    udevadm trigger --action=change --subsystem-match=hidraw >/dev/null 2>&1 || :
fi

%postun
if [ $1 -eq 0 ] && [ -x /usr/bin/udevadm ]; then
    udevadm control --reload >/dev/null 2>&1 || :
fi

%post kwin
%{_libexecdir}/t2-truetone-kwin-rebuild --force || :
if [ -x /usr/bin/systemctl ]; then
    systemctl daemon-reload >/dev/null 2>&1 || :
    systemctl enable --now t2-truetone-kwin-rebuild.path >/dev/null 2>&1 || :
    systemctl enable t2-truetone-kwin-rebuild.service >/dev/null 2>&1 || :
fi

%triggerin kwin -- kwin, kwin-devel
%{_libexecdir}/t2-truetone-kwin-rebuild || :

%preun kwin
if [ $1 -eq 0 ]; then
    if [ -x /usr/bin/systemctl ]; then
        systemctl disable --now t2-truetone-kwin-rebuild.path >/dev/null 2>&1 || :
        systemctl disable t2-truetone-kwin-rebuild.service >/dev/null 2>&1 || :
    fi
    rm -f /usr/lib64/qt6/plugins/kwin/plugins/t2truetone_kwin.so \
          /usr/lib/qt6/plugins/kwin/plugins/t2truetone_kwin.so \
          %{_sharedstatedir}/t2-truetone/kwin-plugin-version
fi

%postun kwin
if [ $1 -eq 0 ] && [ -x /usr/bin/systemctl ]; then
    systemctl daemon-reload >/dev/null 2>&1 || :
fi

%files
%license LICENSE
%doc README.md
%{_bindir}/t2-truetone
%{_bindir}/t2truetone
%{_datadir}/applications/org.t2truetone.gtk.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.t2truetone.gtk.svg
%{_userunitdir}/t2-truetone.service
%{_udevrulesdir}/70-t2-truetone.rules
%{_datadir}/gnome-shell/extensions/kait2en-autobrightness@kait2en/

%files kwin
%license LICENSE
%{_prefix}/src/t2-truetone-kwin/
%{_libexecdir}/t2-truetone-kwin-rebuild
%{_unitdir}/t2-truetone-kwin-rebuild.path
%{_unitdir}/t2-truetone-kwin-rebuild.service
%dir %{_sharedstatedir}/t2-truetone
%ghost %{_sharedstatedir}/t2-truetone/kwin-plugin-version

%changelog
* Tue Dec 22 2026 Julian A. <46179911+JulAlx@users.noreply.github.com> - 0.1.0-2
- Add 5-sample rolling median filter on ALS readings to suppress low-light noise spikes
- Replace binary low-light cold/warm gate with smoothstep blending across 1.5-5.0 lx and 5500-6500 K

* Tue Dec 22 2026 Julian A. <46179911+JulAlx@users.noreply.github.com> - 0.1.0-1
- Initial Fedora RPM with KDE Plasma 6 KWin self-rebuilding plugin subpackage
