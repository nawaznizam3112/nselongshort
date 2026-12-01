import json
from google import genai
from google.genai import types
import config
from strategies import TradeSignal

def _get_client():
    if not config.GEMINI_API_KEY:
        return None
    return genai.Client(api_key=config.GEMINI_API_KEY)

def validate_signal_with_news(signal: TradeSignal, headlines: list[str]) -> dict:
    """
    Uses Gemini 2.5 Flash to score news catalysts and veto alerts when headlines
    conflict with the trade direction or indicate binary event risk.
    """
    client = _get_client()
    if not client:
        return {
            "approved": True,
            "adjusted_confidence": signal.confidence,
            "sentiment": "NEUTRAL",
            "ai_summary": "Gemini API key not set; approved on technical confluence alone."
        }

    news_text = "\n".join(f"- {h}" for h in headlines) if headlines else "No major recent headlines found."
    prompt = f"""You are an institutional Indian equity (NSE) risk analyst.
Evaluate whether recent news supports or contradicts this technical trade setup:

Stock: {signal.symbol}
Direction: {signal.direction} ({signal.mode})
Strategy: {signal.strategy}
Entry: {signal.entry}, SL: {signal.stop_loss}, Target 1: {signal.target_1}
Technical Notes: {signal.notes}

Recent Headlines:
{news_text}

Rules:
1. If Direction is LONG and headlines show major negative catalysts (SEBI probe, fraud, weak earnings, downgrade, regulatory ban), set approved=false.
2. If Direction is SHORT and headlines show major positive catalysts (large order win, strong earnings beat, buyback, upgrade), set approved=false.
3. If headlines are neutral/routine or aligned with the trade direction, set approved=true and adjust confidence (0-100).

Return strict JSON matching the schema."""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "approved": {"type": "BOOLEAN"},
                        "adjusted_confidence": {"type": "INTEGER"},
                        "sentiment": {"type": "STRING"},
                        "ai_summary": {"type": "STRING"}
                    },
                    "required": ["approved", "adjusted_confidence", "sentiment", "ai_summary"]
                }
            )
        )
        return json.loads(response.text)
    except Exception as e:
        return {
            "approved": True,
            "adjusted_confidence": signal.confidence,
            "sentiment": "UNKNOWN",
            "ai_summary": f"AI check skipped ({e}); technical setup intact."
        }

def parse_natural_language_screen(user_query: str) -> dict:
    """Translates plain-English Screener queries into structured technical/direction filters."""
    client = _get_client()
    default_filter = {
        "direction": "BOTH",
        "min_rsi": 0,
        "max_rsi": 100,
        "min_rvol": 1.0,
        "min_adx": 0,
        "sector_keyword": ""
    }
    if not client or not user_query.strip():
        return default_filter

    prompt = f"""Convert this Indian NSE stock screener request into JSON filter parameters:
Request: "{user_query}"

Return JSON with:
- direction: "LONG", "SHORT", or "BOTH"
- min_rsi: number (0-100)
- max_rsi: number (0-100)
- min_rvol: number (e.g., 1.5 for high volume)
- min_adx: number (e.g., 20 for trending stocks)
- sector_keyword: string (optional industry filter like "IT", "Bank", "Pharma", "Auto", or "")"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "direction": {"type": "STRING"},
                        "min_rsi": {"type": "NUMBER"},
                        "max_rsi": {"type": "NUMBER"},
                        "min_rvol": {"type": "NUMBER"},
                        "min_adx": {"type": "NUMBER"},
                        "sector_keyword": {"type": "STRING"}
                    },
                    "required": ["direction", "min_rsi", "max_rsi", "min_rvol", "min_adx", "sector_keyword"]
                }
            )
        )
        return json.loads(response.text)
    except Exception:
        return default_filter
