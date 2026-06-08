# Simplified Binance Futures Testnet Trading Bot

A structured, production-grade Python 3 CLI application for placing orders on the Binance Futures Testnet (USDT-M). This bot includes automatic clock drift synchronization, comprehensive input validation, structured logging, dry-run simulation mode, and a beautiful interactive UI using [Rich](https://github.com/Textualize/rich).

---

## Features

- **USDT-M Futures Support**: Place orders on the Binance Futures Testnet (`https://testnet.binancefuture.com`).
- **Four Order Types Supported**:
  - `MARKET` (executes immediately at current mark price).
  - `LIMIT` (requires limit price and `timeInForce`).
  - `STOP_MARKET` (requires trigger stop price).
  - `STOP_LIMIT` (requires both limit price and trigger stop price).
- **Two Interface Modes**:
  - **Standard CLI**: Run automated orders passing flags (perfect for script automation).
  - **Interactive Wizard**: A beautiful CLI wizard that guides you step-by-step through order setup, performs inputs validation, and shows details before execution.
- **Robust Client Utilities**:
  - **Time Drift Correction**: Automatically queries Binance server time (`/fapi/v1/time`) to sync timestamps, preventing clock-drift errors (`-1021`).
  - **Ping Tool**: Verify connection/latency.
  - **Balance Tool**: Fetch and display your current USDT-M wallet assets and withdrawable margins.
  - **Mock Mode**: Run and test the entire application workflow without needing live Binance API keys.
- **Detailed Structured Logging**: Every request, response, error, and clock synchronization is recorded in `trading_bot.log` with sensitive fields redacted.

---

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance Futures REST Client & signature generator
    orders.py          # Order assembly & execution service
    validators.py      # Input validation (symbol, side, quantity, price)
    logging_config.py  # Structured file & console logging setup
  cli.py               # CLI entry point and interactive wizard
  tests/
    test_bot.py        # Comprehensive unit & mock tests
  requirements.txt     # Python package dependencies
  README.md            # Setup and user guide
  trading_bot.log      # Output log file (generated during execution)
```

---

## Setup Instructions

### 1. Prerequisites
- Python 3.9+ installed.
- A Binance Futures Testnet account. If you do not have one:
  1. Go to the [Binance Futures Testnet](https://testnet.binancefuture.com) registration page.
  2. Create/log in to your account.
  3. Generate your API Key and Secret Key from the testnet dashboard.

### 2. Installation
Clone this repository (or unzip the folder), enter the project directory, and set up a Python virtual environment:

```bash
# Navigate to the project directory
cd Primetrade

# Create virtual environment
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On Windows, use `.venv\Scripts\activate`

# Upgrade pip and install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. API Credentials Configuration
To connect to the live Testnet, create a `.env` file in the root directory and add your Binance API keys:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

*Note: If no `.env` file or environment variables are found on startup, the interactive wizard will ask you whether to input your keys manually or run in simulation (mock) mode.*

---

## How to Run

Activate your virtual environment (`source .venv/bin/activate`) before running commands.

### 1. Interactive Mode (Recommended)
Launch the interactive order placement wizard by running the script without arguments:
```bash
python cli.py
```
This wizard will prompt you for the trading symbol, side (BUY/SELL), order type, quantity, and limit/stop prices if applicable, then display a summary before confirming the execution.

### 2. Standard CLI Mode (Automated)
Submit order parameters directly from the terminal. Note that validator layers will check all parameters before execution.

#### Place a MARKET Order
```bash
python cli.py -s BTCUSDT -d BUY -t MARKET -q 0.005
```

#### Place a LIMIT Order
```bash
python cli.py -s BTCUSDT -d BUY -t LIMIT -q 0.002 -p 67500.0
```

#### Place a STOP_MARKET Order
```bash
python cli.py -s BTCUSDT -d SELL -t STOP_MARKET -q 0.01 -sp 67000.0
```

#### Place a STOP_LIMIT Order
```bash
python cli.py -s BTCUSDT -d SELL -t STOP_LIMIT -q 0.005 -p 66900.0 -sp 67000.0
```

---

## Utilities & Testing Commands

### Connectivity Test (Ping)
Check if the bot can reach the Binance Futures Testnet:
```bash
python cli.py --ping
```

### Fetch Account Balance
Get a quick breakdown of your futures account margin and wallet assets:
```bash
python cli.py --balance
```

### Mock Mode (Dry Run)
Simulate order flow, credentials onboarding, validation, and table outputs without hitting live Binance servers or requiring API keys:
- **Interactive wizard dry run**:
  ```bash
  python cli.py --mock
  ```
- **Command-line dry run**:
  ```bash
  python cli.py -s ETHUSDT -d SELL -t LIMIT -q 1.5 -p 3850 -m
  ```

---

## Running Automated Tests

Run the test suite using Python's built-in `unittest` module:
```bash
python -m unittest tests/test_bot.py -v
```

---

## Assumptions & Design Choices

1. **Precision & Scale**: All quantities and prices are converted to string format before sending to the API. This prevents floating-point serialization errors.
2. **Clock Drift**: Local clocks can drift and cause `-1021` errors. The `BinanceFuturesClient` syncs with the server time on startup and automatically retries with a fresh sync if a drift error occurs mid-session.
3. **One-way Position Mode**: The bot assumes One-way Mode (default) when sending orders (using the standard position side).
4. **Mock Execution**: Mock/simulation mode mimics real API behavior and returns randomized, realistic transaction IDs and parameters for testing.
