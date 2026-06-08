import hmac
import hashlib
import time
import requests
from urllib.parse import urlencode
from bot.logging_config import logger

class BinanceError(Exception):
    """Base exception for all Binance Client errors."""
    pass

class BinanceAPIError(BinanceError):
    """Exception raised when the Binance API returns an error response."""
    def __init__(self, code, message, http_status=None):
        super().__init__(f"Binance API Error (code={code}): {message}")
        self.code = code
        self.message = message
        self.http_status = http_status

class BinanceNetworkError(BinanceError):
    """Exception raised for network connectivity, timeout, or DNS issues."""
    pass

class BinanceConfigError(BinanceError):
    """Exception raised for missing or invalid configuration settings."""
    pass

class BinanceFuturesClient:
    """
    Binance Futures REST API Client.
    Handles authentication, request signing, server time synchronization, and mock mode execution.
    """
    def __init__(self, api_key=None, api_secret=None, base_url="https://testnet.binancefuture.com", mock_mode=False):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip('/')
        self.mock_mode = mock_mode
        self.time_offset = 0
        
        if self.mock_mode:
            logger.info("Initializing BinanceFuturesClient in MOCK (simulation) mode.")
        else:
            if not self.api_key or not self.api_secret:
                raise BinanceConfigError("API Key and Secret must be provided for live mode.")
            logger.info(f"Initializing BinanceFuturesClient for live mode on base URL: {self.base_url}")
            try:
                self.sync_time()
            except Exception as e:
                logger.warning(f"Could not synchronize system clock with Binance server: {e}. Defaulting to local clock.")

    def sync_time(self):
        """
        Synchronizes local system clock with Binance server time.
        Calculates time offset to prevent request rejects due to local clock drift (-1021).
        """
        url = f"{self.base_url}/fapi/v1/time"
        logger.debug(f"Syncing clock drift. Fetching server time from: {url}")
        try:
            start_local = int(time.time() * 1000)
            res = requests.get(url, timeout=10)
            res.raise_for_status()
            server_time = res.json()["serverTime"]
            end_local = int(time.time() * 1000)
            
            # Estimate server time at the exact moment of client clock read (half of round-trip time)
            estimated_local = (start_local + end_local) // 2
            self.time_offset = server_time - estimated_local
            logger.info(f"Time synchronization complete. Clock offset: {self.time_offset}ms")
        except Exception as e:
            logger.error(f"Time synchronization failed: {e}")
            raise BinanceNetworkError(f"Failed to fetch server time: {e}")

    def ping(self) -> bool:
        """
        Tests connectivity to the Binance Futures server.
        """
        try:
            self._send_request("GET", "/fapi/v1/ping", signed=False)
            return True
        except Exception as e:
            logger.error(f"Ping failed: {e}")
            return False

    def get_balance(self) -> list:
        """
        Fetches futures account balance.
        """
        try:
            return self._send_request("GET", "/fapi/v2/balance", signed=True)
        except Exception as e:
            logger.error(f"Failed to fetch balance: {e}")
            raise

    def _execute_request(self, method, endpoint, params, signed):
        """Internal helper to format and perform the HTTP request."""
        params = params or {}
        
        # Build query string
        if signed:
            # Add or update timestamp with synced time offset
            params['timestamp'] = int(time.time() * 1000) + self.time_offset
            query_string = urlencode(params)
            
            # Compute HMAC-SHA256 signature
            signature = hmac.new(
                self.api_secret.encode('utf-8'),
                query_string.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            # The signature must be the last parameter in the query string
            final_query = f"{query_string}&signature={signature}"
            url = f"{self.base_url}{endpoint}?{final_query}"
        else:
            if params:
                url = f"{self.base_url}{endpoint}?{urlencode(params)}"
            else:
                url = f"{self.base_url}{endpoint}"
                
        headers = {
            "Content-Type": "application/json"
        }
        if self.api_key:
            headers["X-MBX-APIKEY"] = self.api_key
            
        # Log request parameters, but mask sensitive information (like full signature)
        safe_url = url
        if "signature=" in url:
            parts = url.split("signature=")
            safe_url = parts[0] + "signature=[REDACTED]"
            
        logger.debug(f"API Request: {method} {safe_url}")
        
        try:
            res = requests.request(method, url, headers=headers, timeout=15)
            logger.debug(f"API Response code: {res.status_code}")
            
            try:
                data = res.json()
            except ValueError:
                data = res.text
                
            if res.status_code >= 400:
                logger.error(f"API Error Response: Status {res.status_code}, Body: {data}")
                if isinstance(data, dict) and "code" in data and "msg" in data:
                    raise BinanceAPIError(data["code"], data["msg"], http_status=res.status_code)
                else:
                    raise BinanceAPIError(-9999, f"HTTP Error {res.status_code}: {res.text}", http_status=res.status_code)
                    
            logger.debug(f"API Response Body: {data}")
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error during API request: {e}")
            raise BinanceNetworkError(f"HTTP request failed: {e}")

    def _send_request(self, method, endpoint, params=None, signed=False):
        """
        Sends request to API. Handles retry on timestamp synchronization issues.
        """
        if self.mock_mode:
            return self._simulate_request(method, endpoint, params)
            
        try:
            return self._execute_request(method, endpoint, params, signed)
        except BinanceAPIError as e:
            # -1021 corresponds to: "Timestamp for this request is outside of the recvWindow."
            if e.code == -1021:
                logger.warning("Timestamp offset error (-1021). Re-synchronizing server time and retrying...")
                self.sync_time()
                return self._execute_request(method, endpoint, params, signed)
            raise

    def _simulate_request(self, method, endpoint, params):
        """
        Simulates Binance API responses when running in mock mode.
        """
        time.sleep(0.05)  # Simulate small network latency
        logger.debug(f"Simulating API Request: {method} {endpoint} with parameters: {params}")
        
        if endpoint == "/fapi/v1/ping":
            return {}
        elif endpoint == "/fapi/v1/time":
            return {"serverTime": int(time.time() * 1000)}
        elif endpoint == "/fapi/v2/balance":
            return [
                {
                    "asset": "USDT",
                    "balance": "15000.00000000",
                    "crossWalletBalance": "15000.00000000",
                    "withdrawAvailable": "15000.00000000"
                },
                {
                    "asset": "BNB",
                    "balance": "10.00000000",
                    "crossWalletBalance": "10.00000000",
                    "withdrawAvailable": "10.00000000"
                }
            ]
        elif endpoint == "/fapi/v1/order":
            symbol = params.get("symbol", "BTCUSDT")
            side = params.get("side", "BUY")
            order_type = params.get("type", "MARKET")
            qty = params.get("quantity", "1.0")
            price = params.get("price", "0.0")
            stop_price = params.get("stopPrice", "0.0")
            time_in_force = params.get("timeInForce", "GTC")
            
            import random
            order_id = random.randint(10000000, 99999999)
            
            # Mock pricing logic based on common token targets if input price is 0
            float_price = float(price)
            if float_price <= 0:
                if "BTC" in symbol:
                    float_price = 68500.0
                elif "ETH" in symbol:
                    float_price = 3750.0
                elif "SOL" in symbol:
                    float_price = 165.0
                else:
                    float_price = 1.0
                    
            status = "FILLED" if order_type == "MARKET" else "NEW"
            executed_qty = qty if order_type == "MARKET" else "0.0"
            avg_price = str(float_price) if order_type == "MARKET" else "0.0"
            
            mock_order = {
                "orderId": order_id,
                "symbol": symbol,
                "status": status,
                "clientOrderId": f"mock_client_order_{order_id}",
                "price": str(float_price),
                "avgPrice": avg_price,
                "origQty": qty,
                "executedQty": executed_qty,
                "cumQty": executed_qty,
                "cumQuote": str(float(qty) * float_price if order_type == "MARKET" else 0.0),
                "timeInForce": time_in_force,
                "type": order_type,
                "reduceOnly": params.get("reduceOnly", "false"),
                "closePosition": params.get("closePosition", "false"),
                "side": side,
                "positionSide": "BOTH",
                "stopPrice": stop_price,
                "workingType": params.get("workingType", "CONTRACT_PRICE"),
                "priceProtect": params.get("priceProtect", "false"),
                "origType": order_type,
                "updateTime": int(time.time() * 1000)
            }
            logger.debug(f"Simulating API Response: {mock_order}")
            return mock_order
        else:
            raise BinanceAPIError(-9000, f"Mock for endpoint {endpoint} is not implemented.")
