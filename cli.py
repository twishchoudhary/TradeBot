import argparse
import sys
import os
from datetime import datetime
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich import print as rprint

# Ensure root package is in import path if running from root
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from bot.logging_config import setup_logging, logger
from bot.client import BinanceFuturesClient, BinanceError, BinanceAPIError, BinanceNetworkError
from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price
)
from bot.orders import place_order

# Initialize Rich Console
console = Console()

# Load environment variables from .env file
load_dotenv()

def format_time(ms) -> str:
    """Formats timestamp in milliseconds to local human-readable time."""
    if not ms:
        return "N/A"
    return datetime.fromtimestamp(ms / 1000.0).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]

def prompt_symbol() -> str:
    while True:
        symbol = Prompt.ask("[bold cyan]Enter trading symbol[/] (e.g., BTCUSDT, ETHUSDT)")
        try:
            return validate_symbol(symbol)
        except ValueError as e:
            console.print(f"[bold red]Validation Error:[/] {e}")

def prompt_side() -> str:
    side = Prompt.ask("[bold cyan]Select Side[/]", choices=["BUY", "SELL"], default="BUY")
    return validate_side(side)

def prompt_order_type() -> str:
    order_type = Prompt.ask(
        "[bold cyan]Select Order Type[/]", 
        choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"], 
        default="MARKET"
    )
    return validate_order_type(order_type)

def prompt_quantity() -> float:
    while True:
        qty = Prompt.ask("[bold cyan]Enter Quantity[/] (number of contracts)")
        try:
            return validate_quantity(qty)
        except ValueError as e:
            console.print(f"[bold red]Validation Error:[/] {e}")

def prompt_price() -> float:
    while True:
        price = Prompt.ask("[bold cyan]Enter Limit Price[/]")
        try:
            return validate_price(price)
        except ValueError as e:
            console.print(f"[bold red]Validation Error:[/] {e}")

def prompt_stop_price() -> float:
    while True:
        stop_price = Prompt.ask("[bold cyan]Enter Stop/Trigger Price[/]")
        try:
            return validate_stop_price(stop_price)
        except ValueError as e:
            console.print(f"[bold red]Validation Error:[/] {e}")

def display_order_result(response: dict):
    """Prints a beautiful table summarizing the order response from Binance."""
    console.print(Panel("[bold green]✓ Order Executed / Placed Successfully![/]", border_style="green"))
    
    table = Table(title="Order Response Details", border_style="cyan")
    table.add_column("Property", style="bold yellow")
    table.add_column("Value", style="white")
    
    table.add_row("Order ID", str(response.get("orderId", "N/A")))
    table.add_row("Symbol", str(response.get("symbol", "N/A")))
    table.add_row("Status", str(response.get("status", "N/A")))
    table.add_row("Side", str(response.get("side", "N/A")))
    table.add_row("Type", str(response.get("type", "N/A")))
    table.add_row("Client Order ID", str(response.get("clientOrderId", "N/A")))
    
    # Quantity formatting
    orig_qty = response.get("origQty", "0.0")
    exec_qty = response.get("executedQty", "0.0")
    table.add_row("Original Quantity", str(orig_qty))
    table.add_row("Executed Quantity", str(exec_qty))
    
    # Pricing logic
    avg_price = response.get("avgPrice")
    if not avg_price or float(avg_price) == 0.0:
        avg_price = response.get("price", "N/A")
        
    table.add_row("Price / Avg Price", str(avg_price))
    
    # Conditional stop price if relevant
    stop_p = response.get("stopPrice")
    if stop_p and float(stop_p) > 0.0:
        table.add_row("Stop Price", str(stop_p))
        
    update_time = response.get("updateTime")
    table.add_row("Transaction Time", format_time(update_time))
    
    console.print(table)

def run_interactive(client: BinanceFuturesClient):
    """Launches the interactive CLI wizard."""
    console.print(Panel.fit(
        "[bold green]Binance Futures Testnet Trading Bot[/]\n"
        "[dim]Interactive Order Placement Wizard[/]",
        border_style="cyan"
    ))
    
    try:
        symbol = prompt_symbol()
        side = prompt_side()
        order_type = prompt_order_type()
        quantity = prompt_quantity()
        
        price = None
        if order_type in ("LIMIT", "STOP_LIMIT"):
            price = prompt_price()
            
        stop_price = None
        if order_type in ("STOP_MARKET", "STOP_LIMIT"):
            stop_price = prompt_stop_price()
            
        # Build Order Summary
        summary_text = (
            f"[bold cyan]Symbol:[/] {symbol}\n"
            f"[bold cyan]Side:[/] {side}\n"
            f"[bold cyan]Order Type:[/] {order_type}\n"
            f"[bold cyan]Quantity:[/] {quantity}"
        )
        if price is not None:
            summary_text += f"\n[bold cyan]Limit Price:[/] {price}"
        if stop_price is not None:
            summary_text += f"\n[bold cyan]Stop Price:[/] {stop_price}"
            
        console.print(Panel(summary_text, title="Order Request Summary", border_style="yellow"))
        
        confirm = Confirm.ask("Do you want to send this order to Binance Futures Testnet?")
        if not confirm:
            console.print("[yellow]Order placement cancelled.[/]")
            return
            
        # Execute placement
        with console.status("[bold green]Sending order to Binance Futures...[/]"):
            response = place_order(
                client, 
                symbol=symbol, 
                side=side, 
                order_type=order_type, 
                quantity=quantity, 
                price=price, 
                stop_price=stop_price
            )
            
        display_order_result(response)
        
    except Exception as e:
        console.print(Panel(f"[bold red]Error:[/] {e}", title="Order Execution Failed", border_style="red"))

def run_command_line(args, client: BinanceFuturesClient):
    """Executes a command-line parameters-driven order."""
    try:
        # Validate arguments using validation layers
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.type)
        quantity = validate_quantity(args.qty)
        
        price = None
        if order_type in ("LIMIT", "STOP_LIMIT"):
            if args.price is None:
                console.print("[bold red]Error:[/] Price is required for LIMIT and STOP_LIMIT orders. Use --price or -p.")
                sys.exit(1)
            price = validate_price(args.price)
            
        stop_price = None
        if order_type in ("STOP_MARKET", "STOP_LIMIT"):
            if args.stop_price is None:
                console.print("[bold red]Error:[/] Stop price is required for STOP_MARKET and STOP_LIMIT orders. Use --stop-price or -sp.")
                sys.exit(1)
            stop_price = validate_stop_price(args.stop_price)
            
        # Display Request Summary
        summary = (
            f"[bold cyan]Symbol:[/] {symbol}\n"
            f"[bold cyan]Side:[/] {side}\n"
            f"[bold cyan]Order Type:[/] {order_type}\n"
            f"[bold cyan]Quantity:[/] {quantity}"
        )
        if price is not None:
            summary += f"\n[bold cyan]Limit Price:[/] {price}"
        if stop_price is not None:
            summary += f"\n[bold cyan]Stop Price:[/] {stop_price}"
            
        console.print(Panel(summary, title="Order Request Summary", border_style="cyan"))
        
        # Place order
        with console.status("[bold green]Sending order to Binance Futures...[/]"):
            response = place_order(
                client,
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
                time_in_force=args.time_in_force
            )
            
        display_order_result(response)
        
    except ValueError as e:
        console.print(Panel(f"[bold red]Validation Error:[/] {e}", title="Invalid Input", border_style="red"))
        sys.exit(1)
    except Exception as e:
        console.print(Panel(f"[bold red]Execution Error:[/] {e}", title="Error Placing Order", border_style="red"))
        sys.exit(1)

def main():
    # Setup initial logging
    setup_logging("trading_bot.log")
    
    # Define argument parsing
    parser = argparse.ArgumentParser(description="Simplified Trading Bot for Binance Futures Testnet (USDT-M)")
    
    parser.add_argument("-s", "--symbol", help="Trading pair symbol (e.g. BTCUSDT)")
    parser.add_argument("-d", "--side", help="Trade direction (BUY or SELL)")
    parser.add_argument("-t", "--type", help="Order type (MARKET, LIMIT, STOP_MARKET, STOP_LIMIT)")
    parser.add_argument("-q", "--qty", help="Quantity of contract units to buy/sell")
    parser.add_argument("-p", "--price", help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("-sp", "--stop-price", help="Stop trigger price (required for STOP_MARKET / STOP_LIMIT)")
    parser.add_argument("-tif", "--time-in-force", default="GTC", help="Time In Force (GTC, IOC, FOK). Default is GTC")
    
    parser.add_argument("-i", "--interactive", action="store_true", help="Force launch the interactive wizard")
    parser.add_argument("-m", "--mock", action="store_true", help="Run bot in dry-run simulation mode")
    parser.add_argument("--ping", action="store_true", help="Ping connectivity to the Binance server and exit")
    parser.add_argument("--balance", action="store_true", help="Fetch and print futures account balance and exit")
    
    args = parser.parse_args()
    
    # Determine if credentials should be loaded from env or prompted
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    mock_mode = args.mock
    
    # Decide if we are running interactively
    # Interactive if forced via -i, or if no order placement / action arguments are provided
    is_interactive = args.interactive or (
        not args.ping and not args.balance and 
        (not args.symbol and not args.side and not args.type and not args.qty)
    )
    
    if not mock_mode and (not api_key or not api_secret):
        if is_interactive:
            console.print("[bold yellow]Missing Credentials:[/] Binance API key and secret not found in environment or .env file.")
            choice = Prompt.ask(
                "How would you like to proceed?",
                choices=["1. Run in Mock/Simulation mode (no keys required)", "2. Enter API credentials manually now", "3. Exit"],
                default="1"
            )
            if choice == "3. Exit":
                console.print("[red]Exiting application.[/]")
                sys.exit(0)
            elif choice == "2. Enter API credentials manually now":
                api_key = Prompt.ask("[bold cyan]Enter Binance Futures Testnet API Key[/]", password=True)
                api_secret = Prompt.ask("[bold cyan]Enter Binance Futures Testnet API Secret[/]", password=True)
                save_env = Confirm.ask("Would you like to save these credentials to a .env file for future runs?")
                if save_env:
                    try:
                        with open(".env", "w") as f:
                            f.write(f"BINANCE_API_KEY={api_key}\n")
                            f.write(f"BINANCE_API_SECRET={api_secret}\n")
                        console.print("[bold green]Credentials saved to .env file.[/]")
                    except Exception as e:
                        console.print(f"[bold red]Failed to write .env file:[/] {e}")
            else:
                mock_mode = True
        else:
            console.print("[bold red]Error:[/] API credentials missing. Set BINANCE_API_KEY and BINANCE_API_SECRET, or use --mock.")
            sys.exit(1)
            
    # Initialize client
    try:
        client = BinanceFuturesClient(
            api_key=api_key if not mock_mode else None,
            api_secret=api_secret if not mock_mode else None,
            mock_mode=mock_mode
        )
    except Exception as e:
        console.print(Panel(f"[bold red]Initialization Error:[/] {e}", title="Client Startup Failed", border_style="red"))
        sys.exit(1)
        
    # Execute commands
    if args.ping:
        with console.status("[bold green]Pinging Binance Futures server...[/]"):
            success = client.ping()
        if success:
            console.print("[bold green]✓ Connection Successful! Binance Futures server is reachable.[/]")
            sys.exit(0)
        else:
            console.print("[bold red]✗ Connection Failed. Could not ping Binance Futures server.[/]")
            sys.exit(1)
            
    elif args.balance:
        try:
            with console.status("[bold green]Fetching account balances...[/]"):
                balances = client.get_balance()
                
            table = Table(title="Binance Futures Account Balances", border_style="cyan")
            table.add_column("Asset", style="bold yellow")
            table.add_column("Wallet Balance", style="white")
            table.add_column("Withdraw Available", style="white")
            
            has_balance = False
            for b in balances:
                bal = float(b.get("balance", 0.0))
                avail = float(b.get("withdrawAvailable", 0.0))
                if bal > 0 or avail > 0:
                    table.add_row(b.get("asset"), f"{bal:.4f}", f"{avail:.4f}")
                    has_balance = True
                    
            if not has_balance:
                console.print("[yellow]No assets with active balance found.[/]")
            else:
                console.print(table)
            sys.exit(0)
            
        except Exception as e:
            console.print(Panel(f"[bold red]Error:[/] {e}", title="Fetch Balance Failed", border_style="red"))
            sys.exit(1)
            
    elif is_interactive:
        run_interactive(client)
        
    else:
        # Require all main placing parameters if command line mode was invoked
        missing = []
        if not args.symbol: missing.append("--symbol")
        if not args.side: missing.append("--side")
        if not args.type: missing.append("--type")
        if not args.qty: missing.append("--qty")
        
        if missing:
            console.print(f"[bold red]Error:[/] Missing required arguments: {', '.join(missing)}")
            console.print("Run 'python cli.py --help' to see all options, or run with no arguments for interactive mode.")
            sys.exit(1)
            
        run_command_line(args, client)

if __name__ == "__main__":
    main()
