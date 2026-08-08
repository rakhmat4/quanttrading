"""Main trading bot orchestration module."""

import asyncio
import logging
import os
import signal
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

from src.data.polymarket_client import PolymarketClient, MarketInfo
from src.data.price_feed import BTCPriceFeed
from src.strategy.probability_engine import ProbabilityEngine
from src.risk.manager import RiskManager
from src.execution.executor import Executor
from src.app.api_server import app, set_bot

logger = logging.getLogger(__name__)


class PolymarketBot:
    """Main bot class orchestrating all components."""

    def __init__(self, config_path: str):
        """Initialize the bot with configuration.
        
        Args:
            config_path: Path to YAML configuration file
        """
        self.config_path = config_path
        self.settings = self._load_config(config_path)
        
        # Initialize components
        self.polymarket_client = PolymarketClient(self.settings)
        self.price_feed = BTCPriceFeed(
            ws_url=self.settings['price_feed']['binance_ws']
        )
        self.probability_engine = ProbabilityEngine(
            min_edge=self.settings['strategy']['min_edge']
        )
        self.risk_manager = RiskManager(self.settings)
        
        # Get mode from settings
        self.mode = self.settings['app'].get('mode', 'paper')
        
        self.executor = Executor(
            polymarket_client=self.polymarket_client,
            settings=self.settings,
            mode=self.mode
        )
        
        # Initialize CLOB client if in live mode
        if self.mode == "live":
            self._init_live_trading()
        
        # State tracking
        self.current_market: MarketInfo | None = None
        self.traded_this_window: bool = False
        self.last_market_slug: str = ""
        self.running: bool = False
        
        # Register API server
        set_bot(self)
        
        logger.info(f"Bot initialized in {self.mode} mode")

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file.
        
        Args:
            config_path: Path to config file
            
        Returns:
            Configuration dictionary
        """
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Override with environment variables
        if os.getenv('POLYMARKET_PRIVATE_KEY'):
            config['polymarket']['private_key'] = os.getenv('POLYMARKET_PRIVATE_KEY')
        if os.getenv('POLYMARKET_API_KEY'):
            config['polymarket']['api_key'] = os.getenv('POLYMARKET_API_KEY')
        if os.getenv('POLYMARKET_API_SECRET'):
            config['polymarket']['api_secret'] = os.getenv('POLYMARKET_API_SECRET')
        if os.getenv('POLYMARKET_API_PASSPHRASE'):
            config['polymarket']['api_passphrase'] = os.getenv('POLYMARKET_API_PASSPHRASE')
        
        return config

    def _init_live_trading(self):
        """Initialize live trading credentials."""
        private_key = self.settings.get('polymarket', {}).get('private_key', '')
        api_key = self.settings.get('polymarket', {}).get('api_key', '')
        api_secret = self.settings.get('polymarket', {}).get('api_secret', '')
        api_passphrase = self.settings.get('polymarket', {}).get('api_passphrase', '')
        
        if not all([private_key, api_key, api_secret, api_passphrase]):
            logger.error("Missing Polymarket credentials for live trading")
            raise ValueError("Missing Polymarket credentials")
        
        self.polymarket_client.init_clob(
            private_key=private_key,
            api_key=api_key,
            api_secret=api_secret,
            api_passphrase=api_passphrase
        )

    async def start(self):
        """Start the bot."""
        self.running = True
        
        # Reset daily tracking
        self.risk_manager.reset_daily(starting_equity=1000.0)
        
        # Start price feed
        price_feed_task = asyncio.create_task(self.price_feed.start())
        
        # Wait for first price
        logger.info("Waiting for initial price data...")
        while self.price_feed.get_price() == 0 and self.running:
            await asyncio.sleep(0.5)
        
        logger.info(f"Initial price received: ${self.price_feed.get_price():.2f}")
        
        # Run main loop
        try:
            await self._main_loop()
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        finally:
            await self.stop()

    async def _main_loop(self):
        """Main trading loop."""
        iteration = 0
        
        while self.running:
            try:
                iteration += 1
                
                # Find active market
                market = self.polymarket_client.find_active_5m_market()
                
                if market is None:
                    logger.info("No active market found, waiting...")
                    await asyncio.sleep(5)
                    continue
                
                # Check if we got a new market
                if market.slug != self.last_market_slug:
                    logger.info(f"New market detected: {market.slug}")
                    self.current_market = market
                    self.last_market_slug = market.slug
                    self.traded_this_window = False
                
                # Calculate remaining time
                now = time.time()
                seconds_remaining = int(market.end_time - now)
                
                # Skip if too close to expiration
                no_entry_before = self.settings['strategy']['no_entry_before_close_s']
                if seconds_remaining < no_entry_before:
                    logger.debug(
                        f"Too close to expiration ({seconds_remaining}s), skipping"
                    )
                    await asyncio.sleep(2)
                    continue
                
                # Check if we can trade
                can_trade, reason = self.risk_manager.can_trade()
                if not can_trade:
                    logger.warning(f"Cannot trade: {reason}")
                    await asyncio.sleep(5)
                    continue
                
                # Skip if already traded this window
                max_trades = self.settings['strategy']['max_trades_per_window']
                if self.traded_this_window:
                    logger.debug("Already traded this window")
                    await asyncio.sleep(2)
                    continue
                
                # Get market data
                current_price = self.price_feed.get_price()
                if current_price == 0:
                    await asyncio.sleep(1)
                    continue
                
                volatility = self.price_feed.volatility(seconds=60)
                trend = self.price_feed.trend_strength(seconds=60)
                
                # Get market prices
                market_prices_up = self.polymarket_client.get_best_price(market.token_id_up)
                market_prices_down = self.polymarket_client.get_best_price(market.token_id_down)
                
                # Use mid price as market probability
                market_prob_up = market_prices_up.get('mid', 0.5)
                
                # Generate signal
                signal = self.probability_engine.generate_signal(
                    current_price=current_price,
                    strike_price=market.strike_price,
                    seconds_remaining=seconds_remaining,
                    volatility=volatility,
                    market_prob_up=market_prob_up,
                    trend_strength=trend
                )
                
                if signal is None:
                    logger.debug("No signal generated")
                    await asyncio.sleep(2)
                    continue
                
                # Calculate position size
                if signal.direction == "UP":
                    market_price = market_prob_up
                    token_id = market.token_id_up
                else:
                    market_price = 1 - market_prob_up
                    token_id = market.token_id_down
                
                size_usdc = self.risk_manager.calculate_position_size(
                    model_prob=signal.model_prob,
                    market_price=market_price
                )
                
                if size_usdc <= 0:
                    logger.debug("Position size too small")
                    await asyncio.sleep(2)
                    continue
                
                # Execute trade
                side = "buy"  # Always buying YES shares
                result = self.executor.execute(
                    token_id=token_id,
                    side=side,
                    price=market_price,
                    size_usdc=size_usdc,
                    market_info=market
                )
                
                if result.success:
                    # Record trade
                    from src.risk.manager import TradeRecord
                    trade = TradeRecord(
                        timestamp=time.time(),
                        direction=signal.direction,
                        size_usdc=size_usdc,
                        entry_price=result.fill_price,
                        status="open"
                    )
                    self.risk_manager.record_trade(trade)
                    self.traded_this_window = True
                    
                    logger.info(
                        f"Trade executed: {signal.direction} ${size_usdc:.2f} "
                        f"@ {result.fill_price:.3f} (edge: {signal.edge:.1%}, "
                        f"confidence: {signal.confidence:.1%})"
                    )
                else:
                    logger.error(f"Trade execution failed: {result.error}")
                
                # Sleep between iterations
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.exception(f"Error in main loop: {e}")
                await asyncio.sleep(5)

    async def stop(self):
        """Stop the bot gracefully."""
        logger.info("Stopping bot...")
        self.running = False
        
        # Stop price feed
        self.price_feed.stop()
        
        logger.info("Bot stopped")

    def get_status(self) -> dict:
        """Get current bot status for API.
        
        Returns:
            Status dictionary
        """
        daily_stats = self.risk_manager.get_daily_stats()
        
        return {
            'mode': self.mode,
            'running': self.running,
            'current_market': self.current_market.slug if self.current_market else None,
            'btc_price': self.price_feed.get_price(),
            'btc_change_1m': self.price_feed.momentum(seconds=60),
            'total_trades': daily_stats['total_trades'],
            'total_pnl': daily_stats['total_pnl'],
            'daily_stats': daily_stats,
            'timestamp': time.time()
        }


async def main():
    """Main entry point."""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('bot.log')
        ]
    )
    
    # Load config path from environment or use default
    config_path = os.getenv('CONFIG_PATH', 'config/settings.yaml')
    
    # Create bot instance
    bot = PolymarketBot(config_path)
    
    # Handle shutdown signals
    loop = asyncio.get_event_loop()
    
    def signal_handler():
        logger.info("Shutdown signal received")
        bot.running = False
    
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, signal_handler)
    
    # Start bot
    await bot.start()


if __name__ == "__main__":
    asyncio.run(main())
