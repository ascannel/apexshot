# ApexShot RPM spec (Fedora / RHEL family)
#
# This spec mirrors the layout and post-install behaviour of the Arch
# PKGBUILD (packaging/arch/PKGBUILD + apexshot.install) and the Debian
# packaging (Cargo.toml [package.metadata.deb] + packaging/debian/*), so a
# Fedora install behaves identically to the deb/Arch packages.
#
# Build it INSIDE a matching Fedora environment (see packaging/rpm/README.md)
# so the Rust binary and the bundled C++ Qt5 capture overlay link against the
# target distro's glibc / GTK4 / GStreamer / Qt5 SONAMEs. RPM then
# auto-generates the correct shared-library Requires from the ELF binaries;
# the manual Requires below cover runtime tools/data/plugins that are invoked
# or dlopen()'d at runtime and therefore can't be detected automatically.

# The Rust release profile already strips the binary (strip = true) and the
# C++ overlay carries no useful debuginfo for packaging — skip the debuginfo
# subpackage rather than fight empty/partial extraction.
%global debug_package %{nil}
%global _build_id_links none
# The cmake-built capture overlay can carry a harmless build-tree RPATH;
# don't let the rpath QA check abort an otherwise-good build.
%global __brp_check_rpaths %{nil}

%global ext_uuid apexshot-gnome-integration@apexshot.github.io

Name:           apexshot
Version:        0.2.28
Release:        1%{?dist}
Summary:        Open-source Linux screenshot, annotation, OCR, and screen recording tool

License:        GPL-3.0-or-later
URL:            https://github.com/apex-shot/apexshot
Source0:        %{name}-%{version}.tar.gz

# The bundled C++ capture overlay and several -sys crates are x86_64-only here.
ExclusiveArch:  x86_64

# ── Build dependencies ────────────────────────────────────────────────────
BuildRequires:  rust
BuildRequires:  cargo
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  cmake
# libclang for bindgen-based -sys crates (libspa-sys, tesseract-sys, …)
BuildRequires:  clang
BuildRequires:  clang-devel
BuildRequires:  pkgconf-pkg-config
BuildRequires:  gtk4-devel
BuildRequires:  libadwaita-devel
BuildRequires:  gtk4-layer-shell-devel
BuildRequires:  gstreamer1-devel
BuildRequires:  gstreamer1-plugins-base-devel
BuildRequires:  gstreamer1-plugins-bad-free-devel
BuildRequires:  pipewire-devel
BuildRequires:  tesseract-devel
BuildRequires:  leptonica-devel
BuildRequires:  libxkbcommon-devel
BuildRequires:  libX11-devel
BuildRequires:  libXtst-devel
BuildRequires:  wayland-devel
BuildRequires:  dbus-devel
BuildRequires:  qt5-qtbase-devel
BuildRequires:  qt5-qtx11extras-devel

# ── Runtime: required (resolvable from stock Fedora repositories) ──────────
# Shared-library Requires (libgtk-4, libgstreamer, libpipewire, libtesseract,
# libQt5*, libXtst, …) are generated automatically by RPM from the ELF
# binaries, so they are intentionally NOT repeated here. These cover runtime
# commands, OCR data, and GStreamer plugins that are dlopen()'d / exec()'d:
Requires:       wl-clipboard
# notify-send command (exec'd at runtime, not linked) — provided by libnotify.
Requires:       /usr/bin/notify-send
Requires:       xdg-utils
Requires:       gstreamer1-plugins-base
Requires:       gstreamer1-plugins-good
Requires:       gstreamer1-plugins-bad-free
Requires:       pipewire
Requires:       tesseract
Requires:       tesseract-langpack-eng
Requires:       xdg-desktop-portal
Requires:       curl
Requires:       unzip

# ── Runtime: weak deps ─────────────────────────────────────────────────────
# Optional, desktop-specific, or living in RPM Fusion. Declared weak so a
# stock-Fedora `dnf install ./apexshot*.rpm` never fails on a missing repo;
# dnf pulls whatever is available and silently skips the rest.
Recommends:     xdg-desktop-portal-gnome
Recommends:     pipewire-pulseaudio
Recommends:     pulseaudio-utils
Recommends:     ffmpeg-free
Recommends:     gstreamer1-libav
# wget was renamed to wget2 on modern Fedora; depend on the command so either
# satisfies it. (curl, a hard dep above, already covers downloads.)
Recommends:     /usr/bin/wget
Recommends:     grim
Suggests:       xclip
# GNOME tray-icon support (AppIndicator) — enable the extension after install.
Suggests:       gnome-shell-extension-appindicator

%description
ApexShot is an open-source Linux screenshot, annotation and screen-recording
tool with OCR, QR-code detection and ShareX-style upload workflows. It targets
modern Wayland desktops (GNOME, wlroots compositors) as well as X11, using the
XDG desktop portals for screen capture and a bundled C++/Qt5 overlay for region
selection, scrolling capture and recording controls.

This package also installs the system-wide GNOME Shell integration extension
and the browser native-messaging host used by the ApexShot browser extension.

%prep
%autosetup -n %{name}-%{version}

%build
# Builds the Rust binary AND, via build.rs + CMake, the C++ Qt5 capture
# overlay (apexshot-capture). build.rs copies the overlay next to the Rust
# binary in target/release/. Crates are fetched from crates.io (the build
# container has network); the project ships no committed Cargo.lock.
cargo build --release

%install
# ── Binaries ───────────────────────────────────────────────────────────────
install -Dm755 target/release/apexshot            %{buildroot}%{_bindir}/apexshot
install -Dm755 target/release/apexshot-capture    %{buildroot}%{_bindir}/apexshot-capture
install -Dm755 packaging/deb/apexshot-native-host %{buildroot}%{_bindir}/apexshot-native-host

# The debuginfo subpackage is disabled (see top of file), so Fedora's usual
# auto-strip (via find-debuginfo) does not run. Strip the two ELF binaries
# explicitly for a lean package — apexshot-native-host is a shell script.
strip %{buildroot}%{_bindir}/apexshot %{buildroot}%{_bindir}/apexshot-capture

# ── Desktop / autostart entries ──────────────────────────────────────────────
install -Dm644 packaging/apexshot.desktop \
    %{buildroot}%{_datadir}/applications/io.github.codegoddy.apexshot.desktop
install -Dm644 packaging/apexshot-daemon.desktop \
    %{buildroot}%{_sysconfdir}/xdg/autostart/apexshot.desktop

# ── Icons ────────────────────────────────────────────────────────────────────
install -Dm644 packaging/apexshot.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/apexshot.svg
install -Dm644 packaging/apexshot.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/io.github.codegoddy.apexshot.svg
install -Dm644 packaging/apexshot.svg \
    %{buildroot}%{_datadir}/pixmaps/apexshot.svg

# ── Browser native-messaging manifests (Chrome + Chromium) ──────────────────
install -Dm644 native-host/io.github.codegoddy.apexshot.json \
    %{buildroot}%{_sysconfdir}/opt/chrome/NativeMessagingHosts/io.github.codegoddy.apexshot.json
install -Dm644 native-host/io.github.codegoddy.apexshot.json \
    %{buildroot}%{_sysconfdir}/chromium/NativeMessagingHosts/io.github.codegoddy.apexshot.json

# ── GNOME Shell extension (system-wide) ──────────────────────────────────────
ext_dir=%{buildroot}%{_datadir}/gnome-shell/extensions/%{ext_uuid}
install -d "$ext_dir"
for js in metadata.json extension.js controls-ui.js controls-ui-layout.js \
          runtime-overlays.js runtime-overlays-visibility.js mask-ui.js \
          window-list.js session-state.js screenshot-lock.js gnome-version.js; do
    install -Dm644 "gnome-extension/$js" "$ext_dir/$js"
done

# ── Editor background images ─────────────────────────────────────────────────
bg_dir=%{buildroot}%{_datadir}/apexshot/background-images
install -d "$bg_dir"
for img in src/capture/editor/background-images/*.jpg; do
    [ -f "$img" ] && install -Dm644 "$img" "$bg_dir/$(basename "$img")"
done

# ── Capture shutter sounds ───────────────────────────────────────────────────
snd_dir=%{buildroot}%{_datadir}/apexshot/sounds
install -d "$snd_dir"
for snd in assets/sounds/*.ogg; do
    [ -f "$snd" ] && install -Dm644 "$snd" "$snd_dir/$(basename "$snd")"
done

%files
%license LICENSE
%doc README.md
%{_bindir}/apexshot
%{_bindir}/apexshot-capture
%{_bindir}/apexshot-native-host
%{_datadir}/applications/io.github.codegoddy.apexshot.desktop
%config(noreplace) %{_sysconfdir}/xdg/autostart/apexshot.desktop
%{_datadir}/icons/hicolor/scalable/apps/apexshot.svg
%{_datadir}/icons/hicolor/scalable/apps/io.github.codegoddy.apexshot.svg
%{_datadir}/pixmaps/apexshot.svg
%config(noreplace) %{_sysconfdir}/opt/chrome/NativeMessagingHosts/io.github.codegoddy.apexshot.json
%config(noreplace) %{_sysconfdir}/chromium/NativeMessagingHosts/io.github.codegoddy.apexshot.json
%dir %{_datadir}/gnome-shell/extensions/%{ext_uuid}
%{_datadir}/gnome-shell/extensions/%{ext_uuid}/*
%dir %{_datadir}/apexshot
%{_datadir}/apexshot/background-images
%{_datadir}/apexshot/sounds

# ─────────────────────────────────────────────────────────────────────────────
# Scriptlets — ported from packaging/arch/apexshot.install. Kept POSIX/bash
# portable (Fedora /bin/sh is bash); every external helper is guarded so a
# missing optional tool never aborts a transaction.
# ─────────────────────────────────────────────────────────────────────────────

%post
# $1 == 1: fresh install, $1 == 2: upgrade. Run on both.

# Kill lingering daemons so the freshly installed binary takes over.
if command -v pkill >/dev/null 2>&1; then
    pkill -9 -x apexshot 2>/dev/null || true
elif command -v killall >/dev/null 2>&1; then
    killall -9 apexshot 2>/dev/null || true
fi

# Remove stale per-user .desktop / autostart copies that shadow the system
# entry (older local copies pointed at /usr/local/bin and lacked an Icon=).
for user_dir in /home/*; do
    rm -f "$user_dir/.local/share/applications/io.github.codegoddy.apexshot.desktop" 2>/dev/null || true
    rm -f "$user_dir/.config/autostart/apexshot.desktop" 2>/dev/null || true
    rm -f "$user_dir/.config/autostart/apexshot-daemon.desktop" 2>/dev/null || true
done
rm -f /root/.local/share/applications/io.github.codegoddy.apexshot.desktop 2>/dev/null || true
rm -f /root/.config/autostart/apexshot.desktop 2>/dev/null || true
rm -f /root/.config/autostart/apexshot-daemon.desktop 2>/dev/null || true

# Refresh per-user copies of the GNOME extension. GNOME Shell gives
# ~/.local/share/gnome-shell/extensions precedence over /usr/share and caches
# that path for the active session, so a stale user copy can silently shadow
# the packaged extension until logout.
system_ext="%{_datadir}/gnome-shell/extensions/%{ext_uuid}"
for user_dir in /home/*; do
    user_name=$(basename "$user_dir")
    case "$user_name" in lost+found|share|nobody|root) continue ;; esac
    user_uid=$(id -u "$user_name" 2>/dev/null) || continue
    user_gid=$(id -g "$user_name" 2>/dev/null) || continue
    user_ext_parent="$user_dir/.local/share/gnome-shell/extensions"
    user_ext="$user_ext_parent/%{ext_uuid}"
    if [ -d "$user_ext" ] && [ -d "$system_ext" ]; then
        rm -rf "$user_ext" 2>/dev/null || true
        mkdir -p "$user_ext_parent"
        cp -a "$system_ext" "$user_ext_parent/"
        chown -R "$user_uid:$user_gid" "$user_ext"
    fi
done

# Install the browser native-messaging manifest for each user that already has
# a Chrome / Chromium profile dir.
for user_dir in /home/*; do
    user_name=$(basename "$user_dir")
    case "$user_name" in lost+found|share|nobody|root) continue ;; esac
    user_uid=$(id -u "$user_name" 2>/dev/null) || continue
    user_gid=$(id -g "$user_name" 2>/dev/null) || continue
    if [ -d "$user_dir/.config/google-chrome" ]; then
        d="$user_dir/.config/google-chrome/NativeMessagingHosts"
        mkdir -p "$d"
        cp %{_sysconfdir}/opt/chrome/NativeMessagingHosts/io.github.codegoddy.apexshot.json "$d/" 2>/dev/null || true
        chown -R "$user_uid:$user_gid" "$d/io.github.codegoddy.apexshot.json" 2>/dev/null || true
        chmod 644 "$d/io.github.codegoddy.apexshot.json" 2>/dev/null || true
    fi
    if [ -d "$user_dir/.config/chromium" ]; then
        d="$user_dir/.config/chromium/NativeMessagingHosts"
        mkdir -p "$d"
        cp %{_sysconfdir}/chromium/NativeMessagingHosts/io.github.codegoddy.apexshot.json "$d/" 2>/dev/null || true
        chown -R "$user_uid:$user_gid" "$d/io.github.codegoddy.apexshot.json" 2>/dev/null || true
        chmod 644 "$d/io.github.codegoddy.apexshot.json" 2>/dev/null || true
    fi
done

command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database %{_datadir}/applications/ 2>/dev/null || true
command -v gtk-update-icon-cache   >/dev/null 2>&1 && gtk-update-icon-cache %{_datadir}/icons/hicolor/ 2>/dev/null || true

if [ "$1" -eq 1 ]; then
    echo '>>> ApexShot: Restart GNOME Shell (log out and back in on Wayland) to activate the GNOME extension.'
    echo '>>> ApexShot: Enable it any time with: gnome-extensions enable %{ext_uuid}'
    echo '>>> ApexShot: For a GNOME tray icon, install gnome-shell-extension-appindicator and enable it.'
fi
exit 0

%preun
# $1 == 0: final removal, $1 == 1: upgrade.
if [ "$1" -eq 0 ]; then
    if command -v pkill >/dev/null 2>&1; then
        pkill -9 -x apexshot 2>/dev/null || true
    elif command -v killall >/dev/null 2>&1; then
        killall -9 apexshot 2>/dev/null || true
    fi
    for user_dir in /home/*; do
        user_name=$(basename "$user_dir")
        case "$user_name" in lost+found|share|nobody|root) continue ;; esac
        rm -f "$user_dir/.config/google-chrome/NativeMessagingHosts/io.github.codegoddy.apexshot.json" 2>/dev/null || true
        rm -f "$user_dir/.config/chromium/NativeMessagingHosts/io.github.codegoddy.apexshot.json" 2>/dev/null || true
    done
fi
exit 0

%postun
# Refresh desktop / icon caches after the files are gone (final removal only).
if [ "$1" -eq 0 ]; then
    command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database %{_datadir}/applications/ 2>/dev/null || true
    command -v gtk-update-icon-cache   >/dev/null 2>&1 && gtk-update-icon-cache %{_datadir}/icons/hicolor/ 2>/dev/null || true
fi
exit 0

%changelog
* Mon Jun 01 2026 codegoddy <codegoddy@gmail.com> - 0.2.28-1
- Initial RPM packaging for Fedora (mirrors the Arch/deb packages).
