# ApexShot — RPM packaging (Fedora / RHEL family)

This directory builds a native `.rpm` of ApexShot for Fedora (and compatible
RHEL-family distros). It mirrors the install layout and post-install behaviour
of the [Arch `PKGBUILD`](../arch/PKGBUILD) and the
[Debian metadata](../../Cargo.toml) so the package behaves identically across
distros.

## Why a container is required

ApexShot is a Rust binary **plus** a bundled C++/Qt5 capture overlay
(`apexshot-capture`, built from [`capture-overlay/`](../../capture-overlay) via
`build.rs` + CMake). Both link dynamically against system libraries — `glibc`,
GTK4, GStreamer, PipeWire, Tesseract/Leptonica, Qt5, libXtst, … — whose SONAMEs
and `glibc` symbol versions differ between distributions.

Building the RPM on a non-Fedora host (e.g. Arch) would link the binaries
against that host's libraries and produce a package that **fails to start on
Fedora**. Building inside a matching Fedora image guarantees correct linkage,
and lets `rpmbuild` auto-generate the right shared-library `Requires:` from the
ELF binaries. The manual `Requires:` in the spec only cover runtime
tools/data/GStreamer plugins that are exec'd or `dlopen()`'d and therefore
can't be detected automatically.

## Build

From the repository root, with `podman` (or `docker`) installed:

```sh
packaging/rpm/build-rpm.sh
```

The finished package lands in `dist/`:

```
dist/apexshot-0.2.28-1.fc44.x86_64.rpm
```

### Environment overrides

| Variable | Default                                        | Purpose                              |
|----------|------------------------------------------------|--------------------------------------|
| `FEDORA` | `44`                                           | Fedora release to target             |
| `IMAGE`  | `registry.fedoraproject.org/fedora:$FEDORA`    | Full container image reference       |
| `ENGINE` | autodetected (`podman` → `sudo podman` → `docker`) | Container engine command         |
| `OUT`    | `<repo>/dist`                                  | Output directory                     |

Examples:

```sh
# Target a different Fedora release
FEDORA=43 packaging/rpm/build-rpm.sh

# Force root podman (needed on WSL2 where rootless user-namespaces are unset)
ENGINE="sudo podman" packaging/rpm/build-rpm.sh
```

## Install on Fedora

```sh
sudo dnf install ./apexshot-0.2.28-1.fc44.x86_64.rpm
```

`dnf` resolves all hard dependencies from the stock Fedora repositories. The
weak dependencies (`Recommends:`) include a few packages that live in
[RPM Fusion](https://rpmfusion.org/) — notably `gstreamer1-libav` and the full
`ffmpeg`. They are intentionally weak so installation never fails on a stock
system; for full video/codec support, enable RPM Fusion first:

```sh
sudo dnf install \
  https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm
```

After install, log out and back in (Wayland) to activate the bundled GNOME
Shell extension, or run:

```sh
gnome-extensions enable apexshot-gnome-integration@apexshot.github.io
```

## Files

| File                  | Purpose                                                        |
|-----------------------|----------------------------------------------------------------|
| `apexshot.spec`       | The RPM spec (build steps, file list, scriptlets).             |
| `build-rpm.sh`        | Host entry point: tarball + container orchestration.           |
| `build-in-fedora.sh`  | Runs inside the container: `dnf install` deps + `rpmbuild`.    |
