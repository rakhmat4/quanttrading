"""FastAPI server for the trading bot with SSE support."""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

logger = logging.getLogger(__name__)

app = FastAPI(title="PolyBot API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global bot instance reference
_bot_instance = None


def set_bot(bot):
    """Set the global bot instance."""
    global _bot_instance
    _bot_instance = bot


def get_bot():
    """Get the global bot instance."""
    return _bot_instance


# In-memory storage for chart data
price_history: List[Dict[str, Any]] = []
trade_events: List[Dict[str, Any]] = []


class ControlRequest(BaseModel):
    """Request body for control endpoint."""
    action: str  # "halt" or "resume"


class SettingsUpdate(BaseModel):
    """Request body for settings update."""
    mode: str | None = None
    strategy: Dict[str, Any] | None = None
    risk: Dict[str, Any] | None = None


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/status")
async def get_status():
    """Get current bot status."""
    bot = get_bot()
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")
    
    return bot.get_status()


@app.get("/trades")
async def get_trades(limit: int = 50):
    """Get recent trades."""
    bot = get_bot()
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")
    
    trades = bot.risk_manager.trades_today
    
    # Convert to dict and limit
    result = []
    for trade in trades[-limit:]:
        result.append({
            'id': f"trade_{int(trade.timestamp)}",
            'timestamp': trade.timestamp,
            'direction': trade.direction,
            'size_usdc': trade.size_usdc,
            'entry_price': trade.entry_price,
            'pnl': trade.pnl,
            'status': trade.status
        })
    
    return result


@app.get("/stream")
async def stream_events():
    """Server-Sent Events endpoint for real-time updates."""
    
    async def event_generator():
        last_status_time = 0
        last_trade_count = 0
        
        while True:
            try:
                bot = get_bot()
                
                if bot:
                    # Send price events every second
                    status = bot.get_status()
                    
                    yield {
                        'event': 'price',
                        'data': json.dumps({
                            'price': status.get('btc_price', 0),
                            'change_1m': status.get('btc_change_1m', 0),
                            'timestamp': datetime.now().timestamp()
                        })
                    }
                    
                    # Send status events every 3 seconds
                    now = datetime.now().timestamp()
                    if now - last_status_time >= 3:
                        yield {
                            'event': 'status',
                            'data': json.dumps(status)
                        }
                        last_status_time = now
                    
                    # Send trade events when new trades occur
                    daily_stats = status.get('daily_stats', {})
                    total_trades = daily_stats.get('total_trades', 0)
                    
                    if total_trades > last_trade_count:
                        trades = await get_trades(limit=10)
                        yield {
                            'event': 'trade',
                            'data': json.dumps({
                                'trades': trades,
                                'stats': daily_stats
                            })
                        }
                        last_trade_count = total_trades
                
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"SSE error: {e}")
                yield {
                    'event': 'error',
                    'data': json.dumps({'error': str(e)})
                }
                await asyncio.sleep(3)  # Reconnect delay
    
    return EventSourceResponse(event_generator())


@app.post("/control")
async def control_bot(request: ControlRequest):
    """Control bot execution (halt/resume)."""
    bot = get_bot()
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")
    
    if request.action == "halt":
        bot.risk_manager.halt("Manual halt via API")
        return {"status": "halted"}
    elif request.action == "resume":
        bot.risk_manager.resume()
        return {"status": "resumed"}
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {request.action}")


@app.get("/settings")
async def get_settings():
    """Get current bot settings."""
    bot = get_bot()
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")
    
    return bot.settings


@app.put("/settings")
async def update_settings(update: SettingsUpdate):
    """Update bot settings."""
    bot = get_bot()
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")
    
    if update.mode is not None:
        bot.settings['app']['mode'] = update.mode
    
    if update.strategy is not None:
        bot.settings['strategy'].update(update.strategy)
        # Update probability engine
        if 'min_edge' in update.strategy:
            bot.probability_engine.min_edge = update.strategy['min_edge']
    
    if update.risk is not None:
        bot.settings['risk'].update(update.risk)
        # Update risk manager
        if 'kelly_fraction' in update.risk:
            bot.risk_manager.kelly_fraction = update.risk['kelly_fraction']
        if 'max_position_usdc' in update.risk:
            bot.risk_manager.max_position_usdc = update.risk['max_position_usdc']
        if 'max_daily_loss_usdc' in update.risk:
            bot.risk_manager.max_daily_loss_usdc = update.risk['max_daily_loss_usdc']
    
    return {"status": "updated", "settings": bot.settings}


@app.get("/chart")
async def get_chart_data(range: str = "5m"):
    """Get price history for charting."""
    # Parse range (e.g., "5m", "1h", "1d")
    if range.endswith('m'):
        minutes = int(range[:-1])
        seconds = minutes * 60
    elif range.endswith('h'):
        hours = int(range[:-1])
        seconds = hours * 3600
    elif range.endswith('d'):
        days = int(range[:-1])
        seconds = days * 86400
    else:
        seconds = 300  # Default 5 minutes
    
    bot = get_bot()
    if bot and bot.price_feed:
        prices = bot.price_feed.get_prices_last_n_seconds(seconds)
        return {
            'prices': [
                {'time': p.timestamp, 'price': p.price}
                for p in prices
            ]
        }
    
    return {'prices': price_history}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
