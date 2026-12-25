# -*- coding: utf-8 -*-
import os
import json
import requests
import time
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)
PUBLISH_APPROVED = os.environ.get("PUBLISH_APPROVED", "false").lower() == "true"
GMAIL_ADRESSE = os.environ.get("GMAIL_ADRESSE", "christianoroman54@gmail.com")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
TABLE = "Article"
IMAGE_URL = os.environ.get("GLX_IMAGE_URL", "https://images.unsplash.com/photo-1504711434969-e33886168f5c")
VIDEO_URL = os.environ.get("GLX_VIDEO_URL", "")

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")

def envoyer_email_validation(titre, categorie, contenu):
    if not GMAIL_APP_PASSWORD:
        print("Pas de mot de passe Gmail, on saute l'envoi mail.")
        return
    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_ADRESSE
        msg["To"] = GMAIL_ADRESSE
        msg["Subject"] = f"GLX 12 - A VALIDER : {titre}"
        corps = f"""
Bonjour Patron GLX 12,

Voici le nouvel article a valider :

TITRE : {titre}
CATEGORIE : {categorie}

{contenu}


Si c'est BON : va sur 【entity-GitHub¦canonical_name=GitHub】 > Actions > Run workflow avec PUBLISH_APPROVED = true
Si c'est PAS BON : ne fais rien, il reste en brouillon.

GLX 12 Robot
"""
        msg.attach(MIMEText(corps, "plain", "utf-8"))
        serveur = smtplib.SMTP("smtp.gmail.com", 587)
        serveur.starttls()
        serveur.login(GMAIL_ADRESSE, GMAIL_APP_PASSWORD)
        serveur.send_message(msg)
        serveur.quit()
        print("Email de validation envoye a :", GMAIL_ADRESSE)
    except Exception as e:
        print("Erreur envoi Gmail :", e)

SUJETS = [
    ("Societe", "Les enjeux de la jeunesse au Congo"),
    ("Technologie", "La transformation numerique en Afrique"),
    ("Sport", "Le developpement du sport chez les jeunes africains"),
    ("Culture", "La richesse de la musique congolaise"),
    ("Economie", "L'entrepreneuriat et les petites entreprises au Congo"),
    ("Sante", "La prevention et l'education a la sante"),
    ("Actualites", "Le role des medias dans la societe congolaise"),
    ("Economie", "Les opportunites economiques en Afrique centrale"),
]

categorie, sujet = SUJETS[int(time.time()) % len(SUJETS)]
print("================================")
print("GLX 12 - PRODUCTION JOURNALISTIQUE")
print("Sujet :", sujet)
print("Mode :", "PUBLIE" if PUBLISH_APPROVED else "BROUILLON + EMAIL")
print("================================")

prompt = f"""
Tu es un redacteur professionnel du media GLX 12,
base a Brazzaville, en Republique du Congo.
MISSION : Rediger un article de fond en francais impeccable.
SUJET : {sujet}
CATEGORIE : {categorie}
REGLES :
1. Proposer un titre journalistique precis.
2. Rediger une introduction interessante.
3. Developper avec plusieurs paragraphes et sous-titres.
4. Expliquer les enjeux et consequences.
5. Donner des exemples clairement presentes.
6. Terminer par une conclusion utile.
7. Francais naturel et professionnel.
8. Ne jamais inventer des chiffres, citations, personnes ou evenements.
9. Ne jamais presenter une info ancienne comme une actualite recente.
10. Si une donnee necessite verification, le signaler.
11. Ne jamais inventer de sources.
IMPORTANT : article de fond, pas actualite urgente verifiee.
Retourne exclusivement un JSON avec :
{{ "title": "Titre", "category": "{categorie}", "content": "Article complet" }}
"""

MODELES = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash-lite"]
article = None
for model in MODELES:
    try:
        print("Connexion Gemini :", model)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        response = requests.post(url, params={"key": GEMINI_API_KEY}, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.5, "responseMimeType": "application/json"}}, timeout=90)
        print("Reponse :", response.status_code)
        if response.status_code != 200:
            print(response.text[:500])
            time.sleep(2)
            continue
        result = response.json()
        generated = result["candidates"][0]["content"]["parts"][0]["text"]
        generated = generated.strip()
        generated = re.sub(r"^```json\s*|\s*```$", "", generated)
        article = json.loads(generated)
        if not article.get("title") or not article.get("content"):
            article = None
            continue
        break
    except Exception as error:
        print("Erreur Gemini :", error)
        article = None

if not article:
    raise SystemExit("ERREUR : aucun article valide genere.")

title = article["title"].strip()[:200]
content = article["content"].strip()
category = article.get("category", categorie).strip()
print("\n========== ARTICLE GLX 12 ==========")
print("TITRE :", title)
print("CATEGORIE :", category)
print("\n", content)
print("===================================")

headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
endpoint = f"{SUPABASE_URL}/rest/v1/{TABLE}"
check = requests.get(endpoint, headers=headers, params={"select": "Titre", "limit": "100"}, timeout=30)
if check.status_code != 200:
    raise SystemExit("ERREUR lecture Supabase : " + check.text[:500])
existing = check.json()
for item in existing:
    if (item.get("Titre") or "").strip().lower() == title.lower():
        raise SystemExit("ARTICLE DEJA PRESENT : aucune insertion.")

statut = "publie" if PUBLISH_APPROVED else "brouillon"
if not PUBLISH_APPROVED:
    print("\nMODE BROUILLON - ON ENVOIE LE MAIL")
    envoyer_email_validation(title, category, content)
    print("Va dans ton Gmail, lis l'article. Si c'est bon, relance avec PUBLISH_APPROVED = true")

payload = {"Titre": title, "contenu": content, "categorie": category, "image": IMAGE_URL, "video_url": VIDEO_URL, "statut": statut}
publication = requests.post(endpoint, headers=headers, json=payload, timeout=30)
print("Supabase :", publication.status_code)
print(publication.text[:1000])
if publication.status_code not in (200, 201):
    raise SystemExit("ERREUR PUBLICATION : " + publication.text[:500])

if PUBLISH_APPROVED:
    print("\nGLX 12 : ARTICLE PUBLIE AVEC SUCCES !")
else:
    print("\nGLX 12 : ARTICLE EN BROUILLON + MAIL ENVOYE - EN ATTENTE DE TA VALIDATION !")
