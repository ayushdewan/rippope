#!/bin/sh
# Builds the drawing program with the same Blood toolchain as rippope itself. OUT is where the program goes, build/ink/heroes by default.
#
#   tools/ink/heroes/build.sh [OUT]
set -eu
out=${1:-$(dirname "$0")/../../../build/ink/heroes/heroes}
case $out in /*) ;; *) out=$PWD/$out ;; esac
cd "$(dirname "$0")"
mkdir -p "$(dirname "$out")"
blood=$(command -v blood || echo "$HOME/.blood/bin/blood")
BLOOD_CPU=native "$blood" ${INK_STORE:+--db "$INK_STORE"} build heroes.main.main -o "$out"
