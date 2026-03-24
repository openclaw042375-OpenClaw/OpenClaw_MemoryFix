@echo off
REM ============================================
REM OpenClaw Memory Stack — Sync & Start (Windows)
REM ============================================
REM
REM This script:
REM   1. Exports LCM conversation summaries as markdown
REM   2. Updates the QMD search index
REM   3. Generates vector embeddings
REM   4. Starts the QMD MCP daemon
REM
REM SETUP: Edit the two paths below to match your installation.
REM ============================================

set QMD_DATA_DIR=D:\qmd-data
set QMD_CONFIG_DIR=%QMD_DATA_DIR%\config
set XDG_CACHE_HOME=%QMD_DATA_DIR%\cache

echo [1/4] Exporting LCM summaries...
cd /d %QMD_DATA_DIR%\scripts
node export-lcm-summaries.js --output %QMD_DATA_DIR%\summaries
if errorlevel 1 (
    echo ERROR: LCM export failed.
    pause
    exit /b 1
)

echo [2/4] Updating QMD index...
qmd update
if errorlevel 1 (
    echo ERROR: QMD update failed.
    pause
    exit /b 1
)

echo [3/4] Generating embeddings...
qmd embed
if errorlevel 1 (
    echo ERROR: QMD embed failed.
    pause
    exit /b 1
)

echo [4/4] Starting QMD MCP daemon on port 8181...
qmd mcp --http --daemon --port 8181

echo Done. QMD MCP server is running at http://localhost:8181/mcp
