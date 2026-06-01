#!/usr/bin/env bash
#
# build-in-fedora.sh — runs INSIDE a Fedora container to build the apexshot RPM.
#
# Not meant to be run directly on the host; packaging/rpm/build-rpm.sh drives
# it. Expects the following to be present in the container:
#
#   /work/apexshot.spec                the spec (staged by build-rpm.sh)
#   /work/apexshot-${VERSION}.tar.gz   pristine source tarball
#   /out                               output dir for the finished .rpm(s)
#   $VERSION                           crate version, e.g. 0.2.28
#
set -euo pipefail

: "${VERSION:?VERSION env var not set}"

echo "==> Installing build toolchain + dependencies via dnf ..."
# This list is the runtime mirror of the spec's BuildRequires. rpmbuild will
# re-check BuildRequires and fail loudly if anything here drifts out of sync.
dnf -y install \
    rpm-build rpmdevtools rpmlint \
    rust cargo \
    gcc gcc-c++ make cmake \
    clang clang-devel \
    pkgconf-pkg-config \
    gtk4-devel libadwaita-devel gtk4-layer-shell-devel \
    gstreamer1-devel gstreamer1-plugins-base-devel gstreamer1-plugins-bad-free-devel \
    pipewire-devel \
    tesseract-devel leptonica-devel \
    libxkbcommon-devel libX11-devel libXtst-devel wayland-devel dbus-devel \
    qt5-qtbase-devel qt5-qtx11extras-devel

echo "==> Toolchain: $(cargo --version) / $(rustc --version)"

echo "==> Setting up rpmbuild tree ..."
rpmdev-setuptree
TOPDIR="$(rpm -E %_topdir)"
cp "/work/apexshot-${VERSION}.tar.gz" "${TOPDIR}/SOURCES/"
cp /work/apexshot.spec "${TOPDIR}/SPECS/"

echo "==> Building binary RPM (compiles Rust + the bundled C++ Qt5 overlay) ..."
rpmbuild -bb "${TOPDIR}/SPECS/apexshot.spec"

echo "==> Copying artifacts to /out ..."
mkdir -p /out
find "${TOPDIR}/RPMS" -name '*.rpm' -print -exec cp -f {} /out/ \;

# Best-effort lint — never fail the build on style warnings.
echo "==> rpmlint (informational):"
rpmlint "${TOPDIR}"/RPMS/*/*.rpm 2>&1 || true

echo "==> Build complete."
