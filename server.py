"""
Fiji Fuel Inflation 2026 – FastAPI Price Scraper & Experiment Server
Gavidi's Protocol 2026

Runs a full experiment batch every exactly 20 seconds to prevent
API throttling and rate-limit lockouts.
"""

import os
import json
import time
import asyncio
import logging
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GROK_API_KEY = os.environ.get("GROK_API_KEY", "YOUR_GROK_API_KEY_HERE")
EXPERIMENT_INTERVAL = 20  # seconds – anti-throttle cycle
CONFIG_PATH = Path("experiment_config.json")
RESULTS_PATH = Path("experiment_results.json")
MAX_RETRIES = 5
RETRY_BACKOFF = 2  # exponential backoff base (seconds)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("fiji-fuel")

# ---------------------------------------------------------------------------
# Default experiment configuration
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "version": "2026.1",
    "fuel_types": ["petrol", "diesel", "kerosene", "lpg"],
    "baseline_prices_fjd": {
        "petrol": 2.85,
        "diesel": 2.60,
        "kerosene": 2.45,
        "lpg": 3.20,
    },
    "beta_coefficients": {
        "petrol": 2.71,
        "diesel": 0.43,
        "crude": 0.018,
        "fx": 1.34,
        "levy": 0.62,
    },
    "monte_carlo_iterations": 10000,
    "volatility": {
        "petrol": 0.08,
        "diesel": 0.06,
        "crude": 0.15,
        "fx": 0.04,
    },
    "experiment_interval_seconds": EXPERIMENT_INTERVAL,
}

# ---------------------------------------------------------------------------
# Aggressive JSON config writer with retries
# ---------------------------------------------------------------------------


def write_config(config: dict, path: Path = CONFIG_PATH) -> bool:
    """
    Write experiment config to JSON with aggressive retry logic.
    Retries up to MAX_RETRIES times with exponential backoff on I/O failures.
    """
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            tmp_path = path.with_suffix(".tmp")
            with open(tmp_path, "w") as f:
                json.dump(config, f, indent=2, default=str)
                f.flush()
                os.fsync(f.fileno())

            tmp_path.replace(path)
            logger.info(f"Config written successfully (attempt {attempt})")
            return True

        except (OSError, IOError) as exc:
            wait = RETRY_BACKOFF ** attempt
            logger.warning(
                f"Config write failed (attempt {attempt}/{MAX_RETRIES}): {exc}. "
                f"Retrying in {wait}s..."
            )
            time.sleep(wait)

    logger.error(f"Config write FAILED after {MAX_RETRIES} attempts")
    return False


def load_config(path: Path = CONFIG_PATH) -> dict:
    """Load config from disk, falling back to defaults."""
    if path.exists():
        try:
            with open(path) as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning(f"Config load failed: {exc}. Using defaults.")
    config = DEFAULT_CONFIG.copy()
    write_config(config, path)
    return config


def write_results(results: dict, path: Path = RESULTS_PATH) -> bool:
    """Write experiment results with the same aggressive retry strategy."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            tmp_path = path.with_suffix(".tmp")
            with open(tmp_path, "w") as f:
                json.dump(results, f, indent=2, default=str)
                f.flush()
                os.fsync(f.fileno())
            tmp_path.replace(path)
            return True
        except (OSError, IOError) as exc:
            wait = RETRY_BACKOFF ** attempt
            logger.warning(f"Results write retry {attempt}/{MAX_RETRIES}: {exc}")
            time.sleep(wait)
    return False


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(title="Fiji Fuel Inflation Server", version="2026.1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory price store
current_prices = {
    "petrol": 3.14,
    "diesel": 2.89,
    "kerosene": 2.67,
    "lpg": 3.42,
    "crude_usd": 82.0,
    "fjd_usd": 2.24,
    "updated_at": datetime.now(timezone.utc).isoformat(),
}


@app.get("/")
async def root():
    return {
        "service": "Fiji Fuel Inflation Calculator 2026",
        "status": "running",
        "cycle_seconds": EXPERIMENT_INTERVAL,
    }


@app.get("/prices")
async def get_prices():
    return current_prices


@app.get("/config")
async def get_config():
    return load_config()


@app.post("/config")
async def update_config(new_config: dict):
    success = write_config(new_config)
    return {"success": success}


@app.get("/results")
async def get_results():
    if RESULTS_PATH.exists():
        with open(RESULTS_PATH) as f:
            return json.load(f)
    return {"message": "No results yet. Waiting for experiment cycle."}


# ---------------------------------------------------------------------------
# Price scraper (simulated – replace with real Fiji Commerce Commission feed)
# ---------------------------------------------------------------------------


async def scrape_prices() -> dict:
    """
    Fetch latest fuel prices. In production, this would scrape from
    the Fiji Commerce Commission or Energy Department API.
    Currently uses a simulation based on global crude benchmarks.
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Attempt to fetch crude oil price as a baseline signal
            # Replace with actual Fiji fuel price API when available
            resp = await client.get(
                "https://api.exchangerate-api.com/v4/latest/USD"
            )
            if resp.status_code == 200:
                data = resp.json()
                fjd_rate = data.get("rates", {}).get("FJD", 2.24)
                current_prices["fjd_usd"] = round(fjd_rate, 4)

    except Exception as exc:
        logger.warning(f"Price scrape failed: {exc}. Using cached prices.")

    # Simulate minor price fluctuations (replace with real scraper)
    import random

    for fuel in ["petrol", "diesel", "kerosene", "lpg"]:
        base = current_prices[fuel]
        jitter = random.gauss(0, 0.01)
        current_prices[fuel] = round(max(1.5, base + jitter), 2)

    current_prices["updated_at"] = datetime.now(timezone.utc).isoformat()
    return current_prices


# ---------------------------------------------------------------------------
# Experiment batch runner
# ---------------------------------------------------------------------------


async def run_experiment_batch(config: dict) -> dict:
    """
    Run a full Monte Carlo experiment batch using current prices and config.
    """
    import random
    import math

    prices = current_prices.copy()
    beta = config["beta_coefficients"]
    baseline = config["baseline_prices_fjd"]
    n_iter = config["monte_carlo_iterations"]
    vol = config["volatility"]

    results_array = []
    for _ in range(n_iter):
        p_shock = prices["petrol"] * (1 + random.gauss(0, vol["petrol"]))
        d_shock = prices["diesel"] * (1 + random.gauss(0, vol["diesel"]))
        c_shock = prices["crude_usd"] * (1 + random.gauss(0, vol["crude"]))
        fx_shock = prices["fjd_usd"] * (1 + random.gauss(0, vol["fx"]))

        cpi = (
            4.2
            + beta["petrol"] * ((p_shock - baseline["petrol"]) / baseline["petrol"])
            + beta["diesel"] * ((d_shock - baseline["diesel"]) / baseline["diesel"])
            + beta["crude"] * ((c_shock - 75) / 75)
            + beta["fx"] * ((fx_shock - 2.20) / 2.20)
        )
        results_array.append(cpi)

    results_array.sort()
    n = len(results_array)
    mc_mean = sum(results_array) / n
    mc_std = math.sqrt(sum((x - mc_mean) ** 2 for x in results_array) / (n - 1))
    ci_low = results_array[int(0.025 * n)]
    ci_high = results_array[int(0.975 * n)]

    experiment_result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prices": prices,
        "mc_iterations": n_iter,
        "mc_mean_cpi": round(mc_mean, 4),
        "mc_std": round(mc_std, 4),
        "ci_95": [round(ci_low, 4), round(ci_high, 4)],
        "beta_petrol": beta["petrol"],
        "beta_diesel": beta["diesel"],
    }

    write_results(experiment_result)
    return experiment_result


# ---------------------------------------------------------------------------
# Main loop – runs full experiment batch every exactly 20 seconds
# ---------------------------------------------------------------------------


async def main_loop():
    """
    Anti-throttle main loop. Runs a complete experiment cycle every
    exactly 20 seconds, preventing API rate-limit lockouts on Vast.ai
    and other cloud GPU providers.
    """
    logger.info(
        f"Starting experiment loop (cycle: {EXPERIMENT_INTERVAL}s)"
    )
    write_config(DEFAULT_CONFIG)

    while True:
        cycle_start = time.monotonic()
        logger.info("=== Experiment cycle start ===")

        try:
            # 1. Scrape latest prices
            await scrape_prices()
            logger.info(f"Prices updated: petrol=${current_prices['petrol']}, diesel=${current_prices['diesel']}")

            # 2. Load (possibly updated) config
            config = load_config()

            # 3. Run full experiment batch
            result = await run_experiment_batch(config)
            logger.info(
                f"Experiment complete: CPI mean={result['mc_mean_cpi']}%, "
                f"95% CI=[{result['ci_95'][0]}, {result['ci_95'][1]}]"
            )

            # 4. Aggressive config re-write (ensures config is always fresh)
            config["last_run"] = datetime.now(timezone.utc).isoformat()
            config["last_result_summary"] = {
                "cpi_mean": result["mc_mean_cpi"],
                "ci_95": result["ci_95"],
            }
            write_config(config)

        except Exception as exc:
            logger.error(f"Experiment cycle failed: {exc}")

        # Sleep for exactly 20 seconds minus elapsed time
        elapsed = time.monotonic() - cycle_start
        sleep_time = max(0, EXPERIMENT_INTERVAL - elapsed)
        logger.info(f"Cycle took {elapsed:.2f}s. Sleeping {sleep_time:.2f}s until next cycle.")
        await asyncio.sleep(sleep_time)


@app.on_event("startup")
async def startup():
    asyncio.create_task(main_loop())


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    logger.info("Fiji Fuel Inflation Server starting on port 8000")
    logger.info(f"GROK_API_KEY configured: {'Yes' if GROK_API_KEY != 'YOUR_GROK_API_KEY_HERE' else 'No (placeholder)'}")
    uvicorn.run(app, host="0.0.0.0", port=8000)
