"""Real-time BTC price feed from Binance WebSocket."""

import asyncio
import logging
from collections import deque
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
import websockets

logger = logging.getLogger(__name__)


@dataclass
class PricePoint:
    """A single price point with timestamp."""
    price: float
    timestamp: float
    source: str = "binance"


class BTCPriceFeed:
    """Real-time BTC/USD price feed using Binance WebSocket."""

    def __init__(self, ws_url: str, window_size: int = 300):
        """Initialize the price feed.
        
        Args:
            ws_url: WebSocket URL for price feed
            window_size: Size of price history window in seconds
        """
        self.ws_url = ws_url
        self.window_size = window_size
        
        self.prices: deque[PricePoint] = deque(maxlen=1000)
        self.current_price: float = 0.0
        self.last_update: float = 0.0
        
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._running: bool = False
        self._reconnect_delay: float = 5.0

    async def start(self):
        """Start the WebSocket connection and price updates."""
        self._running = True
        
        while self._running:
            try:
                await self._connect()
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                if self._running:
                    logger.info(f"Reconnecting in {self._reconnect_delay}s...")
                    await asyncio.sleep(self._reconnect_delay)

    async def _connect(self):
        """Establish WebSocket connection and listen for prices."""
        async with websockets.connect(self.ws_url) as ws:
            self._ws = ws
            logger.info("Connected to Binance WebSocket")
            
            while self._running:
                try:
                    message = await asyncio.wait_for(ws.recv(), timeout=30)
                    self._parse_message(message)
                except asyncio.TimeoutError:
                    # Send ping to keep connection alive
                    pong = await ws.ping()
                    await asyncio.wait_for(pong, timeout=10)
                except Exception as e:
                    logger.warning(f"Error receiving message: {e}")
                    break

    def _parse_message(self, message: str):
        """Parse WebSocket message and update prices.
        
        Args:
            message: JSON message from Binance
        """
        import json
        
        try:
            data = json.loads(message)
            
            # Binance trade event format
            if 'p' in data and 'T' in data:
                price = float(data['p'])
                timestamp = data['T'] / 1000.0  # Convert ms to seconds
                
                self.current_price = price
                self.last_update = timestamp
                
                point = PricePoint(price=price, timestamp=timestamp, source="binance")
                self.prices.append(point)
                
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.debug(f"Error parsing message: {e}")

    def stop(self):
        """Stop the price feed."""
        self._running = False
        if self._ws:
            asyncio.create_task(self._ws.close())

    def get_price(self) -> float:
        """Get the current BTC price.
        
        Returns:
            Current price or 0 if not available
        """
        return self.current_price

    def get_prices_last_n_seconds(self, n: int) -> List[PricePoint]:
        """Get price points from the last N seconds.
        
        Args:
            n: Number of seconds to look back
            
        Returns:
            List of PricePoint objects
        """
        if not self.prices:
            return []
        
        now = self.last_update or asyncio.get_event_loop().time()
        cutoff = now - n
        
        return [p for p in self.prices if p.timestamp >= cutoff]

    def momentum(self, seconds: int = 30) -> float:
        """Calculate price momentum over the last N seconds.
        
        Args:
            seconds: Time window in seconds
            
        Returns:
            Momentum as percentage change
        """
        prices = self.get_prices_last_n_seconds(seconds)
        
        if len(prices) < 2:
            return 0.0
        
        first_price = prices[0].price
        last_price = prices[-1].price
        
        if first_price == 0:
            return 0.0
        
        return (last_price - first_price) / first_price

    def volatility(self, seconds: int = 60) -> float:
        """Calculate volatility (std dev of 1-second returns) over N seconds.
        
        Args:
            seconds: Time window in seconds
            
        Returns:
            Volatility as a decimal
        """
        prices = self.get_prices_last_n_seconds(seconds)
        
        if len(prices) < 10:
            return 0.001  # Default low volatility
        
        # Calculate 1-second returns
        returns = []
        for i in range(1, len(prices)):
            if prices[i-1].price > 0:
                ret = (prices[i].price - prices[i-1].price) / prices[i-1].price
                returns.append(ret)
        
        if not returns:
            return 0.001
        
        return float(np.std(returns))

    def trend_strength(self, seconds: int = 60) -> float:
        """Calculate trend strength over N seconds.
        
        Args:
            seconds: Time window in seconds
            
        Returns:
            Trend strength from -1 (strong down) to +1 (strong up)
        """
        prices = self.get_prices_last_n_seconds(seconds)
        
        if len(prices) < 2:
            return 0.0
        
        up_ticks = 0
        down_ticks = 0
        
        for i in range(1, len(prices)):
            if prices[i].price > prices[i-1].price:
                up_ticks += 1
            elif prices[i].price < prices[i-1].price:
                down_ticks += 1
        
        total = up_ticks + down_ticks
        if total == 0:
            return 0.0
        
        return (up_ticks - down_ticks) / total

    def get_vwap(self, seconds: int = 60) -> float:
        """Calculate volume-weighted average price over N seconds.
        
        Args:
            seconds: Time window in seconds
            
        Returns:
            VWAP or current price if not available
        """
        prices = self.get_prices_last_n_seconds(seconds)
        
        if not prices:
            return self.current_price
        
        total_value = sum(p.price for p in prices)
        return total_value / len(prices)
