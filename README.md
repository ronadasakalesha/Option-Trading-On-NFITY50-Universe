# Option-Trading-On-NFITY50-Universe

An automated stock screening strategy for the Nifty 50 universe. 

## Features
- Fetches real-time intraday data for 50 Nifty stocks.
- Calculates price change from 9:15 AM (market open) to 09:25 AM.
- Identifies top 2 gainers and sends automated Telegram notifications.
- Fully compatible with IST (local) and UTC (PythonAnywhere) timezones.

## Setup
1. Clone the repository.
2. Create a `.env` file with your Telegram bot credentials.
3. Run `python nifty50_gainers.py`.
