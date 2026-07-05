# 💄 Beauty Guard — Telegram Spam Detection Bot

A Telegram bot that monitors your beauty-themed group using **Google Gemini AI** to detect and remove spam automatically.

## How it works

```
Message arrives → Gemini classifies it → SPAM? → Delete message + restrict user
                                         OK?   → Do nothing
```

When spam is detected, the bot:
- **Deletes** the spam message
- **Restricts** the sender: removes their ability to send messages, media, and invite new members
- The user **remains in the group** — they just can't post anymore

---

## Setup

### 1. Prerequisites
- Python 3.10+
- A Telegram bot token from @BotFather
- A Google Gemini API key

### 2. Configure `.env`
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
GEMINI_API_KEY=your_gemini_api_key
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Add the bot to your group
1. Add the bot to your beauty group
2. Make the bot an Administrator with these permissions:
   - Delete messages
   - Restrict members
3. That's it - the bot will start monitoring immediately

### 5. Run the bot
```bash
python bot.py
```

---

## Admin Commands

Use these commands in your group (only group admins can use them):

| Command | Description |
|---|---|
| `/status` | Check if the bot is running and see its config |
| `/unrestrict` | Reply to any message from a restricted user to restore their permissions |

---

## Customising Topics

Edit `prompts.py` to adjust what's allowed/forbidden — no other code changes needed.

---

## Logs

All actions are logged to `bot.log` in the project directory and to stdout.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| Bot doesn't delete messages | Make sure bot is admin with Delete messages permission |
| Bot can't restrict users | Make sure bot is admin with Restrict members permission |
| `gemini-2.5-flash` not found | Add `GEMINI_MODEL=gemini-2.0-flash` to `.env` |
| Bot misses messages | Ensure bot is admin, not a regular member |
