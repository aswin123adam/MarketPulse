import requests
import pandas as pd
from dotenv import load_dotenv
import os
import time

load_dotenv()
API_KEY = os.getenv("TWELVE_DATA_API_KEY")

current_time = int(time.time())
one_hour_ago = current_time - 3600
api_url = "https://api.twelvedata.com/time_series"

params = {
    "symbol": "AAPL",
    "interval": "1min",
    "start_date": "2026-04-13 00:00:00",
    "end_date": "2026-04-14 00:00:00",
    "apikey": API_KEY
}

response = requests.get(api_url, params=params)
json_data = response.json()

print(json_data)