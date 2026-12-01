#!/bin/sh
# oar-packager.sh - selectively repackage an OpenSimulator OAR and enforce a size cap.
#
# What it does
#   1. unpack one or more .oar files into a fresh temp workspace (multiple = merge/union),
#   2. list the scene objects (objects/*.xml) in a whiptail checkbox list so you can
#      keep or drop each one (uncheck = remove),
#   3. optionally prune now-unreferenced assets (textures/meshes/scripts/notecards) with -p,
#   4. repackage the surviving members into a new .oar in the temp workspace,
#   5. VALIDATE the new .oar stays at or under the size cap (default 5 MB) and refuse to
#      load it if it does not,
#   6. if -l, load the repackaged archive into the live region with `load oar --merge`.
#
# DELETE BLACKLIST (hard rule): objects whose name matches a protect glob are NEVER
# removed - not by unchecking, and not by -d. Default protects "Ariadne*" (the controller
# and its support prims). Extend with -r GLOB or $OAR_PROTECTED_GLOBS (newline-separated).
# Protecting an object transitively protects the assets it references from -p pruning,
# because the prune step greps the KEPT object files.
#
# POSIX sh (dash/bash). Linux only (GNU tar/stat). Uses whiptail for the checkbox list.
# Console save/load go through opensim_console.py (the shared REST-console client).
# Credentials come ONLY from OPENSIM_CONSOLE_USER / OPENSIM_CONSOLE_PASS / OPENSIM_CONSOLE_URL.
#
# Usage:
#   oar-packager.sh [options] SRC.oar [MORE.oar ...]
#
# Options:
#   -s            save a fresh snapshot of the live region first and package that
#                 (runs `save oar <staging>/<name>.oar`, then treats it as the source)
#   -o PATH       output .oar path (default: <cwd>/scene-packaged.oar)
#   -c MB         size cap in MB (default 5, or $OAR_CAP_MB)
#   -p            prune assets/ no longer referenced after deselections
#   -d GLOB       drop any object whose name matches GLOB (repeatable; scripted use)
#   -r GLOB       protect objects whose name matches GLOB (repeatable; default "Ariadne*")
#   -l            after validation, load the result with `load oar --merge`
#   -n            dry run: repackage + validate + report, never load, keep the work dir
#   -k            keep the temp workspace for inspection (default: remove on exit)
#   -h            this help
#
# Environment:
#   OAR_CAP_MB         default cap (overrides -c)            [5]
#   OAR_PROTECTED_GLOBS protection globs, newline-separated  ["Ariadne*"]
#   OAR_STAGING_DIR    where `-s` writes the snapshot        [$HOME/opensim-input]
#   OAR_SNAPSHOT_NAME  name for the -s snapshot (no .oar)    [region-snapshot]
#   OPENSIM_CONSOLE_PY   absolute path to opensim_console.py (auto-found in opensim-tools)
#   OPENSIM_CONSOLE_USER/PASS/URL  console credentials (required for -s and -l only)

set -u

CAP_MB="${OAR_CAP_MB:-5}"
PROTECT="${OAR_PROTECTED_GLOBS:-Ariadne*}"
OUT=""
PRUNE=0
LOAD=0
DRY=0
KEEP_WORK=0
DO_SAVE=0
STAGING="${OAR_STAGING_DIR:-$HOME/opensim-input}"
SAVE_NAME="${OAR_SNAPSHOT_NAME:-region-snapshot}"
DROP=""

usage() {
    printf '%s\n' \
        "usage: oar-packager.sh [-spldknh] [-o PATH] [-c MB] [-d GLOB] [-r GLOB] SRC.oar [MORE.oar ...]" \
        "  -s  save a live snapshot first       -o PATH  output .oar" \
        "  -c MB  size cap (default 5)          -d GLOB  drop objects matching GLOB" \
        "  -r GLOB  protect objects (default Ariadne*)   -l  load result (merge)" \
        "  -p  prune unreferenced assets        -n  dry run (validate only)" \
        "  -k  keep temp workspace              -h  this help"
    exit 0
}

# --- argument parsing ---------------------------------------------------------
while getopts "so:c:pd:r:lnkh" opt; do
    case "$opt" in
        s) DO_SAVE=1 ;;
        o) OUT=$OPTARG ;;
        c) CAP_MB=$OPTARG ;;
        p) PRUNE=1 ;;
        d) DROP="$DROP
$OPTARG" ;;
        r) PROTECT="$PROTECT
$OPTARG" ;;
        l) LOAD=1 ;;
        n) DRY=1 ;;
        k) KEEP_WORK=1 ;;
        h) usage ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))

case "$CAP_MB" in
    ''|*[!0-9]*) echo "error: -c must be a positive integer" >&2; exit 2 ;;
esac
[ "$CAP_MB" -ge 1 ] || { echo "error: -c must be at least 1" >&2; exit 2; }

if ! command -v tar >/dev/null 2>&1 || ! command -v whiptail >/dev/null 2>&1; then
    echo "error: needs tar and whiptail (install whiptail for the checkbox list)" >&2
    exit 2
fi

# --- console client -----------------------------------------------------------
resolve_console() {
    if [ -n "${OPENSIM_CONSOLE_PY:-}" ] && [ -f "$OPENSIM_CONSOLE_PY" ]; then
        printf '%s\n' "$OPENSIM_CONSOLE_PY"; return 0
    fi
    for c in \
        "$HOME/Documents/git/opensim-tools/opensim-asset-creation/scripts/opensim_console.py" \
        "$HOME/Documents/git/opensim-tools/opensim-mcp/scripts/opensim_console.py"; do
        [ -f "$c" ] && { printf '%s\n' "$c"; return 0; }
    done
    return 1
}

# console "<command>"  -> prints the console lines, returns 0/1
console() {
    py=$(resolve_console) || { echo "error: opensim_console.py not found; set OPENSIM_CONSOLE_PY" >&2; return 1; }
    if [ -z "${OPENSIM_CONSOLE_USER:-}" ] || [ -z "${OPENSIM_CONSOLE_PASS:-}" ]; then
        echo "error: OPENSIM_CONSOLE_USER / OPENSIM_CONSOLE_PASS not set" >&2; return 1
    fi
    out=$(python3 "$py" "$1") || return 1
    printf '%s\n' "$out"
    case "$out" in
        *"not set"*|*"NO SESSION"*) return 1 ;;
    esac
    return 0
}

# --- delete blacklist ---------------------------------------------------------
is_protected() {
    # $1 = object name; returns 0 (true) if it matches any protect glob
    n=$1
    for g in $PROTECT; do
        case "$n" in
            $g) return 0 ;;
        esac
    done
    return 1
}

# --- workspace ----------------------------------------------------------------
work=$(mktemp -d "${TMPDIR:-/tmp}/oar-pack.XXXXXX")
cleanup() {
    if [ "$KEEP_WORK" -eq 0 ]; then rm -rf "$work"; else echo "work kept at: $work"; fi
}
trap cleanup EXIT HUP INT TERM

# --- sources ------------------------------------------------------------------
sources=""
if [ "$DO_SAVE" -eq 1 ]; then
    mkdir -p "$STAGING"
    snap="$STAGING/$SAVE_NAME.oar"
    echo "== save oar $snap"
    console "save oar $snap" || exit 1
    [ -s "$snap" ] || { echo "error: snapshot $snap is empty/missing" >&2; exit 1; }
    sources="$snap"
fi
for s in "$@"; do
    [ -f "$s" ] || { echo "error: $s is not a file" >&2; exit 2; }
    sources="$sources
$s"
done
sources=$(printf '%s\n' "$sources" | sed '/^$/d')
[ -n "$sources" ] || { echo "error: no source OAR (give files or -s)" >&2; exit 2; }

echo "== unpacking"
for s in $sources; do
    echo "   $s"
    tar xzf "$s" -C "$work" || { echo "error: cannot unpack $s" >&2; exit 1; }
done

[ -f "$work/archive.xml" ] || { echo "error: no archive.xml found (not an OAR?)" >&2; exit 1; }

# --- enumerate scene objects ---------------------------------------------------
# index columns: uuid|relpath|name|size_kib|protected(0/1)
idx="$work/.index"
: > "$idx"
find "$work/objects" -type f -name '*.xml' 2>/dev/null | sort | while IFS= read -r rel; do
    rel=${rel#"$work/"}
    base=${rel##*/}
    uuid=${base##*__}; uuid=${uuid%.xml}
    name=${base%%__*}
    name=$(printf '%s' "$name" | sed -E 's/_[0-9]+-[0-9]+-[0-9]+$//')
    size=$(stat -c %s "$work/$rel")
    kb=$((size / 1024))
    if is_protected "$name"; then prot=1; else prot=0; fi
    printf '%s|%s|%s|%s|%s\n' "$uuid" "$rel" "$name" "$kb" "$prot" >> "$idx"
done

total=$(wc -l < "$idx")
if [ "$total" -eq 0 ]; then
    echo "== no objects in this archive; repackaging unchanged assets only"
fi

# --- step 1: apply --drop globs (name match), honouring the blacklist ----------
if [ -n "$DROP" ]; then
    : > "$idx.drop"
    dropd=0
    while IFS='|' read -r uuid rel name kb prot; do
        [ -n "$uuid" ] || continue
        found=0
        for g in $DROP; do
            case "$name" in
                $g) found=1 ;;
            esac
        done
        if [ "$found" -eq 1 ]; then
            if [ "$prot" -eq 1 ]; then
                echo "   PROTECTED: refusing to drop '$name'"
                printf '%s|%s|%s|%s|%s\n' "$uuid" "$rel" "$name" "$kb" "$prot" >> "$idx.drop"
            else
                dropd=$((dropd + 1))
                rm -f "$work/$rel"
            fi
        else
            printf '%s|%s|%s|%s|%s\n' "$uuid" "$rel" "$name" "$kb" "$prot" >> "$idx.drop"
        fi
    done < "$idx"
    mv "$idx.drop" "$idx"
    echo "== -d dropped $dropd object(s)"
fi

# --- step 2: interactive checkbox list ----------------------------------------
sel_file="$work/.sel"
: > "$sel_file"
if [ -s "$idx" ] && [ -t 0 ] && [ "$DRY" -eq 0 ]; then
    set --
    while IFS='|' read -r uuid rel name kb prot; do
        [ -n "$uuid" ] || continue
        if [ "$prot" -eq 1 ]; then
            set -- "$@" "$uuid" "$name   [${kb} KiB]  (protected)"
        else
            set -- "$@" "$uuid" "$name   [${kb} KiB]"
        fi
    done < "$idx"
    chosen=$(whiptail --checklist "Keep (uncheck to drop)   cap=${CAP_MB} MB" 0 0 0 "$@" 3>&1 1>&2 2>&3)
    rc=$?
    case "$rc" in
        0) : ;;
        *) echo "cancelled"; exit 0 ;;
    esac
    for u in $chosen; do printf '%s\n' "$u" >> "$sel_file"; done
    # force-keep protected objects even if unchecked, and warn
    while IFS='|' read -r uuid rel name kb prot; do
        [ "$prot" -eq 1 ] || continue
        case " $chosen " in
            *" $uuid "*) : ;;
            *)
                echo "   PROTECTED: keeping '$name' (cannot be removed)"
                printf '%s\n' "$uuid" >> "$sel_file"
                ;;
        esac
    done < "$idx"
fi

# --- step 3: delete deselected objects ----------------------------------------
kept=0
while IFS='|' read -r uuid rel name kb prot; do
    [ -n "$uuid" ] || continue
    keep=1
    if [ "$prot" -eq 1 ]; then
        keep=1                       # blacklist is absolute
    elif [ -s "$sel_file" ]; then
        grep -qxF "$uuid" "$sel_file" || keep=0
    fi
    if [ "$keep" -eq 1 ]; then
        kept=$((kept + 1))
    else
        echo "   drop object: $name"
        rm -f "$work/$rel"
    fi
done < "$idx"
echo "== objects kept=$kept  removed=$((total - kept))"

# --- step 4: prune orphaned assets (optional) ----------------------------------
if [ "$PRUNE" -eq 1 ]; then
    echo "== pruning unreferenced assets"
    # Reference set: kept objects + region settings + parcel data. A uuid not
    # found there is treated as orphaned. Region-default texture uuids
    # (00000000-...-) are never pruned. Kept (protected) objects stay in
    # $work/objects, so their assets are transitively protected too.
    for a in "$work"/assets/*; do
        [ -f "$a" ] || continue
        base=${a##*/}
        uuid=${base%%_*}
        case "$uuid" in
            00000000-*) continue ;;
        esac
        if grep -rqF -- "$uuid" \
            "$work/objects" "$work/settings" "$work/landdata" \
            "$work"/assets/*.xml "$work"/assets/*.lsl "$work"/assets/*.txt 2>/dev/null; then
            :
        else
            echo "   prune asset: $base"
            rm -f "$a"
        fi
    done
fi

# --- step 5: repackage ---------------------------------------------------------
[ -n "$OUT" ] || OUT="$(pwd)/scene-packaged.oar"
mkdir -p "$(dirname "$OUT")"
case "$OUT" in
    /*) : ;;
    *) OUT="$(pwd)/$OUT" ;;
esac

echo "== repackaging -> $OUT"
(
    cd "$work" || exit 1
    set -- archive.xml
    for d in assets landdata objects settings terrains; do
        [ -e "$d" ] && set -- "$@" "$d"
    done
    tar czf "$OUT" "$@" || { echo "error: tar failed" >&2; exit 1; }
)

# --- step 6: validate against cap ---------------------------------------------
size=$(stat -c %s "$OUT")
limit=$((CAP_MB * 1048576))
echo "== $OUT is ${size} bytes (cap ${CAP_MB} MB = ${limit} bytes)"
if [ "$size" -gt "$limit" ]; then
    echo "FAIL: over the cap. Biggest remaining members:"
    tar tzvf "$OUT" | sort -k3 -n -r | head -n 8 |
        while read -r _ _ sz rest; do printf '   %s %s\n' "$sz" "$rest"; done
    echo "Refusing to load. Drop more objects, or use -p, or raise -c."
    exit 1
fi
echo "OK: within cap."

# --- step 7: load into the live region ----------------------------------------
if [ "$LOAD" -eq 1 ] && [ "$DRY" -eq 0 ]; then
    echo "== load oar --merge $OUT"
    console "load oar --merge $OUT" || exit 1
fi

echo "DONE"
