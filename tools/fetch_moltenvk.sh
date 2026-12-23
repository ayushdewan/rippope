#!/bin/sh
# Puts the MoltenVK that bgpu draws through in vendor/moltenvk.
set -eu
version=1.4.2
sum=f95765a6229cb7b915990a2890ce12ebe36a730b021545d3d52ae69ce4c4024e
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL -o "$tmp/moltenvk.tar" "https://github.com/KhronosGroup/MoltenVK/releases/download/v$version/MoltenVK-macos.tar"
echo "$sum  $tmp/moltenvk.tar" | shasum -a 256 -c - >/dev/null
tar -xf "$tmp/moltenvk.tar" -C "$tmp"
mkdir -p vendor/moltenvk
cp "$tmp/MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib" "$tmp/MoltenVK/LICENSE" vendor/moltenvk/
echo "MoltenVK $version is in vendor/moltenvk"
