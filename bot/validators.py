import re

def validate_symbol(symbol: str) -> str:
    """
    Validates and returns the standardized uppercase symbol.
    """
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    
    cleaned = symbol.strip().upper()
    if not re.match(r"^[A-Z0-9]{3,20}$", cleaned):
        raise ValueError(f"Invalid symbol format: '{symbol}'. Symbols should be alphanumeric (e.g., BTCUSDT).")
    
    return cleaned

def validate_side(side: str) -> str:
    """
    Validates and returns the standardized uppercase side (BUY/SELL).
    """
    if not side:
        raise ValueError("Side cannot be empty.")
    
    cleaned = side.strip().upper()
    if cleaned not in ("BUY", "SELL"):
        raise ValueError(f"Invalid side: '{side}'. Side must be either BUY or SELL.")
    return cleaned

def validate_order_type(order_type: str) -> str:
    """
    Validates and returns the standardized uppercase order type.
    """
    if not order_type:
        raise ValueError("Order type cannot be empty.")
        
    cleaned = order_type.strip().upper()
    valid_types = ("LIMIT", "MARKET", "STOP_MARKET", "STOP_LIMIT")
    if cleaned not in valid_types:
        raise ValueError(f"Invalid order type: '{order_type}'. Must be one of: {', '.join(valid_types)}.")
    return cleaned

def validate_quantity(quantity) -> float:
    """
    Validates that quantity is a number greater than 0.
    """
    try:
        val = float(quantity)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid quantity: '{quantity}'. Quantity must be a valid number.")
        
    if val <= 0:
        raise ValueError(f"Quantity must be greater than zero. Got {val}.")
    return val

def validate_price(price) -> float:
    """
    Validates that price is a number greater than 0.
    """
    try:
        val = float(price)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid price: '{price}'. Price must be a valid number.")
        
    if val <= 0:
        raise ValueError(f"Price must be greater than zero. Got {val}.")
    return val

def validate_stop_price(stop_price) -> float:
    """
    Validates that stop price is a number greater than 0.
    """
    try:
        val = float(stop_price)
    except (ValueError, TypeError):
        raise ValueError(f"Invalid stop price: '{stop_price}'. Stop price must be a valid number.")
        
    if val <= 0:
        raise ValueError(f"Stop price must be greater than zero. Got {val}.")
    return val
