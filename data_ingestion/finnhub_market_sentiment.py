import pandas as pd
import time
import requests
from dotenv import load_dotenv
import os

load_dotenv()
API_KEY = os.getenv("FINNHUB_API_KEY")


current_time = int(time.time())
one_hour_ago = current_time - 3600

api_url = "https://finnhub.io/api/v1/company-news"
params = {
    "symbol": "AAPL",
    # "resolution": "5",
    # "from": one_hour_ago,
    # "to": current_time,
    "from": "2026-04-13",
    "to": "2026-04-14",
    "token": API_KEY
}

response = requests.get(api_url, params=params)
json_data = response.json()

market_data_df = pd.DataFrame(json_data)

market_data_df = market_data_df[[
    "datetime", 
    "headline", 
    "source", 
    "summary",
    "url"
    ]]

market_data_df["datetime"] = pd.to_datetime(market_data_df["datetime"], unit='s')


print(market_data_df.to_string())
