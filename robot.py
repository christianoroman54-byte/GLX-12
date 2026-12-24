import os
import requests
import json

# --- 1. CLES ---
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or ""
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

print("SUPABASE_URL present:", bool(SUPABASE_URL))
print("SUPABASE_KEY present:", bool(SUPABASE_KEY), "len:", len(SUPABASE_KEY))
print("GEMINI_KEY present:", bool(GEMINI_API_KEY))

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR: GEMINI_API_KEY manquant dans les secrets 【entity-GitHub¦canonical_name=GitHub】")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR: SUPABASE_URL ou SUPABASE_SECRET_KEY manquant")

# --- 2. GENERER L'ARTICLE AVEC GEMINI ---
prompt = "Ecris un article de blog court, interessant et actuel en francais, avec un titre accrocheur. Format: TITRE sur la premiere ligne, puis le contenu."

url_gemini = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent?key={GEMINI_API_KEY}"

r = requests.post(url_gemini, json={
    "contents": [{"parts": [{"text": prompt}]}]
}, timeout=60)

print("Gemini status:", r.status_code)
if r.status_code != 200:
    print(r.text[:1000])
    raise SystemExit("ERREUR Gemini")

text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
lines = [l.strip() for l in text.split("\n") if l.strip()]
title = lines[0].replace("#", "").strip()[:200]
content = "\n".join(lines[1:]).strip() or text

print("Titre:", title)

# --- 3. ENVOYER DANS SUPABASE ---
headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

payload = {"title": title, "content": content}

resp = requests.post(
    f"{SUPABASE_URL}/rest/v1/Article",
    headers=headers,
    json=payload,
    timeout=30
)

print("Supabase status:", resp.status_code)
print(resp.text[:1000])

if resp.status_code not in (200, 201):
    raise SystemExit(f"ERREUR Supabase: {resp.status_code}")

print("OK - Article publie !")
