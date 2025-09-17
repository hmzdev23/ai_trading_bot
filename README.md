# AI Trading Bot

A modern, AI-powered trading bot for equities, featuring a user-friendly Python GUI and advanced portfolio management capabilities. This project integrates real-time trading with Alpaca, AI-driven portfolio analysis, and a secure, extensible architecture.

## Features

- **Automated Trading**: Place and manage equity orders automatically using the Alpaca API.
- **Modern GUI**: Intuitive, responsive interface built with Tkinter for easy equity management and trade visualization.
- **AI Portfolio Assistant**: Integrated AI chat (powered by Azure OpenAI) analyzes your portfolio, evaluates risk, and provides actionable trade recommendations.
- **Multi-level Order Placement**: Supports advanced order strategies with customizable levels and drawdown triggers.
- **Risk Management**: Built-in risk analysis and exposure tracking to help you optimize your portfolio.
- **Secure Credential Management**: All API keys and secrets are stored in a `.env` file and never committed to source control.

## Getting Started

### Prerequisites
- Python 3.8+
- An Alpaca account (for trading API access)
- Azure OpenAI access (for AI chat)

### Installation
1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/ai_trading_bot.git
   cd ai_trading_bot
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Set up your `.env` file:**
   Create a `.env` file in the project root with the following content:
   ```env
   ALPACA_KEY=your_alpaca_key
   ALPACA_SECRET=your_alpaca_secret
   ALPACA_BASE_URL=https://paper-api.alpaca.markets/
   GITHUB_PAT=your_github_pat
   AZURE_ENDPOINT=https://models.github.ai/inference
   ```

### Running the Bot
```bash
python bot.py
```

## Usage
- **Add Equities**: Enter a symbol, number of levels, and drawdown percentage to start tracking a new equity.
- **Toggle Systems**: Turn automated trading on/off for each equity.
- **AI Chat**: Ask the AI assistant for portfolio analysis, risk assessment, or trade advice.

## Security
- **Never share your `.env` file.**
- All sensitive credentials are loaded from environment variables and are excluded from version control via `.gitignore`.

## Contributing
Pull requests are welcome! For major changes, please open an issue first to discuss what you would like to change.

## Acknowledgements
- [Alpaca](https://alpaca.markets/) for trading APIs
- [Azure OpenAI](https://azure.microsoft.com/en-us/products/ai-services/openai-service/) for AI chat
- [Tkinter](https://docs.python.org/3/library/tkinter.html) for the GUI framework

