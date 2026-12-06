# Mohammad Abir – AI Agent

AI assistant for a video editor's Facebook Messenger and Instagram DMs.
It asks clients what they need, answers questions, and sends a summary to Telegram.

**Stack:** Python, Flask, Google Gemini API (free tier), Telegram Bot.

## Setup
1. Get a free Gemini API key: https://aistudio.google.com
2. Create a Telegram bot with @BotFather and get your chat id.
3. Create a Meta app at https://developers.facebook.com, add Messenger and Instagram, and get a Page access token and App secret.
4. Copy `.env.example` to `.env` and fill in the values (never upload `.env` to GitHub).
5. Run locally:
   ```
   pip install -r requirements.txt
   python app.py
   ```

## Deploy free on Render
1. Push this repo to GitHub.
2. On https://render.com create a **Web Service** from the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add the values from `.env.example` under **Environment**.
6. In Meta webhook settings use `https://YOUR-APP.onrender.com/webhook` and your `META_VERIFY_TOKEN`. Subscribe to `messages`.

## Notes
- Chat history is kept in memory and resets on restart.
- Edit `SYSTEM_PROMPT` in `app.py` to change services, prices and tone.
- If Gemini stops working, set `GEMINI_MODEL` to a current free model.
