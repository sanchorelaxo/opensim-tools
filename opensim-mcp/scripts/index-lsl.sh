#!/bin/bash
# index-lsl.sh — Build the LSL knowledge base from PDFs
# Usage: bash index-lsl.sh [--rebuild]

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
DB_DIR="$SKILL_DIR"

python3 "$SCRIPT_DIR/lsl-search.sh" --rebuild