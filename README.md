# Reels to Notion Bot

A Telegram bot that extracts structured information from Instagram reels and saves it to a Notion database — via n8n and Claude AI.

## How it works

```
You send a reel URL or screenshot to the bot
        ↓
Python bot extracts text via yt-dlp (subtitles → description)
        ↓
Raw text is sent to n8n webhook
        ↓
n8n calls Claude API → structures text into a bullet list
        ↓
n8n creates a Notion database entry
        ↓
Bot replies: ✅ Saved to Notion
```

For screenshots: Claude Vision processes the image directly, skipping yt-dlp.

## Features

- 🔗 Instagram reel URL → structured Notion entry
- 🖼 Screenshot → Claude Vision → Notion entry
- 🏷 Tag system: `/save london` sets a tag for all subsequent saves
- 🐳 Fully Dockerized
- 🔧 n8n handles Notion integration visually — no code needed for that part

## Stack

| Component | Role |
|-----------|------|
| Python + python-telegram-bot | Telegram bot |
| yt-dlp | Extract reel metadata & subtitles |
| Claude API (Haiku) | Structure text / Vision for screenshots |
| n8n (self-hosted) | Orchestrate Claude → Notion |
| Notion API | Store structured entries |

---

## Setup

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Self-hosted n8n instance
- Anthropic API key
- Notion account

---

### Step 1 — Telegram Bot

1. Message [@BotFather](https://t.me/BotFather) → `/newbot`
2. Save the bot token

---

### Step 2 — Notion Database

1. Create a new **Full page database** in Notion (name it `Reels` or anything you like)
2. Add these fields:

| Field | Type |
|-------|------|
| Name | Title |
| URL | URL |
| Tag | Select |
| Content | Text |
| Source | Select |
| Saved at | Date |

3. Go to [notion.so/my-integrations](https://www.notion.so/my-integrations) → **New integration** → type `Internal` → save the `secret_...` token
4. Open your database → `...` → **Connections** → add your integration

---

### Step 3 — n8n Workflow

#### 3.1 Add Notion credential

In n8n: **Credentials** → **Add credential** → **Notion API** → paste your `secret_...` token

#### 3.2 Create workflow "Reels to Notion"

Add these nodes in order:

**Node 1 — Webhook (trigger)**
```
HTTP Method: POST
Path: reels
Respond: Immediately
```

**Node 2 — IF**
```
Condition: {{ $json.body.text }} is not empty
```

**Node 3 — Code in JavaScript** (True branch)

This node calls Claude API and returns structured content:

```javascript
const item = $input.first();
const text = item.json.body.text;
const url = item.json.body.url;
const tag = item.json.body.tag;

const apiKey = 'YOUR_ANTHROPIC_API_KEY'; // paste your key here

const response = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://api.anthropic.com/v1/messages',
  headers: {
    'Content-Type': 'application/json',
    'x-api-key': apiKey,
    'anthropic-version': '2023-06-01'
  },
  body: JSON.stringify({
    model: 'claude-haiku-4-5-20251001',
    max_tokens: 1024,
    messages: [{
      role: 'user',
      content: 'Extract structured information from this reel text. Return ONLY a bullet list with no introduction, each item on a new line. Text: ' + text
    }]
  })
});

const structured = response.content[0].text;

return [{
  json: {
    url: url,
    tag: tag,
    content: structured
  }
}];
```

**Node 4 — Notion: Create a database page**
```
Credential: your Notion credential
Database: Reels
Title: {{ $json.url }}
Properties:
  URL    → {{ $json.url }}
  Tag    → {{ $json.tag }}  (Expression mode)
  Content → {{ $json.content }}
```

#### 3.3 Test the workflow

1. Click **Listen for test event** on the Webhook node
2. Run this from your server terminal:

```bash
curl -X POST http://localhost:XXXX/webhook-test/reels \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://instagram.com/reel/example",
    "text": "Top 5 places in London: Borough Market, Dishoom, Maltby Street",
    "tag": "london"
  }'
```

3. Check that a new entry appears in your Notion database
4. Click **Save** → **Publish**

---

### Step 4 — Instagram Cookies

Instagram requires authentication for yt-dlp to work.

1. Log in to Instagram in your browser (Firefox or Chrome)
2. Install a cookies export extension:
   - Firefox: [cookies.txt](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/)
   - Chrome: Get cookies.txt LOCALLY
3. Export cookies from instagram.com → save as `cookies.txt`
4. Place the file in the project root (it will be copied into the Docker container)

> ⚠️ Never commit `cookies.txt` to git — add it to `.gitignore`

---

### Step 5 — Configure & Run

```bash
# Clone the repo
git clone https://github.com/your-username/reels-to-notion-bot.git
cd reels-to-notion-bot

# Create .env
cp .env.example .env
nano .env  # fill in your values

# Place cookies.txt in project root

# Run
docker compose up -d --build
```

`.env` values:

```env
BOT_TOKEN=your_telegram_bot_token
ANTHROPIC_API_KEY=your_anthropic_api_key
N8N_WEBHOOK_URL=http://your-n8n-host:5678/webhook/reels
```

---

## Usage

| Action | What to do |
|--------|-----------|
| Set tag | `/save london` |
| Save a reel | Send Instagram URL |
| Save a screenshot | Send a photo |
| Check status | `/start` |

---

## Project Structure

```
reels-to-notion-bot/
├── src/
│   ├── bot.py              # Entry point, handler registration
│   ├── handlers.py         # Telegram message handlers
│   ├── yt_dlp_helper.py    # Extract text from reel via yt-dlp
│   └── notion_webhook.py   # Send data to n8n webhook
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Cost

Using Claude Haiku, cost per reel is approximately **$0.0002** (two hundredths of a cent).  
$15 of Anthropic credits ≈ 75,000 reels.

---

## Roadmap

- [ ] YouTube Shorts support
- [ ] TikTok support
- [ ] Whisper fallback for audio-only reels
- [ ] iOS Shortcut for one-tap sharing
- [ ] `/list` command to show recent saves

---

## License

MIT