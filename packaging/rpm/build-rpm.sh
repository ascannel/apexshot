#!/usr/bin/env bash
#
# build-rpm.sh — build an apexshot .rpm for Fedora using a throwaway Fedora
# container, so the Rust binary and the bundled C++ Qt5 overlay link against
# the *target* distro's glibc / GTK4 / GStreamer / Qt5 SONAMEs. Building the
# RPM on a non-Fedora host (e.g. Arch) would produce a binary that fails to
# start on Fedora, so a matching container is mandatory for a working package.
#
# Usage:
#   packaging/rpm/build-rpm.sh
#
# Environment overrides:
#   FEDORA   Fedora release to target           (default: 44)
#   IMAGE    full container image reference      (default: registry.fedoraproject.org/fedora:$FEDORA)
#   ENGINE   container engine command            (default: autodetected; "sudo podman", "docker", … all work)
#   OUT      output directory for the .rpm        (default: <repo>/dist)
#
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FEDORA="${FEDORA:-44}"
IMAGE="${IMAGE:-registry.fedoraproject.org/fedora:${FEDORA}}"
OUT="${OUT:-${REPO_ROOT}/dist}"

# Pick a container engine if the caller didn't force one.
if [ -z "${ENGINE:-}" ]; then
    if command -v podman >/dev/null 2>&1; then
        if podman info >/dev/null 2>&1; then
            ENGINE="podman"            # rootless podman works
        else
            ENGINE="sudo podman"       # fall back to root podman (e.g. WSL2)
        fi
    elif command -v docker >/dev/null 2>&1; then
        ENGINE="docker"
    else
        echo "ERROR: no container engine found (need podman or docker)." >&2
        exit 1
    fi
fi

# Version comes straight from Cargo.toml — single source of truth.
VERSION="$(sed -n 's/^version[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "${REPO_ROOT}/Cargo.toml" | head -n1)"
[ -n "$VERSION" ] || { echo "ERROR: could not parse version from Cargo.toml" >&2; exit 1; }

echo "==> apexshot ${VERSION}: building RPM in ${IMAGE} (engine: ${ENGINE})"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT"

echo "==> Creating pristine source tarball from git HEAD ..."
git -C "$REPO_ROOT" archive --prefix="apexshot-${VERSION}/" \
    -o "${WORK}/apexshot-${VERSION}.tar.gz" HEAD

# Stage the spec + in-container build script into the (Linux-native) work dir
# so the only thing mounted into the container is this temp dir — no reliance
# on the repo living on a container-friendly filesystem (e.g. WSL drvfs).
cp "${REPO_ROOT}/packaging/rpm/apexshot.spec"      "${WORK}/apexshot.spec"
cp "${REPO_ROOT}/packaging/rpm/build-in-fedora.sh" "${WORK}/build-in-fedora.sh"

# Keep the staged spec's Version in lockstep with Cargo.toml (the tarball
# prefix above uses the same VERSION) without mutating the committed spec.
sed -i "s/^Version:.*/Version:        ${VERSION}/" "${WORK}/apexshot.spec"

# --security-opt label=disable keeps bind mounts working on both SELinux
# (Fedora) and non-SELinux (Arch) hosts without needing :Z relabeling.
echo "==> Running containerized build ..."
# shellcheck disable=SC2086
$ENGINE run --rm \
    --security-opt label=disable \
    -e VERSION="${VERSION}" \
    -v "${WORK}:/work" \
    -v "${OUT}:/out" \
    "${IMAGE}" \
    bash /work/build-in-fedora.sh

# Root-podman / docker leave output owned by root — hand it back to the user.
case "$ENGINE" in
    sudo*) sudo chown -R "$(id -u):$(id -g)" "$OUT" 2>/dev/null || true ;;
esac

echo ""
echo "==> Done. Artifacts in ${OUT}:"
ls -1 "${OUT}"/*.rpm
