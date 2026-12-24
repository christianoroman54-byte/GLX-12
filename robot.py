import os
import requests
import time

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or ""
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR: SUPABASE manquant")

# --- 1. GEMINI OU SECOURS ---
title = ""
content = ""
models = ["gemini-2.5-flash", "gemini-3.8-flash", "gemini-2.0-flash-lite"]

for model in models:
    try:
        print(f"Essai modele: {model}")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        r = requests.post(url, json={
            "contents": [{"parts": [{"text": "Ecris un article de blog court et interessant en francais. TITRE sur la premiere ligne, puis le contenu."}]}]
        }, timeout=60)
        print(f"{model} status: {r.status_code}")
        if r.status_code == 200:
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            title = lines[0].replace("#", "").strip()[:200]
            content = "\n".join(lines[1:]).strip() or text
            break
        time.sleep(2)
    except Exception as e:
        print(f"Erreur {model}: {e}")
        continue

if not title or not content:
    print("Gemini indisponible, utilisation article de secours")
    title = "Les actualites du jour et les tendances a suivre"
    content = (
        "Dans un monde qui change vite, rester informe est essentiel. "
        "La technologie, le sport, la culture et l'economie evoluent chaque jour. "
        "Dans cet article, nous vous proposons un resume clair des tendances du moment, "
        "avec des conseils pratiques pour rester a jour et prendre les bonnes decisions. "
        "Restez connecte pour plus d'articles."
    )

print("Titre:", title)

# --- 2. ESSAYER TOUS LES NOMS DE COLONNES POSSIBLES ---
headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

payloads = [
    {"title": title, "content": content},
    {"title": title, "body": content},
    {"title": title, "description": content},
    {"titre": title, "contenu": content},
    {"title": title},
    {"titre": title},
]

ok = False
for payload in payloads:
    print(f"Essai colonnes: {list(payload.keys())}")
    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/Article",
        headers=headers,
        json=payload,
        timeout=30
    )
    print("Supabase status:", resp.status_code)
    print(resp.text[:500])
    if resp.status_code in (200, 201):
        ok = True
        break

if not ok:
    raise SystemExit("ERREUR Supabase: aucune combinaison de colonnes n'a marche")

print("OK - Article publie !")
