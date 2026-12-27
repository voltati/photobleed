#!/usr/bin/env bash
# Build on Linux with either development packages or versioned runtime libraries.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.blood/bin:$HOME/.blood/zig-0.15.2/ziglang:$PATH"
mkdir -p build/lib
if [[ -z ${BLOOD_CC:-} ]] && command -v zig >/dev/null; then
    export BLOOD_CC="$PWD/scripts/zig-cc"
fi
if command -v ldconfig >/dev/null; then
    ldconfig -p | awk '$0 !~ /x86-32/ && /=>/ { print $1, $NF }' >build/ldcache
    for lib in gtk-3 gdk-3 cairo pangocairo-1.0 pango-1.0 gdk_pixbuf-2.0 gio-2.0 gobject-2.0 glib-2.0 webp deflate; do
        so=$(awk -v prefix="lib$lib.so." 'index($1,prefix)==1 {print $2; exit}' build/ldcache)
        if [[ -n $so ]]; then ln -sfn "$so" "build/lib/lib$lib.so"; fi
    done
    export LIBRARY_PATH="$PWD/build/lib${LIBRARY_PATH:+:$LIBRARY_PATH}"
fi
if [[ $# == 0 ]]; then
    blood build photobleed.desktop.main -o build/photobleed-desktop
    export PHOTOBLEED_CLI=1
    set -- build photobleed.main -o build/photobleed
fi
if [[ $# == 1 && $1 == cli ]]; then
    export PHOTOBLEED_CLI=1
    set -- build photobleed.headless.main -o build/photobleed-cli
fi
exec blood "$@"
