# HUNTER VPN STORE

Flask web application for deployment on Render.

## Render settings
- Runtime: Python
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

Set a strong `SECRET_KEY` environment variable in Render before using accounts.

Important: Render free instances have ephemeral local storage. Do not use this deployment for real customer accounts, wallet balances, or orders until persistent database storage is configured.
