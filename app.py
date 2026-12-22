import os
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHAT_ID = os.getenv("CHAT_ID", "").strip()
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")

async def tg_send(method: str, payload: dict):
    if not BOT_TOKEN:
        return
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(
                f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
                json=payload,
            )
    except Exception:
        pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    if BOT_TOKEN and RENDER_URL:
        await tg_send("setWebhook", {"url": f"{RENDER_URL}/telegram"})
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    return {"status": "ok"}

@app.post("/telegram")
async def telegram_webhook(request: Request):
    data = await request.json()
    msg = data.get("message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    if chat_id and (msg.get("text") or "").startswith("/start"):
        await tg_send(
            "sendMessage",
            {"chat_id": chat_id, "text": f"Твой ID: {chat_id}"},
        )
    return {"ok": True}

def alice_reply(req: dict, text: str, end_session: bool = False):
    return {
        "version": req.get("version", "1.0"),
        "session": req.get("session", {}),
        "response": {"text": text, "end_session": end_session},
    }

@app.post("/alice")
async def alice_webhook(request: Request):
    req = await request.json()
    text = ((req.get("request") or {}).get("original_utterance") or "").strip()
    if (req.get("session") or {}).get("new") or not text:
        return alice_reply(req, "Что отправить в Телеграм?")
    if not CHAT_ID:
        return alice_reply(
            req, "В Render не добавлена переменная CHAT_ID.", end_session=True
        )
    await tg_send("sendMessage", {"chat_id": CHAT_ID, "text": f"От Алисы: {text}"})
    return alice_reply(req, f"Отправила: {text}", end_session=True)
