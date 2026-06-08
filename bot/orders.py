from bot.logging_config import logger

def place_order(client, symbol: str, side: str, order_type: str, quantity: float, price: float = None, stop_price: float = None, time_in_force: str = "GTC") -> dict:
    """
    Constructs and sends an order request to the Binance Futures API using the provided client.
    
    Parameters:
        client: The BinanceFuturesClient instance.
        symbol: The trading symbol, e.g., 'BTCUSDT'.
        side: The trade side, either 'BUY' or 'SELL'.
        order_type: 'MARKET', 'LIMIT', 'STOP_MARKET', or 'STOP_LIMIT'.
        quantity: The size of the order.
        price: The price for LIMIT or STOP_LIMIT orders.
        stop_price: The trigger price for STOP_MARKET or STOP_LIMIT orders.
        time_in_force: Time in Force instruction, e.g., 'GTC', 'IOC', 'FOK'.
        
    Returns:
        dict: The response payload from the Binance API.
    """
    params = {
        "symbol": symbol,
        "side": side,
        "quantity": str(quantity),
    }
    
    # Map the high-level order types to the exact API types expected by Binance Futures.
    if order_type == "LIMIT":
        if price is None:
            raise ValueError("Price is required for LIMIT orders.")
        params["type"] = "LIMIT"
        params["price"] = str(price)
        params["timeInForce"] = time_in_force
        
    elif order_type == "MARKET":
        params["type"] = "MARKET"
        
    elif order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("Stop price is required for STOP_MARKET orders.")
        params["type"] = "STOP_MARKET"
        params["stopPrice"] = str(stop_price)
        
    elif order_type == "STOP_LIMIT":
        if price is None:
            raise ValueError("Price is required for STOP_LIMIT orders.")
        if stop_price is None:
            raise ValueError("Stop price is required for STOP_LIMIT orders.")
        # Binance API expects the type 'STOP' for a Stop-Limit order.
        params["type"] = "STOP"
        params["price"] = str(price)
        params["stopPrice"] = str(stop_price)
        params["timeInForce"] = time_in_force
        
    else:
        raise ValueError(f"Unsupported order type: {order_type}")
        
    logger.info(f"Submitting order request: {side} {order_type} | Symbol: {symbol} | Quantity: {quantity}")
    if price is not None:
        logger.info(f"Order parameters: Price: {price}")
    if stop_price is not None:
        logger.info(f"Order parameters: Stop Price: {stop_price}")
        
    try:
        response = client._send_request("POST", "/fapi/v1/order", params=params, signed=True)
        
        order_id = response.get("orderId")
        status = response.get("status")
        logger.info(f"Order placed successfully! Order ID: {order_id} | Status: {status}")
        return response
    except Exception as e:
        logger.error(f"Order placement failed: {e}")
        raise
