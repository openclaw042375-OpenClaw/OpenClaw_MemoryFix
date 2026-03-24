#!/bin/bash
# ============================================
# OpenClaw Memory Stack — Sync & Start (Linux/Mac)
# ============================================
#
# This script:
#   1. Exports LCM conversation summaries as markdown
#   2. Updates the QMD search index
#   3. Generates vector embeddings
#   4. Starts the QMD MCP daemon
#
# SETUP: Edit QMD_DATA_DIR below to match your installation.
# ============================================

set -e

QMD_DATA_DIR="${QMD_DATA_DIR:-$HOME/qmd-data}"
export QMD_CONFIG_DIR="$QMD_DATA_DIR/config"
export XDG_CACHE_HOME="$QMD_DATA_DIR/cache"

echo "[1/4] Exporting LCM summaries..."
cd "$QMD_DATA_DIR/scripts"
node export-lcm-summaries.js --output "$QMD_DATA_DIR/summaries"

echo "[2/4] Updating QMD index..."
qmd update

echo "[3/4] Generating embeddings..."
qmd embed

echo "[4/4] Starting QMD MCP daemon on port 8181..."
qmd mcp --http --daemon --port 8181

echo "Done. QMD MCP server is running at http://localhost:8181/mcp"
