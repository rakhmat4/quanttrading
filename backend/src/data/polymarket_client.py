"""Polymarket API client for market data and order execution."""

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional

import requests

logger = logging.getLogger(__name__)


@dataclass
class MarketInfo:
    """Information about a Polymarket 5m BTC market."""
    condition_id: str
    question_id: str
    token_id_up: str
    token_id_down: str
    slug: str
    end_time: int  # unix timestamp
    strike_price: float


class PolymarketClient:
    """Client for interacting with Polymarket APIs."""

    def __init__(self, settings: dict):
        """Initialize the client with settings.
        
        Args:
            settings: Configuration dictionary with polymarket section
        """
        self.settings = settings
        self.clob_host = settings['polymarket']['clob_host']
        self.gamma_host = settings['polymarket']['gamma_host']
        self.data_host = settings['polymarket']['data_host']
        self.chain_id = settings['polymarket']['chain_id']
        self.market_slug_pattern = settings['polymarket']['market_slug_pattern']
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'PolyBot/1.0',
            'Accept': 'application/json'
        })
        
        self._clob_client = None
        self._api_creds = None

    def find_active_5m_market(self) -> Optional[MarketInfo]:
        """Find the active Bitcoin Up or Down 5m market.
        
        Returns:
            MarketInfo if found and active, None otherwise
        """
        try:
            url = f"{self.gamma_host}/markets"
            params = {
                'closed': 'false',
                'limit': 50,
                'chain_id': self.chain_id
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            markets = response.json()
            
            now = datetime.now().timestamp()
            
            for market in markets:
                slug = market.get('slug', '').lower()
                question = market.get('question', '').lower()
                
                # Check if this is a Bitcoin 5m market
                if 'bitcoin' not in slug and 'bitcoin' not in question:
                    continue
                if '5m' not in slug and '5 minute' not in question and '5m' not in question:
                    continue
                
                # Check if market has enough time remaining (>60s)
                end_time = market.get('end_date_unix', 0)
                if end_time - now < 60:
                    continue
                
                # Extract token IDs from clobTokenIds
                clob_token_ids = market.get('clobTokenIds', [])
                if len(clob_token_ids) < 2:
                    continue
                
                # Get outcomes to determine which token is UP/DOWN
                outcomes = market.get('outcomes', [])
                token_id_up = None
                token_id_down = None
                
                for i, outcome in enumerate(outcomes):
                    outcome_lower = outcome.lower()
                    if 'up' in outcome_lower or 'green' in outcome_lower:
                        token_id_up = clob_token_ids[i] if i < len(clob_token_ids) else None
                    elif 'down' in outcome_lower or 'red' in outcome_lower:
                        token_id_down = clob_token_ids[i] if i < len(clob_token_ids) else None
                
                # Fallback: assume first is UP, second is DOWN
                if not token_id_up and len(clob_token_ids) >= 1:
                    token_id_up = clob_token_ids[0]
                if not token_id_down and len(clob_token_ids) >= 2:
                    token_id_down = clob_token_ids[1]
                
                # Extract strike price from title or description
                strike_price = self._extract_strike_price(market.get('title', ''))
                
                return MarketInfo(
                    condition_id=market.get('conditionId', ''),
                    question_id=market.get('questionId', ''),
                    token_id_up=token_id_up or '',
                    token_id_down=token_id_down or '',
                    slug=market.get('slug', ''),
                    end_time=end_time,
                    strike_price=strike_price
                )
            
            logger.info("No active 5m BTC market found")
            return None
            
        except Exception as e:
            logger.error(f"Error finding active market: {e}")
            return None

    def _extract_strike_price(self, title: str) -> float:
        """Extract strike price from market title."""
        import re
        # Look for patterns like "$95,000" or "95000"
        match = re.search(r'\$?([\d,]+(?:\.\d+)?)', title.replace(',', ''))
        if match:
            try:
                return float(match.group(1).replace(',', ''))
            except ValueError:
                pass
        return 0.0

    def get_order_book(self, token_id: str) -> Dict:
        """Get order book for a token.
        
        Args:
            token_id: The token ID to get order book for
            
        Returns:
            Order book data with bids and asks
        """
        try:
            url = f"{self.clob_host}/book"
            params = {'token_id': token_id}
            
            response = self.session.get(url, params=params, timeout=5)
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Error getting order book for {token_id}: {e}")
            return {'bids': [], 'asks': []}

    def get_best_price(self, token_id: str) -> Dict:
        """Get best bid/ask prices for a token.
        
        Args:
            token_id: The token ID to get prices for
            
        Returns:
            Dict with bid, ask, mid, spread
        """
        order_book = self.get_order_book(token_id)
        
        bids = order_book.get('bids', [])
        asks = order_book.get('asks', [])
        
        if not bids or not asks:
            return {'bid': 0, 'ask': 0, 'mid': 0, 'spread': 0}
        
        best_bid = float(bids[0].get('price', 0))
        best_ask = float(asks[0].get('price', 0))
        mid = (best_bid + best_ask) / 2
        spread = best_ask - best_bid
        
        return {
            'bid': best_bid,
            'ask': best_ask,
            'mid': mid,
            'spread': spread
        }

    def get_positions(self, address: str) -> List[Dict]:
        """Get positions for a user address.
        
        Args:
            address: User wallet address
            
        Returns:
            List of position dictionaries
        """
        try:
            url = f"{self.data_host}/positions"
            params = {'user': address}
            
            response = self.session.get(url, params=params, timeout=5)
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Error getting positions for {address}: {e}")
            return []

    def init_clob(self, private_key: str, api_key: str, api_secret: str, api_passphrase: str):
        """Initialize the CLOB client for trading.
        
        Args:
            private_key: Polygon wallet private key
            api_key: Polymarket API key
            api_secret: Polymarket API secret
            api_passphrase: Polymarket API passphrase
        """
        try:
            from py_clob_client.client import ClobClient
            from py_clob_client.config import ApiCreds
            
            self._api_creds = ApiCreds(
                api_key=api_key,
                api_secret=api_secret,
                api_passphrase=api_passphrase
            )
            
            self._clob_client = ClobClient(
                host=self.clob_host,
                key=api_key,
                secret=api_secret,
                passphrase=api_passphrase,
                signing_key=private_key,
                chain_id=self.chain_id,
                creds=self._api_creds
            )
            
            logger.info("CLOB client initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing CLOB client: {e}")
            raise

    @property
    def clob_client(self):
        """Get the initialized CLOB client."""
        if self._clob_client is None:
            raise RuntimeError("CLOB client not initialized. Call init_clob first.")
        return self._clob_client
