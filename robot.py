import os, json, time, urllib.request, urllib.error

gemini_key = os.environ["GEMINI_API_KEY"]
supabase_url = os.environ["SUPABASE_URL"].rstrip("/")
supabase_key = os.environ.get("SUPABASE_SECRET_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_KEY") or ""

prompt = (
    "Ecris un article d'actualite du Congo (Brazzaville et RDC) pour le journal GLX-12. "
    "Choisis un sujet different a chaque fois. "
    "Reponds UNIQUEMENT avec un objet JSON valide, sans texte autour, avec ces champs : "
    "titre (court, sans point final), "
    "contenu (4 a 6 phrases), "
    "categorie (une seule parmi : Actualite, Politique, Societe, Sport, Culture, Economie), "
    "mot_image (un seul mot en anglais pour trouver une photo, par exemple : football, market, river, city, music, school)"
)

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"
data = {"contents": [{"parts": [{"text": prompt}]}]}

texte = None
for essai in range(1, 6):
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode(),
            headers={"Content-Type": "application/json", "x-goog-api-key": gemini_key},
            method="POST",
        )
        with urllib.request.urlopen(req) as r:
            resultat = json.load(r)
        texte = resultat["candidates"][0]["content"]["parts"][0]["text"]
        break
    except urllib.error.HTTPError as e:
        print("Essai", essai, "Google occupe, code", e.code)
        if essai == 5:
            raise
        time.sleep(20)

texte = texte.strip().replace("```json", "").replace("```", "").strip()
article = json.loads(texte)
print("Article :", article)

mot = article.get("mot_image", "congo").strip().replace(" ", "")
image = "https://loremflickr.com/1200/700/" + mot

payload = {
    "Titre": article["titre"],
    "contenu": article["contenu"],
    "categorie": article.get("categorie", "Actualite"),
    "image": image,
}

req2 = urllib.request.Request(
    supabase_url + "/rest/v1/Article",
    data=json.dumps(payload).encode(),
    headers={
        "Content-Type": "application/json",
        "apikey": supabase_key,
        "Authorization": "Bearer " + supabase_key,
        "Prefer": "return=representation",
    },
    method="POST",
)
with urllib.request.urlopen(req2) as r:
    print("SUPABASE OK :", r.read().decode())
