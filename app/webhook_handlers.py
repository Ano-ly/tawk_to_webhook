from typing import Dict, Any

MAX_LINES = 12

def text_from_chat_start(payload: Dict[str, Any]) -> str:
    v = payload.get("visitor", {}) or {}
    m = (payload.get("message") or {})
    text = (m.get("text") or "").strip()
    sender_type = (m.get("sender") or {}).get("type")
    return (
        "🟢 Chat Started\n"
        f"Visitor: {v.get('name','Unknown')} <{v.get('email','-')}>\n"
        f"Location: {v.get('city','-')}, {v.get('country','-')}\n"
        f"First message ({sender_type}): {text[:400]}"
    )

def text_from_chat_end(payload: Dict[str, Any]) -> str:
    v = payload.get("visitor", {}) or {}
    return (
        "🔴 Chat Ended\n"
        f"Visitor: {v.get('name','Unknown')} <{v.get('email','-')}>"
    )

def text_from_transcript(payload: Dict[str, Any]) -> str:
    chat = payload.get("chat", {}) or {}
    v = chat.get("visitor", {}) or {}
    msgs = chat.get("messages", []) or []
    lines = []
    for i, m in enumerate(msgs[:MAX_LINES], start=1):
        who = { "a":"Agent", "v":"Visitor", "s":"System" }.get((m.get("sender") or {}).get("t"), "Unknown")
        body = (m.get("msg") or "").replace("\n", " ")
        lines.append(f"{i}. {who}: {body}")
    transcript = "\n".join(lines) if lines else "(no messages)"
    return (
        "📝 Transcript (truncated)\n"
        f"Visitor: {v.get('name','Unknown')} <{v.get('email','-')}>\n"
        f"{transcript}"
    )