# Super Bot Pro (Render / Webhook, No API keys)

### Features
- `/start`, `/help`, `/id`, `/about`
- Small talk replies (سلام/خداحافظ)
- `/say <text>` → TTS with gTTS (voice message)
- `/qrcode <text>` → Generate QR code
- `/translate <text>` → Auto detect + translate fa↔en
- `/cat`, `/dog`, `/meme` → random media (no API key)
- Photo → Sticker (converts photo to WEBP 512x512)
- `/admin` (checks `ADMIN_ID`)

### Deploy on Render (Free Web Service)
1. Push these files to your GitHub repo.
2. On Render: **New → Web Service → Connect GitHub repo**.
3. Settings:
   - Build Command:
     ```
     pip install -r requirements.txt
     ```
   - Start Command:
     ```
     python bot.py
     ```
   - Environment Variables:
     - `BOT_TOKEN=<your bot token>`
     - (optional) `ADMIN_ID=<your numeric Telegram ID>`
4. After deploy, Render gives you `Public URL` like `https://your-app.onrender.com`.  
   The bot auto-sets webhook using `RENDER_EXTERNAL_URL` env var. If webhook wasn't set, open:
   ```
   https://api.telegram.org/bot<token>/setWebhook?url=https://your-app.onrender.com/<token>
   ```

### Notes
- Render sets `PORT` and `RENDER_EXTERNAL_URL` automatically on Web Services.
- If running locally, it falls back to long polling.
