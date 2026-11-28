#!/usr/bin/env python3
"""
scripts/setup_kaggle_auth.py - Write Kaggle credentials and verify authentication
"""

import json
import os
import subprocess
import sys

TOKEN = "KGAT_a6f138829d6c915bd187e180d3a757c3"
USERNAME = "Vidya Sagar7778878"

cred = {
    "username": USERNAME,
    "key": TOKEN,
}

paths = [
    os.path.expanduser("~/.kaggle"),
    os.path.abspath("E:/LL/.kaggle"),
]

for p in paths:
    os.makedirs(p, exist_ok=True)
    # Write kaggle.json without BOM
    with open(os.path.join(p, "kaggle.json"), "w", encoding="utf-8") as f:
        json.dump(cred, f, indent=2)
    # Write access_token without BOM
    with open(os.path.join(p, "access_token"), "w", encoding="utf-8") as f:
        f.write(TOKEN.strip())

print("Credentials written successfully to:", paths)

# Set environment variables for the current session
os.environ["KAGGLE_API_TOKEN"] = TOKEN
os.environ["KAGGLE_KEY"] = TOKEN
os.environ["KAGGLE_USERNAME"] = USERNAME
os.environ["KAGGLE_CONFIG_DIR"] = os.path.abspath("E:/LL/.kaggle")

# Test authentication using KaggleApi
try:
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    api.authenticate()
    print(" Kaggle API Authenticated successfully!")
    print(f"Config values: {api.config_values}")
    
    # Try fetching current user's datasets or username
    username = api.config_values.get("username", USERNAME)
    print(f"Active Kaggle Username: {username}")
except Exception as e:
    print(f"Authentication exception: {e}")
    sys.exit(1)
