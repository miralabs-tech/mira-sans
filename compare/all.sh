#!/usr/bin/env bash
# Builds the family in LurLang and C, then holds it against the Python one: bash compare/all.sh <lurc> [work folder]
# Exit 0 when the drawings, the boolean operations, the font files and the variants all agree.
set -u
cd "$(dirname "$0")/.."
lurc=$1
work=${2:-build/compare}
python="uv run --no-project python"
mkdir -p "$work/reference" "$work/drawn" "$work/family"
root=$(pwd -W 2>/dev/null || pwd)
work=$(cd "$work" && (pwd -W 2>/dev/null || pwd))
weights="Light Regular Medium SemiBold Bold"
bad=0
check() { local name=$1; shift; local out; if out=$("$@" 2>&1); then echo "ok    $name: $(echo "$out" | tail -1)"; else echo "FAULT $name"; echo "$out" | tail -8; return 1; fi; }

for program in main draw opscheck; do "$lurc" build generator/$program.lur -o "$work/$program.exe" > "$work/$program.log" 2>&1 & done
$python compare/dump.py "$work/reference" > /dev/null || exit 1
for job in $(jobs -p); do wait "$job" || { cat "$work"/*.log; exit 1; }; done

jobs_of() {
    local w=$1 fault=0
    "$work/draw.exe" $w > "$work/drawn/$w.glyphs"
    "$work/opscheck.exe" "$work/reference/$w.ops" "$work/drawn/$w.ops" > /dev/null
    check "$w drawings" $python compare/outlines.py "$work/reference/$w.glyphs" "$work/drawn/$w.glyphs" || fault=1
    check "$w operations" $python compare/outlines.py "$work/reference/$w.ops" "$work/drawn/$w.ops" 0.1 || fault=1
    return $fault
}
for w in $weights; do jobs_of $w & done
for job in $(jobs -p); do wait "$job" || bad=1; done

(cd "$work/family" && "$work/main.exe" --finish "$root/finisher/build/finish" > /dev/null && "$work/main.exe" --name "Mira Sans Web" --a round --zero slashed --finish "$root/finisher/build/finish" > /dev/null) || exit 1
$python sources/build.py --name "Mira Sans Web" --a round --zero slashed > /dev/null || exit 1
# Skia rounds the curve of the ampersand by a quarter of a unit; with both roundings to the grid, 1.1 covers it.
for w in $weights; do
    for kind in ttf woff2; do
        check "$w $kind" $python compare/fonts.py fonts/MiraSans-$w.$kind "$work/family/fonts/MiraSans-$w.$kind" --shapes 1.1 &
        check "$w variant $kind" $python compare/fonts.py variants/MiraSansWeb/MiraSansWeb-$w.$kind "$work/family/variants/MiraSansWeb/MiraSansWeb-$w.$kind" --shapes 1.1 &
    done
done
for job in $(jobs -p); do wait "$job" || bad=1; done
[ $bad = 0 ] && echo "same font" || echo "the fonts differ"
exit $bad
