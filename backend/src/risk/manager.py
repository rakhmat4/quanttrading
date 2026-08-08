"""Risk management module for position sizing and trade limits."""

import logging
from dataclasses import dataclass, field
from typing import List, Tuple

logger = logging.getLogger(__name__)


@dataclass
class TradeRecord:
    """Record of a single trade."""
    timestamp: float
    direction: str
    size_usdc: float
    entry_price: float
    pnl: float = 0.0
    status: str = "open"  # "open" or "closed"


class RiskManager:
    """Manage risk parameters, position sizing, and trading limits."""

    def __init__(self, settings: dict):
        """Initialize the risk manager.
        
        Args:
            settings: Configuration dictionary with risk section
        """
        self.settings = settings
        risk = settings['risk']
        
        self.kelly_fraction = risk.get('kelly_fraction', 0.25)
        self.max_position_usdc = risk.get('max_position_usdc', 50)
        self.max_daily_loss_usdc = risk.get('max_daily_loss_usdc', 100)
        self.max_drawdown_pct = risk.get('max_drawdown_pct', 0.20)
        self.max_open_positions = risk.get('max_open_positions', 2)
        
        self.trades_today: List[TradeRecord] = []
        self.starting_equity: float = 1000.0
        self.current_equity: float = 1000.0
        self.peak_equity: float = 1000.0
        
        self._is_halted: bool = False
        self._halt_reason: str = ""

    def reset_daily(self, starting_equity: float):
        """Reset daily tracking with new starting equity.
        
        Args:
            starting_equity: Starting equity for the day
        """
        self.starting_equity = starting_equity
        self.current_equity = starting_equity
        self.peak_equity = starting_equity
        self.trades_today = []
        self._is_halted = False
        self._halt_reason = ""
        logger.info(f"Daily reset: starting equity ${starting_equity:.2f}")

    def can_trade(self) -> Tuple[bool, str]:
        """Check if trading is allowed based on risk limits.
        
        Returns:
            Tuple of (can_trade, reason)
        """
        # Check if manually halted
        if self._is_halted:
            return False, self._halt_reason or "Manually halted"
        
        # Check daily loss limit
        daily_pnl = self.current_equity - self.starting_equity
        if daily_pnl <= -self.max_daily_loss_usdc:
            return False, f"Daily loss limit reached: ${daily_pnl:.2f}"
        
        # Check max open positions
        open_trades = sum(1 for t in self.trades_today if t.status == "open")
        if open_trades >= self.max_open_positions:
            return False, f"Max open positions ({self.max_open_positions}) reached"
        
        # Check drawdown
        drawdown = (self.peak_equity - self.current_equity) / self.peak_equity
        if drawdown >= self.max_drawdown_pct:
            return False, f"Max drawdown reached: {drawdown:.1%}"
        
        return True, ""

    def calculate_position_size(
        self,
        model_prob: float,
        market_price: float,
        current_equity: float = None
    ) -> float:
        """Calculate position size using fractional Kelly criterion.
        
        Kelly formula: f* = (p*b - q) / b
        where:
        - p = probability of winning (model_prob)
        - q = probability of losing (1 - p)
        - b = odds received = (1 - market_price) / market_price
        
        Args:
            model_prob: Model's estimated probability of winning
            market_price: Market price (implied probability)
            current_equity: Current equity (uses instance value if None)
            
        Returns:
            Position size in USDC (0 if no bet recommended)
        """
        if current_equity is None:
            current_equity = self.current_equity
        
        p = model_prob
        q = 1 - p
        
        # Calculate fair odds
        if market_price <= 0 or market_price >= 1:
            return 0.0
        
        b = (1 - market_price) / market_price
        
        # Kelly fraction
        kelly = (p * b - q) / b
        
        # Only bet if Kelly is positive
        if kelly <= 0:
            return 0.0
        
        # Apply fractional Kelly
        fractional_kelly = kelly * self.kelly_fraction
        
        # Calculate position size
        position_size = fractional_kelly * current_equity
        
        # Apply maximum position limit
        position_size = min(position_size, self.max_position_usdc)
        
        # Minimum bet of $1
        if position_size < 1.0:
            return 0.0
        
        return round(position_size, 2)

    def record_trade(self, trade: TradeRecord):
        """Record a new trade.
        
        Args:
            trade: TradeRecord to add
        """
        self.trades_today.append(trade)
        logger.info(
            f"Trade recorded: {trade.direction} ${trade.size_usdc:.2f} @ {trade.entry_price:.3f}"
        )

    def record_pnl(self, pnl: float):
        """Record P&L from a closed trade.
        
        Args:
            pnl: Profit/loss in USDC
        """
        self.current_equity += pnl
        
        # Update peak equity
        if self.current_equity > self.peak_equity:
            self.peak_equity = self.current_equity
        
        # Check if we should halt due to drawdown
        drawdown = (self.peak_equity - self.current_equity) / self.peak_equity
        if drawdown >= self.max_drawdown_pct:
            self._is_halted = True
            self._halt_reason = f"Drawdown limit reached: {drawdown:.1%}"
            logger.warning(self._halt_reason)
        
        logger.info(f"P&L recorded: ${pnl:+.2f}, Equity: ${self.current_equity:.2f}")

    def halt(self, reason: str = ""):
        """Manually halt trading.
        
        Args:
            reason: Reason for halting
        """
        self._is_halted = True
        self._halt_reason = reason
        logger.warning(f"Trading halted: {reason}")

    def resume(self):
        """Resume trading after manual halt."""
        self._is_halted = False
        self._halt_reason = ""
        logger.info("Trading resumed")

    def get_daily_stats(self) -> dict:
        """Get daily statistics.
        
        Returns:
            Dictionary with daily stats
        """
        open_trades = [t for t in self.trades_today if t.status == "open"]
        closed_trades = [t for t in self.trades_today if t.status == "closed"]
        
        wins = sum(1 for t in closed_trades if t.pnl > 0)
        losses = sum(1 for t in closed_trades if t.pnl < 0)
        
        total_pnl = sum(t.pnl for t in closed_trades)
        win_rate = wins / len(closed_trades) if closed_trades else 0.0
        
        return {
            'total_trades': len(self.trades_today),
            'open_trades': len(open_trades),
            'closed_trades': len(closed_trades),
            'wins': wins,
            'losses': losses,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'equity': self.current_equity,
            'is_halted': self._is_halted,
            'halt_reason': self._halt_reason
        }

    def get_open_positions(self) -> List[TradeRecord]:
        """Get all open positions.
        
        Returns:
            List of open TradeRecords
        """
        return [t for t in self.trades_today if t.status == "open"]
