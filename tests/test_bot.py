import unittest
import sys
import os

# Ensure package is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price
)
from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceConfigError
from bot.orders import place_order

class TestValidators(unittest.TestCase):
    def test_validate_symbol(self):
        self.assertEqual(validate_symbol("btcusdt"), "BTCUSDT")
        self.assertEqual(validate_symbol("BTCUSDT"), "BTCUSDT")
        self.assertEqual(validate_symbol(" ethusdt "), "ETHUSDT")
        
        with self.assertRaises(ValueError):
            validate_symbol("")
        with self.assertRaises(ValueError):
            validate_symbol("BTC-USDT")
        with self.assertRaises(ValueError):
            validate_symbol("BTC_USDT")

    def test_validate_side(self):
        self.assertEqual(validate_side("buy"), "BUY")
        self.assertEqual(validate_side("SELL"), "SELL")
        self.assertEqual(validate_side("  buy  "), "BUY")
        
        with self.assertRaises(ValueError):
            validate_side("HOLD")
        with self.assertRaises(ValueError):
            validate_side("")

    def test_validate_order_type(self):
        self.assertEqual(validate_order_type("market"), "MARKET")
        self.assertEqual(validate_order_type("LIMIT"), "LIMIT")
        self.assertEqual(validate_order_type("stop_market"), "STOP_MARKET")
        self.assertEqual(validate_order_type("STOP_LIMIT"), "STOP_LIMIT")
        
        with self.assertRaises(ValueError):
            validate_order_type("OCO")
        with self.assertRaises(ValueError):
            validate_order_type("")

    def test_validate_quantity(self):
        self.assertEqual(validate_quantity(1.5), 1.5)
        self.assertEqual(validate_quantity("0.005"), 0.005)
        
        with self.assertRaises(ValueError):
            validate_quantity(0)
        with self.assertRaises(ValueError):
            validate_quantity(-1.5)
        with self.assertRaises(ValueError):
            validate_quantity("abc")

    def test_validate_price(self):
        self.assertEqual(validate_price(68000), 68000.0)
        self.assertEqual(validate_price("1500.50"), 1500.50)
        
        with self.assertRaises(ValueError):
            validate_price(0)
        with self.assertRaises(ValueError):
            validate_price(-10)
        with self.assertRaises(ValueError):
            validate_price("xyz")


class TestClientMockMode(unittest.TestCase):
    def setUp(self):
        self.client = BinanceFuturesClient(mock_mode=True)

    def test_mock_ping(self):
        self.assertTrue(self.client.ping())

    def test_mock_balance(self):
        balances = self.client.get_balance()
        self.assertIsInstance(balances, list)
        self.assertEqual(len(balances), 2)
        self.assertEqual(balances[0]["asset"], "USDT")
        self.assertEqual(balances[1]["asset"], "BNB")

    def test_mock_order_placement(self):
        # Test Market Order
        response = place_order(
            self.client,
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=0.1
        )
        self.assertEqual(response["symbol"], "BTCUSDT")
        self.assertEqual(response["side"], "BUY")
        self.assertEqual(response["type"], "MARKET")
        self.assertEqual(response["status"], "FILLED")
        self.assertEqual(response["origQty"], "0.1")
        self.assertEqual(response["executedQty"], "0.1")
        
        # Test Limit Order
        response = place_order(
            self.client,
            symbol="ETHUSDT",
            side="SELL",
            order_type="LIMIT",
            quantity=2.0,
            price=3500.0
        )
        self.assertEqual(response["symbol"], "ETHUSDT")
        self.assertEqual(response["side"], "SELL")
        self.assertEqual(response["type"], "LIMIT")
        self.assertEqual(response["status"], "NEW")
        self.assertEqual(response["price"], "3500.0")
        self.assertEqual(response["origQty"], "2.0")
        self.assertEqual(response["executedQty"], "0.0")

    def test_mock_invalid_order_params(self):
        # Missing price for limit order
        with self.assertRaises(ValueError):
            place_order(
                self.client,
                symbol="BTCUSDT",
                side="BUY",
                order_type="LIMIT",
                quantity=1.0
                # price missing
            )

        # Missing stop price for stop market
        with self.assertRaises(ValueError):
            place_order(
                self.client,
                symbol="BTCUSDT",
                side="SELL",
                order_type="STOP_MARKET",
                quantity=1.0
                # stop price missing
            )

class TestLiveClientErrors(unittest.TestCase):
    def test_missing_credentials_raises_config_error(self):
        with self.assertRaises(BinanceConfigError):
            BinanceFuturesClient(api_key=None, api_secret=None, mock_mode=False)


if __name__ == "__main__":
    unittest.main()
