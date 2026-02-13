
from mcp_lib_shim import FastMCP
from skills.market_data import get_ticker_snapshot, get_historical_data, get_financials
from skills.quant_analytics import calculate_indicators
from skills.web_research import search_news, search_general

# Initialize the MCP Server
mcp = FastMCP("WolfOfWallStreet")

# --- Market Data Tools ---
@mcp.tool()
def get_stock_price(ticker: str) -> str:
    """Get the current stock price and volume for a given ticker symbol."""
    return str(get_ticker_snapshot(ticker))

@mcp.tool()
def get_stock_history(ticker: str, period: str = "1mo") -> str:
    """Get historical OHLCV data for a ticker. Period options: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max."""
    return get_historical_data(ticker, period)

@mcp.tool()
def get_company_financials(ticker: str) -> str:
    """Get key financial ratios (PE, PEG, Margins) for a company."""
    return str(get_financials(ticker))

# --- Quantitative Analysis Tools ---
@mcp.tool()
def calculate_technical_indicators(ohlcv_json: str) -> str:
    """
    Calculate technical indicators (RSI, MACD, BB, SMA) from OHLCV JSON data.
    Returns a summary of the latest indicators and signals.
    """
    return calculate_indicators(ohlcv_json)

# --- Web Research Tools ---
@mcp.tool()
def search_financial_news(query: str) -> str:
    """Search for recent financial news articles."""
    results = search_news(query)
    return str(results)

@mcp.tool()
def search_web(query: str) -> str:
    """General web search for information."""
    results = search_general(query)
    return str(results)

if __name__ == "__main__":
    mcp.run()
