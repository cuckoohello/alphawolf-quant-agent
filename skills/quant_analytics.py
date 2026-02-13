
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import MACD, SMAIndicator
from ta.volatility import BollingerBands
import json
from typing import Dict, Any, List

def calculate_indicators(ohlcv_json: str) -> str:
    """
    Accepts OHLCV data in JSON format (split orientation), 
    calculates key technical indicators using the 'ta' library, and returns a summary.
    
    Indicators: RSI, MACD, Bollinger Bands, SMA.
    """
    try:
        df = pd.read_json(ohlcv_json, orient="split")
    except ValueError:
        return json.dumps({"error": "Invalid JSON format for OHLCV data"})

    if df.empty:
        return json.dumps({"error": "Empty dataframe"})

    # Ensure index is datetime
    if "Date" in df.columns:
        df.set_index("Date", inplace=True)
    
    # Calculate Indicators using 'ta' library
    
    # 1. RSI (14)
    rsi = RSIIndicator(close=df["Close"], window=14)
    df["RSI"] = rsi.rsi()
    
    # 2. MACD
    macd = MACD(close=df["Close"])
    df["MACD"] = macd.macd()
    df["MACD_Signal"] = macd.macd_signal()
    
    # 3. Bollinger Bands
    bb = BollingerBands(close=df["Close"], window=20, window_dev=2)
    df["BB_High"] = bb.bollinger_hband()
    df["BB_Low"] = bb.bollinger_lband()
    
    # 4. Moving Averages
    sma50 = SMAIndicator(close=df["Close"], window=50)
    sma200 = SMAIndicator(close=df["Close"], window=200)
    df["SMA_50"] = sma50.sma_indicator()
    df["SMA_200"] = sma200.sma_indicator()

    # Get the latest row
    latest = df.iloc[-1]
    
    # Generate a semantic summary
    summary = {
        "date": str(latest.name),
        "price": float(latest["Close"]),
        "rsi": float(latest["RSI"]),
        "macd_signal": "Bullish" if latest["MACD"] > latest["MACD_Signal"] else "Bearish",
        "bb_status": "Upper Band" if latest["Close"] > latest["BB_High"] else ("Lower Band" if latest["Close"] < latest["BB_Low"] else "Middle"),
        "sma_50": float(latest["SMA_50"]),
        "sma_200": float(latest["SMA_200"]),
        "trend_50_200": "Golden Cross" if latest["SMA_50"] > latest["SMA_200"] else "Death Cross"
    }
    
    return json.dumps(summary, indent=2)
