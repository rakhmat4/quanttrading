"""Trade execution module for paper and live trading."""

import logging
import time
from dataclasses import dataclass
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class OrderResult:
    """Result of an order execution."""
    success: bool
    order_id: str
    fill_price: float
    fill_size: float
    error: str = ""


class Executor:
    """Execute trades in paper or live mode."""

    def __init__(self, polymarket_client, settings: dict, mode: str = "paper"):
        """Initialize the executor.
        
        Args:
            polymarket_client: PolymarketClient instance
            settings: Configuration dictionary
            mode: "paper" or "live"
        """
        self.client = polymarket_client
        self.settings = settings
        self.mode = mode
        
        # Paper trading positions tracker
        self.paper_positions: Dict[str, Dict] = {}
        
        logger.info(f"Executor initialized in {mode} mode")

    def execute(
        self,
        token_id: str,
        side: str,
        price: float,
        size_usdc: float,
        market_info
    ) -> OrderResult:
        """Execute a trade.
        
        Args:
            token_id: Token ID to trade
            side: "buy" or "sell"
            price: Limit price
            size_usdc: Size in USDC
            market_info: MarketInfo object
            
        Returns:
            OrderResult with execution details
        """
        if self.mode == "paper":
            return self._paper_execute(token_id, side, price, size_usdc, market_info)
        else:
            return self._live_execute(token_id, side, price, size_usdc, market_info)

    def _paper_execute(
        self,
        token_id: str,
        side: str,
        price: float,
        size_usdc: float,
        market_info
    ) -> OrderResult:
        """Simulate order execution for paper trading.
        
        Simulates fill with 1 cent slippage.
        """
        import uuid
        
        # Simulate slight slippage (1 cent)
        slippage = 0.01
        if side == "buy":
            fill_price = min(price + slippage, 0.99)
        else:
            fill_price = max(price - slippage, 0.01)
        
        # Calculate shares
        fill_size = size_usdc / fill_price
        fill_size = round(fill_size, 2)
        
        # Generate order ID
        order_id = f"paper_{uuid.uuid4().hex[:8]}"
        
        # Track position
        position_key = f"{token_id}_{side}"
        self.paper_positions[position_key] = {
            'token_id': token_id,
            'side': side,
            'size': fill_size,
            'entry_price': fill_price,
            'timestamp': time.time(),
            'market_slug': market_info.slug if market_info else ''
        }
        
        logger.info(
            f"[PAPER] {side.upper()} {fill_size:.2f} shares @ ${fill_price:.3f} "
            f"(${size_usdc:.2f}) - Order: {order_id}"
        )
        
        return OrderResult(
            success=True,
            order_id=order_id,
            fill_price=fill_price,
            fill_size=fill_size
        )

    def _live_execute(
        self,
        token_id: str,
        side: str,
        price: float,
        size_usdc: float,
        market_info
    ) -> OrderResult:
        """Execute live order on Polymarket.
        
        Uses py-clob-client to create and post limit order.
        """
        try:
            clob_client = self.client.clob_client
            
            # Calculate number of shares
            shares = size_usdc / price
            shares = round(shares, 2)
            
            # Round price to 2 decimals (cents)
            price = round(price, 2)
            
            # Ensure price is within valid range
            if price < 0.01:
                price = 0.01
            if price > 0.99:
                price = 0.99
            
            # Create order
            order_result = clob_client.create_order(
                token_id=token_id,
                side=side,
                price=price,
                size=shares
            )
            
            # Post order
            posted = clob_client.post_order(order_result)
            
            order_id = posted.get('orderID', '')
            
            logger.info(
                f"[LIVE] {side.upper()} {shares:.2f} shares @ ${price:.3f} "
                f"(${size_usdc:.2f}) - Order: {order_id}"
            )
            
            return OrderResult(
                success=True,
                order_id=order_id,
                fill_price=price,
                fill_size=shares
            )
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"[LIVE] Order execution failed: {error_msg}")
            
            return OrderResult(
                success=False,
                order_id="",
                fill_price=0.0,
                fill_size=0.0,
                error=error_msg
            )

    def get_paper_position(self, token_id: str, side: str) -> Optional[Dict]:
        """Get paper trading position.
        
        Args:
            token_id: Token ID
            side: "buy" or "sell"
            
        Returns:
            Position dict or None
        """
        position_key = f"{token_id}_{side}"
        return self.paper_positions.get(position_key)

    def close_paper_position(
        self,
        token_id: str,
        side: str,
        exit_price: float
    ) -> float:
        """Close a paper trading position and return P&L.
        
        Args:
            token_id: Token ID
            side: Original side ("buy" or "sell")
            exit_price: Exit price
            
        Returns:
            P&L in USDC
        """
        position_key = f"{token_id}_{side}"
        position = self.paper_positions.get(position_key)
        
        if not position:
            return 0.0
        
        entry_price = position['entry_price']
        size = position['size']
        
        # Calculate P&L for binary option
        if side == "buy":
            # Bought YES shares
            pnl = (exit_price - entry_price) * size
        else:
            # Bought NO shares
            pnl = (entry_price - exit_price) * size
        
        # Remove position
        del self.paper_positions[position_key]
        
        logger.info(
            f"[PAPER] Position closed: ${pnl:+.2f} ({size:.2f} shares @ {entry_price:.3f} -> {exit_price:.3f})"
        )
        
        return pnl
