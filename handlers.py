import os
import base64
import anthropic
from telegram import Update
from telegram.ext import ContextTypes
from yt_dlp_helper import extract_text
from notion_webhook import send_to_notion

claude = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))

SUPPORTED_DOMAINS = ['instagram.com', 'instagr.am']


def is_supported_url(url: str) -> bool:
    """
    Check if URL is from a supported platform.
    Currently supports Instagram only.
    Extend SUPPORTED_DOMAINS to add more platforms (YouTube, TikTok, etc.)
    """
    return any(domain in url for domain in SUPPORTED_DOMAINS)


async def structure_with_claude(text: str) -> str:
    """
    Send raw text to Claude and get back a structured bullet list.
    Used for processing reel descriptions/subtitles.
    """
    response = claude.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": (
                "Extract structured information from this reel text. "
                "Return ONLY a bullet list with no introduction, "
                "each item on a new line. Text: " + text
            )
        }]
    )
    return response.content[0].text


async def structure_image_with_claude(image_bytes: bytes, mime_type: str) -> str:
    """
    Send a screenshot to Claude Vision and get back structured content.
    Used when user sends a screenshot instead of a URL.
    """
    image_data = base64.standard_b64encode(image_bytes).decode('utf-8')

    response = claude.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": mime_type,
                        "data": image_data
                    }
                },
                {
                    "type": "text",
                    "text": (
                        "Extract structured information from this screenshot. "
                        "Return ONLY a bullet list with no introduction, "
                        "each item on a new line."
                    )
                }
            ]
        }]
    )
    return response.content[0].text


async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle incoming reel URL.
    Flow: URL → yt-dlp (extract text) → n8n webhook → Notion
    """
    url = update.message.text.strip()

    if not is_supported_url(url):
        await update.message.reply_text("⚠️ Only Instagram URLs are supported for now.")
        return

    msg = await update.message.reply_text("⏳ Processing reel...")

    # Extract text via yt-dlp (subtitles → description → None)
    text = extract_text(url)
    if not text:
        await msg.edit_text(
            "❌ Could not extract text from this reel.\n"
            "Try sending a screenshot instead."
        )
        return

    tag = context.user_data.get('tag', 'general')

    # Send raw text + metadata to n8n
    # n8n will call Claude to structure the text, then save to Notion
    success = await send_to_notion(url=url, tag=tag, text=text)

    if success:
        await msg.edit_text(
            f"✅ Saved to Notion!\n\n🏷 Tag: `{tag}`",
            parse_mode='Markdown'
        )
    else:
        await msg.edit_text("❌ Failed to save to Notion. Check n8n logs.")


async def handle_image(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Handle incoming screenshot.
    Flow: Image → Claude Vision → n8n webhook → Notion
    """
    msg = await update.message.reply_text("⏳ Reading screenshot...")

    # Get highest resolution photo
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    image_bytes = await file.download_as_bytearray()

    # Claude Vision processes the image directly (no yt-dlp needed)
    structured = await structure_image_with_claude(bytes(image_bytes), "image/jpeg")
    tag = context.user_data.get('tag', 'general')

    success = await send_to_notion(
        url="screenshot",
        tag=tag,
        text=structured
    )

    if success:
        await msg.edit_text(
            f"✅ Saved to Notion!\n\n🏷 Tag: `{tag}`\n\n{structured}",
            parse_mode='Markdown'
        )
    else:
        await msg.edit_text("❌ Failed to save to Notion. Check n8n logs.")


async def handle_save_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /save <tag> — set tag for next saves.
    Example: /save london
    """
    if not context.args:
        await update.message.reply_text(
            "Please provide a tag:\n"
            "Example: `/save london`",
            parse_mode='Markdown'
        )
        return

    tag = context.args[0].lower()
    context.user_data['tag'] = tag
    await update.message.reply_text(
        f"🏷 Tag set: `{tag}`\n\nNow send a reel URL or screenshot.",
        parse_mode='Markdown'
    )


async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /start — show welcome message and usage instructions.
    """
    await update.message.reply_text(
        "👋 Hi! I save structured content from reels to Notion.\n\n"
        "How to use:\n"
        "1️⃣ `/save <tag>` — set a tag (e.g. `/save london`)\n"
        "2️⃣ Send a reel URL or screenshot\n"
        "3️⃣ Done — entry appears in your Notion database\n\n"
        "Supported sources: Instagram\n"
        "Coming soon: YouTube Shorts, TikTok",
        parse_mode='Markdown'
    )