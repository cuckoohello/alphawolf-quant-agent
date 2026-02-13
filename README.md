# 🐺 AlphaWolf AI: The Quantitative Research Agent

**AlphaWolf AI** is an advanced multi-agent research framework built on LangGraph and MCP (Model Context Protocol). It simulates a quantitative research firm's workflow, coordinating specialized analysts to produce data-driven investment memos.

## 🌟 Key Features

- **Multi-Agent Orchestration**: A "Supervisor-Worker" architecture where "The Wolf" (Supervisor) manages specialized analysts.
- **MCP Integration**: Uses the Model Context Protocol to fetch real-time market data, technical indicators, and news.
- **Loop Prevention**: Built-in TODO/DONE task tracking to ensure finite, goal-oriented research.
- **Dual Execution Modes**:
  - **Review Mode (Default)**: Supervisor reviews final reports for quality.
  - **Direct Mode (`--no-review`)**: Streamlined execution for maximum token efficiency.
- **Real-Time Streaming**: Token-by-token streaming for immediate visibility into the agent's thought process.

## 🏗️ Architecture

AlphaWolf AI employs a modular agent team:
1. **MarketDataAnalyst**: Fetches price snapshots, financials, and historical OHLCV data.
2. **QuantAnalyst**: Performs technical analysis (RSI, MACD) on raw market data.
3. **NewsAnalyst**: Scours the web for sentiment and high-impact financial headlines.
4. **ReportWriter**: Compiles disparate data points into a professional Markdown memo.

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- OpenAI API Key (or an OpenAI-compatible endpoint)

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/your-username/alphawolf-ai.git
   cd alphawolf-ai
   ```
2. Set up environment:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Agent
```bash
# Standard mode (with Supervisor review)
python3 main.py

# Direct mode (skip final review for speed/efficiency)
python3 main.py --no-review
```

## 🛠️ Configuration

Configure the following environment variables in `.env`:
- `OPENAI_API_KEY`: Your OpenAI API key.
- `OPENAI_BASE_URL`: Optional custom endpoint.
- `OPENAI_MODEL_NAME`: Default is `gpt-4o`.

## 📜 License
MIT License.
