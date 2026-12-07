"""Idempotent bootstrap of the owner's 17 provider slots; no credentials."""
import time

PROVIDERS = (
    ("gemini","Gemini API"), ("openrouter","OpenRouter"),
    ("cloudflare","Cloudflare"), ("nvidia","NVIDIA"),
    ("kilo","Kilo"), ("opentyphoon","OpenTyphoon"),
    ("requesty","Requesty"), ("sea-lion","SEA-LION"),
    ("aihubmix","AIHubMix"), ("ollama","Ollama"),
    ("pollinations","Pollinations"), ("routeway","Routeway"),
    ("kiwi","Kiwi"), ("agnes","Agnes"),
    ("cohere","Cohere"), ("mistral","Mistral"), ("aionlabs","AionLabs"),
)

def seed(conn):
    now=int(time.time())
    with conn:
        for slug,name in PROVIDERS:
            conn.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,?)",
                ("provider-"+slug,"providers",name,"Adapter configuration and connection test required",now))
            conn.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,?)",
                ("agent-"+slug,"agents",name+" agent","Draft passport; provider="+slug+"; not enabled",now))
        conn.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,?)",
            ("integration-slack","integrations","Slack","Primary colony communication; bot installation and channel configuration required",now))
        conn.execute("INSERT OR IGNORE INTO records VALUES(?,?,?,?,?)",
            ("integration-telegram","integrations","Telegram","Optional manager bridge; not connected",now))
