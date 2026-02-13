
import yfinance as yf
import pandas as pd
from typing import Dict, Any

def get_ticker_snapshot(ticker: str) -> Dict[str, Any]:
    """
    Fetches a snapshot of the current ticker state.
    Returns current price, day high/low, and volume.
    """
    t = yf.Ticker(ticker)
    try:
        # yf.Ticker info might be slow or return None on some fields
        info = t.info
    except Exception:
        info = {}
        
    # Fast access often requires 'history' for real-time price if info is delayed/missing
    fast_history = t.history(period="1d")
    
    if fast_history.empty:
        return {"error": f"No data found for {ticker}"}
        
    current_price = info.get("currentPrice") 
    if not current_price and not fast_history.empty:
        current_price = fast_history["Close"].iloc[-1]
    
    return {
        "ticker": ticker,
        "price": current_price,
        "currency": info.get("currency", "USD"),
        "day_high": fast_history["High"].max(),
        "day_low": fast_history["Low"].min(),
        "volume": int(fast_history["Volume"].sum()),
        "market_cap": info.get("marketCap", "Unknown"),
        "sector": info.get("sector", "Unknown"),
        "company_name": info.get("longName", ticker)
    }

def get_historical_data(ticker: str, period: str = "3mo") -> str:
    """
    Fetches historical OHLCV data for technical analysis.
    Returns a JSON string of the dataframe.
    """
    t = yf.Ticker(ticker)
    hist = t.history(period=period)
    if hist.empty:
        return ""
    
    # Return as JSON string to be processable by other tools (or the Quant Skill)
    return hist.to_json(orient="split", date_format="iso")

def get_financials(ticker: str) -> Dict[str, Any]:
    """
    Returns key financial ratios and data.
    """
    t = yf.Ticker(ticker)
    try:
        info = t.info
    except Exception:
        return {"error": "Could not fetch financials"}

    return {
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "peg_ratio": info.get("pegRatio"),
        "price_to_book": info.get("priceToBook"),
        "profit_margins": info.get("profitMargins"),
        "revenue_growth": info.get("revenueGrowth")
    }
