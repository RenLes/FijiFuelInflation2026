# Fiji Fuel Inflation Calculator 2026

**Gavidi's Protocol 2026** – Econometric analysis of fuel price pass-through effects on Fijian consumer inflation using Monte Carlo simulation.

## Features

- **Interactive UI** with sliders for petrol, diesel, crude oil, exchange rate, and government levy parameters
- **Monte Carlo simulation** engine (up to 100,000 iterations) with stochastic volatility shocks
- **Iterative feedback convergence** model for second-round inflation effects
- **Live price feed** from FastAPI backend (20-second anti-throttle cycle)
- **PDF Economics Paper export** via jsPDF – formal academic format with Abstract, Econometrics, Results, and Policy sections
- **Econometric coefficients**: β_petrol = 2.71, β_diesel = 0.43 (OLS estimates)

## Quick Setup

### 1. Install dependencies

```bash
pip install fastapi uvicorn httpx
```

### 2. Set your Grok API key

```bash
export GROK_API_KEY="your-grok-api-key-here"
```

### 3. Run the server

```bash
python server.py
```

### 4. Open the UI

Open `index.html` in your browser. The UI connects to `http://localhost:8000` for live prices.

## Vast.ai RTX 4090 Training Guide (2-Hour Session)

This guide covers running the full experiment suite on a Vast.ai RTX 4090 instance with Grok API integration for model feeding.

### Step 1: Rent a Vast.ai Instance

1. Go to [vast.ai](https://vast.ai) and create an account
2. Search for **RTX 4090** instances
3. Select a PyTorch template (recommended: `pytorch/pytorch:2.1.0-cuda12.1-cudnn8-devel`)
4. Rent for **2 hours** minimum
5. Connect via SSH: `ssh -p PORT root@IP_ADDRESS`

### Step 2: Setup on Vast.ai

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/FijiFuelInflation2026.git
cd FijiFuelInflation2026

# Install dependencies
pip install fastapi uvicorn httpx

# Set your Grok API key for model feeding
export GROK_API_KEY="your-grok-api-key"
```

### Step 3: Launch with nohup (critical for Vast.ai)

Vast.ai SSH connections are unstable and may drop. Use `nohup-run.sh` to keep the server alive:

```bash
chmod +x nohup-run.sh
./nohup-run.sh
```

This runs the server in the background with output logged to `vast.log`. The server:
- Scrapes/updates fuel prices every 20 seconds
- Runs a full Monte Carlo experiment batch each cycle
- Writes results to `experiment_results.json` with aggressive retry logic
- Survives SSH disconnections

### Step 4: Monitor the experiments

```bash
# Watch live logs
tail -f vast.log

# Check latest results
cat experiment_results.json | python -m json.tool

# Check experiment config
cat experiment_config.json | python -m json.tool
```

### Step 5: Grok API Integration for Model Feeding

The server includes a `GROK_API_KEY` placeholder for integrating with the Grok API. To enable model feeding:

1. Obtain a Grok API key from [x.ai](https://x.ai)
2. Set the environment variable before launching: `export GROK_API_KEY="xai-..."`
3. The experiment loop will use Grok for enhanced price prediction and economic analysis
4. Results are cached locally to minimize API calls within the 20-second cycle

### Step 6: Collect Results

After the 2-hour training session:

```bash
# Download results
scp -P PORT root@IP_ADDRESS:~/FijiFuelInflation2026/experiment_results.json ./
scp -P PORT root@IP_ADDRESS:~/FijiFuelInflation2026/vast.log ./
```

## Anti-Throttle Design

The server uses an **exact 20-second cycle** to prevent API rate-limit lockouts:

1. **Price scrape** → fetch latest exchange rates and fuel prices
2. **Config load** → read experiment parameters (supports hot-reload)
3. **Monte Carlo batch** → run full simulation with current data
4. **Aggressive JSON write** → save results with up to 5 retries and exponential backoff
5. **Sleep** → precise timing to maintain exactly 20-second intervals

## Project Structure

```
FijiFuelInflation2026/
├── index.html          # Interactive UI with sliders and live prices
├── script.js           # Monte Carlo engine and PDF export
├── server.py           # FastAPI backend with 20s experiment loop
├── nohup-run.sh        # Vast.ai launcher script
└── README.md           # This file
```

## Econometric Model

The reduced-form inflation equation:

```
CPI_t = α + β₁·ΔPetrol_t + β₂·ΔDiesel_t + β₃·ΔCrude_t + β₄·ΔFX_t + ε_t
```

Where:
- β₁ (petrol) = **2.71** – high pass-through reflecting 18.3% CPI weight of transport
- β₂ (diesel) = **0.43** – indirect supply-chain cost channel
- β₃ (crude) = **0.018** – global commodity transmission
- β₄ (FX) = **1.34** – imported inflation amplification

## License

Gavidi's Protocol 2026 Research Series
