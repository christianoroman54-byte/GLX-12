import os
import json
import urllib.request

gemini_key = os.environ["GEMINI_API_KEY"]
supabase_url = os.environ["SUPABASE_URL"]
supabase_key = os.environ["SUPABASE_SECRET_KEY"]

print("Secrets OK")
print("Supabase:", supabase_url)

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"

data = {
    "contents": [{
        "parts": [{"text": "Dis bonjour en une phrase courte pour GLX-12, un site du Congo."}]
    }]
}

req = urllib.request.Request(
    url,
    data=json.dumps(data).encode(),
    headers={
        "Content-Type": "application/json",
        "x-goog-api-key": gemini_key
    },
    method="POST"
)

with urllib.request.urlopen(req) as response:
    result = json.loads(response.read())

texte = result["candidates"][0]["content"]["parts"][0]["text"]
print("Gemini dit:", texte)
