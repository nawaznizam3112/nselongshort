import requests
import config
from strategies import TradeSignal

def send_telegram_alert(signal: TradeSignal, ai_verdict: dict) -> bool:
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        return False

    badge = "🟢 LONG" if signal.direction == "LONG" else "🔴 SHORT"
    text = (
        f"*{badge} | {signal.symbol} ({signal.mode})*\n"
        f"📌 *Strategy:* {signal.strategy}\n"
        f"💰 *Entry:* ₹{signal.entry} | *SL:* ₹{signal.stop_loss}\n"
        f"🎯 *T1:* ₹{signal.target_1} | *T2:* ₹{signal.target_2}\n"
        f"📊 *RVOL:* {signal.rvol}x | *RSI:* {signal.rsi} | *ADX:* {signal.adx}\n"
        f"🤖 *AI Confidence:* {ai_verdict.get('adjusted_confidence', signal.confidence)}% ({ai_verdict.get('sentiment', 'NEUTRAL')})\n"
        f"📰 *Catalyst Note:* {ai_verdict.get('ai_summary', '')}"
    )

    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            url,
            json={"chat_id": config.TELEGRAM_CHAT_ID, "text": text, "parse_mode": "Markdown"},
            timeout=8
        )
        return resp.status_code == 200
    except Exception:
        return False
