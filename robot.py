import os, json, urllib.request, urllib.error

gemini_key = os.environ["GEMINI_API_KEY"]
supabase_url = os.environ["SUPABASE_URL"].rstrip("/")
supabase_key = os.environ["SUPABASE_SECRET_KEY"]

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={gemini_key}"
data = {"contents": [{"parts": [{"text": "Ecris un court article d'actualite du Congo pour GLX-12. Premiere ligne: le titre. Ensuite le texte. 120 mots maximum."}]}]}
req = urllib.request.Request(url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": gemini_key}, method="POST")
with urllib.request.urlopen(req) as r:
    result = json.loads(r.read())
texte = result["candidates"][0]["content"]["parts"][0]["text"].strip()
print("Article:", texte)

req2 = urllib.request.Request(
    supabase_url + "/rest/v1/Article",
    data=json.dumps({"Titre": texte}).encode(),
    headers={"Content-Type": "application/json", "apikey": supabase_key, "Prefer": "return=representation"},
    method="POST"
)
try:
    with urllib.request.urlopen(req2) as r:
        print("SUPABASE OK:", r.read().decode())
except urllib.error.HTTPError as e:
    print("ERREUR SUPABASE:", e.code, e.read().decode())
    raise
