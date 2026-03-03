# tools/finance_api.py

"""
Financial data API tools for retrieving market data.
Integrates with Yahoo Finance and other financial APIs.
"""

import requests
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from .base_tool import BaseTool


class FinanceAPITool(BaseTool):
    """Tool for fetching financial data from various APIs."""
    
    name = "finance_api"
    description = "Fetch real-time and historical financial data"
    
    def __init__(self):
        self.base_url = "https://query1.finance.yahoo.com/v8/finance"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
    
    def run(self, symbol: str, action: str = "quote") -> Dict[str, Any]:
        """
        Execute financial data retrieval.
        
        Args:
            symbol: Stock/asset symbol (e.g., "AAPL", "BTC-USD")
            action: Type of data to fetch - "quote", "history", "news"
            
        Returns:
            Dict containing financial data
        """
        actions = {
            "quote": self.get_quote,
            "history": self.get_history,
            "news": self.get_news,
        }
        
        if action not in actions:
            return {"error": f"Unknown action: {action}. Available: {list(actions.keys())}"}
        
        return actions[action](symbol)
    
    def get_quote(self, symbol: str) -> Dict[str, Any]:
        """Get current quote for a symbol."""
        try:
            url = f"{self.base_url}/chart/{symbol}"
            params = {"interval": "1d", "range": "1d"}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            result = data.get("chart", {}).get("result", [])
            if not result:
                return {"error": f"No data found for symbol: {symbol}"}
            
            meta = result[0].get("meta", {})
            return {
                "symbol": symbol,
                "price": meta.get("regularMarketPrice"),
                "previous_close": meta.get("previousClose"),
                "currency": meta.get("currency"),
                "exchange": meta.get("exchangeName"),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def get_history(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d"
    ) -> Dict[str, Any]:
        """Get historical price data."""
        try:
            url = f"{self.base_url}/chart/{symbol}"
            params = {"interval": interval, "range": period}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            result = data.get("chart", {}).get("result", [])
            if not result:
                return {"error": f"No historical data for: {symbol}"}
            
            timestamps = result[0].get("timestamp", [])
            indicators = result[0].get("indicators", {}).get("quote", [{}])[0]
            
            history = []
            for i, ts in enumerate(timestamps):
                history.append({
                    "date": datetime.fromtimestamp(ts).isoformat(),
                    "open": indicators.get("open", [])[i] if i < len(indicators.get("open", [])) else None,
                    "high": indicators.get("high", [])[i] if i < len(indicators.get("high", [])) else None,
                    "low": indicators.get("low", [])[i] if i < len(indicators.get("low", [])) else None,
                    "close": indicators.get("close", [])[i] if i < len(indicators.get("close", [])) else None,
                    "volume": indicators.get("volume", [])[i] if i < len(indicators.get("volume", [])) else None,
                })
            
            return {
                "symbol": symbol,
                "period": period,
                "interval": interval,
                "data": history
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def get_news(self, symbol: str) -> Dict[str, Any]:
        """
        Get news for a symbol.
        Note: This is a placeholder - implement with actual news API.
        """
        return {
            "symbol": symbol,
            "news": [],
            "message": "News API integration pending. Consider using NewsAPI or Bloomberg API."
        }


class MarketDataTool(BaseTool):
    """Tool for fetching broad market data and indices."""
    
    name = "market_data"
    description = "Fetch market indices and sector data"
    
    MAJOR_INDICES = {
        "sp500": "^GSPC",
        "dow": "^DJI",
        "nasdaq": "^IXIC",
        "vix": "^VIX",
        "gold": "GC=F",
        "oil": "CL=F",
    }
    
    def run(self, index: str = "sp500") -> Dict[str, Any]:
        """
        Get data for major market indices.
        
        Args:
            index: Index name or symbol
            
        Returns:
            Dict with index data
        """
        symbol = self.MAJOR_INDICES.get(index.lower(), index)
        finance_tool = FinanceAPITool()
        return finance_tool.get_quote(symbol)
    
    def get_all_indices(self) -> List[Dict[str, Any]]:
        """Get data for all major indices."""
        finance_tool = FinanceAPITool()
        results = []
        
        for name, symbol in self.MAJOR_INDICES.items():
            data = finance_tool.get_quote(symbol)
            data["index_name"] = name
            results.append(data)
        
        return results
