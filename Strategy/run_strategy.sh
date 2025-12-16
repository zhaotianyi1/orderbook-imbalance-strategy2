#!/bin/bash

# ============================================================================
# Order Book Imbalance Momentum Strategy Runner
# ============================================================================

set -e

STRATEGY_NAME="OrderBookImbalanceMomentum"
STRATEGY_SO="${STRATEGY_NAME}.so"

SS_DIR="/path/to/strategy_studio"
SS_BIN="${SS_DIR}/bin/StrategyStudio"
SS_STRATEGIES="${SS_DIR}/strategies"

DATA_DIR="../data/raw"
RESULTS_DIR="../Analysis/Results"

START_DATE="2021-11-05"
END_DATE="2021-11-05"
SYMBOL="SPY"

log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $*"
}

error() {
    echo "[ERROR] $*" >&2
    exit 1
}

log "Starting ${STRATEGY_NAME} backtest..."

log "Step 1/3: Compiling strategy..."
make clean
make || error "Compilation failed"

log "Compilation successful: ${STRATEGY_SO}"

log "Step 2/3: Preparing results directory..."
mkdir -p "${RESULTS_DIR}"

log "Step 3/3: Ready to run backtest"
log "  Strategy: ${STRATEGY_NAME}"
log "  Date Range: ${START_DATE} to ${END_DATE}"
log "  Symbol: ${SYMBOL}"

log "============================================================================"
log "Build complete! For analysis, run:"
log "  cd ../Analysis"
log "  python run_analysis.py"
log "============================================================================"

