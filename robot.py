# -*- coding: utf-8 -*-
import os
import json
import time
import random
import requests
import smtplib
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from urllib.parse import quote

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (os.environ.get("SUPABASE_SECRET_KEY") or os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_KEY") or "")
GMAIL_ADRESSE = os.environ.get("GMAIL_ADRESSE", "christianoroman54@gmail.com")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
TABLE = "Article"

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")

RSS_SOURCES = [
    (" RFI Afrique", "https://www.rfi.fr/fr/afrique/rss"),
    (" France 24 Afrique", "https://www.france24.com/fr/afrique/rss"),
    (" RFI Monde", "https://www.rfi.fr/fr/rss"),
    (" France 24 Monde", "https://www.france24.com/fr/rss"),
    (" BBC Afrique", "https://www.bbc.com/afrique"),
]

MOTS_IMPORTANTS = ["guerre", "conflit", "ukraine", "gaza", "soudan", "rdc", "sahel", "sne", "electricite", "électricité", "60 milliards", "brazzaville", "congo", "gouvernement", "président", "president", "election", "élection", "economie", "économie", "attaque", "bombardement", "sommet", "onu", "afrique", "crise", "inondation", "sante", "santé"]
MOTS_INTERDITS = ["star", "people", "influenceur", "tiktok", "buzz", "top 10", "horoscope", "blague", "meme", "celebrite", "célébrité", "football transfert rumeur"]

IMAGES_PAR_CATEGORIE = {
    "Actualite": "https://images.unsplash.com/photo-1504711434969-e33886168f5c?w=1200",
    "Economie": "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?w=1200",
    "Sport": "https://images.unsplash.com/photo-1461896836934-ffe607ba8211?w=1200",
    "Societe": "https://images.unsplash.com/photo-1573164713988-8665fc963095?w=1200",
    "Culture": "https://images.unsplash.com/photo-1493225457124-a3eb161ffa5f?w=1200",
    "Sante": "https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=1200",
    "Politique": "https://images.unsplash.com/photo-1529107386315-e1a2ed48a620?w=1200",
}

def image_pour(categorie, image_rss):
    if image_rss and image_rss.startswith("http"):
        return image_rss
    return IMAGES_PAR_CATEGORIE.get(categorie, IMAGES_PAR_CATEGORIE["Actualite"])

def fetch_rss(nom_source, url):
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent": "GLX12-Robot/1.0"})
        if not r.ok:
            print(f"RSS {nom_source} erreur {r.status_code}")
            return []
        root = ET.fromstring(r.content)
        items = []
        for item in root.iter("item"):
            titre = (item.findtext("title") or "").strip()
            desc = (item.findtext("description") or "").strip()
            lien = (item.findtext("link") or "").strip()
            date = (item.findtext("pubDate") or "").strip()
            image_rss = ""
            enc = item.find("enclosure")
            if enc is not None and enc.get("url"):
                image_rss = enc.get("url")
            if not image_rss:
                for child in item:
                    if "content" in child.tag and child.get("url"):
                        image_rss = child.get("url")
                        break
            if not image_rss:
                if 'src="' in desc:
                    try:
                        image_rss = desc.split('src="')[1].split('"')[0]
                    except:
                        image_rss = ""
            if titre:
                items.append({"source": nom_source, "titre": titre, "description": desc, "lien": lien, "date": date, "image": image_rss})
        print(f"RSS {nom_source} : {len(items)} articles trouvés")
        return items[:10]
    except Exception as e:
        print(f"RSS {nom_source} impossible : {e}")
        return []

def get_deja_publies():
    try:
        url = f"{SUPABASE_URL}/rest/v1/{quote(TABLE, safe='')}?select=Titre,lien&order=created_at.desc&limit=200"
        r = requests.get(url, headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}, timeout=20)
        if r.ok:
            data = r.json()
            titres = [x.get("Titre","").lower().strip() for x in data]
            liens = [x.get("lien","").strip() for x in data if x.get("lien")]
            return titres, liens
        # Si colonne lien absente, on retombe sur titres seulement
        if r.status_code == 400:
            print("Colonne 'lien' absente, vérification sur titre seulement. Crée la colonne pour un meilleur anti-doublon.")
            url2 = f"{SUPABASE_URL}/rest/v1/{quote(TABLE, safe='')}?select=Titre&order=created_at.desc&limit=200"
            r2 = requests.get(url2, headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}, timeout=20)
            if r2.ok:
                return [x.get("Titre","").lower().strip() for x in r2.json()], []
        return [], []
    except Exception as e:
        print("Impossible de vérifier les doublons :", e)
        return [], []

def score_importance(titre, desc):
    texte = (titre + " " + desc).lower()
    for m in MOTS_INTERDITS:
        if m in texte:
            return -100
    score = 0
    for m in MOTS_IMPORTANTS:
        if m in texte:
            score += 10
    if "congo" in texte or "brazzaville" in texte or "sne" in texte:
        score += 20
    if "guerre" in texte or "conflit" in texte:
        score += 20
    return score

def choisir_actualite():
    toutes = []
    for nom, url in RSS_SOURCES:
        toutes.extend(fetch_rss(nom, url))
    if not toutes:
        raise RuntimeError("Aucun flux RSS n'a répondu.")

    vus = set()
    uniques = []
    for a in toutes:
        cle = a["lien"].strip().lower() or a["titre"].lower().strip()
        if cle and cle not in vus:
            vus.add(cle)
            uniques.append(a)
    toutes = uniques

    titres_deja, liens_deja = get_deja_publies()
    liens_deja_set = set(liens_deja)

    candidates = []
    for a in toutes:
        if a["lien"].strip() in liens_deja_set:
            continue
        if a["titre"].lower().strip() in titres_deja:
            continue
        if any(a["titre"].lower()[:40] in d for d in titres_deja):
            continue
        s = score_importance(a["titre"], a["description"])
        if s < 0:
            continue
        candidates.append((s, a))

    if not candidates:
        raise RuntimeError("Aucune actualité nouvelle. Toutes déjà publiées. Le robot s'arrête, il ne republie pas.")
    candidates.sort(key=lambda x: x[0], reverse=True)
    print(f"Actualité choisie (score {candidates[0][0]}) : {candidates[0][1]['titre']} - Source : {candidates[0][1]['source']} - Image : {candidates[0][1].get('image','')[:80]}")
    return candidates[0][1]

def categorie_pour(titre, desc):
    texte = (titre + " " + desc).lower()
    if "sport" in texte or "football" in texte or "can " in texte:
        return "Sport"
    if "economie" in texte or "économie" in texte or "sne" in texte or "milliards" in texte or "entreprise" in texte:
        return "Economie"
    if "sante" in texte or "santé" in texte or "education" in texte or "éducation" in texte or "societe" in texte or "société" in texte:
        return "Societe"
    return "Actualite"

def generer_article(actualite, categorie):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    prompt = f"""
Tu es un journaliste professionnel du média GLX 12 à Brazzaville, Congo.
Tu dois écrire un article à partir d'une VRAIE actualité qui vient de sortir. Ne pas inventer d'événement.
SOURCE : {actualite['source']}
TITRE SOURCE : {actualite['titre']}
DESCRIPTION SOURCE : {actualite['description']}
LIEN SOURCE : {actualite['lien']}
DATE : {actualite['date']}
CATEGORIE : {categorie}
CONSIGNES STRICTES :
1. Reste fidèle à l'actualité source. Ne fabrique pas de chiffres, pas de citations inventées, pas de statistiques inventées.
2. Titre accrocheur mais vrai, proche du titre source.
3. Introduction claire : quoi, où, quand.
4. 5 à 6 paragraphes : les faits, le contexte, les enjeux pour le Congo et l'Afrique.
5. Conclusion pertinente.
6. Français professionnel, simple et vrai.
7. Si l'info concerne le Congo (SNE, Brazzaville, gouvernement), explique pourquoi c'est important pour les Congolais.
Réponds uniquement en JSON :
{{"titre": "Titre de l'article", "contenu": "Contenu complet de l'article"}}
"""
    donnees = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}}
    for tentative in range(1, 5):
        try:
            print(f"Gemini : tentative {tentative}/4")
            reponse = requests.post(url, params={"key": GEMINI_API_KEY}, json=donnees, timeout=120)
            if reponse.status_code in (429, 500, 502, 503, 504):
                raise requests.exceptions.HTTPError(f"Erreur temporaire Gemini : {reponse.status_code}")
            reponse.raise_for_status()
            resultat = reponse.json()
            candidats = resultat.get("candidates", [])
            if not candidats:
                raise ValueError("Gemini n'a retourné aucun article.")
            texte = candidats[0]["content"]["parts"][0]["text"]
            article = json.loads(texte)
            titre = article.get("titre", "").strip()
            contenu = article.get("contenu", "").strip()
            if not titre or not contenu:
                raise ValueError("Article incomplet.")
            return titre, contenu
        except Exception as erreur:
            print("Erreur Gemini :", erreur)
            if tentative == 4:
                raise
            attente = 2 ** tentative + random.randint(0, 2)
            print(f"Nouvel essai dans {attente} secondes.")
            time.sleep(attente)

def publier_supabase(titre, categorie, contenu, image="", lien=""):
    url = f"{SUPABASE_URL}/rest/v1/" + quote(TABLE, safe="")
    headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
    # 1er essai AVEC lien
    donnees = {"Titre": titre, "contenu": contenu, "categorie": categorie, "image": image, "statut": "publie", "lien": lien}
    reponse = requests.post(url, headers=headers, json=donnees, timeout=30)
    # Si colonne lien absente, 2e essai SANS lien, ne plante plus
    if not reponse.ok and "lien" in reponse.text and "PGRST204" in reponse.text:
        print("Colonne 'lien' absente dans Supabase, publication sans lien.")
        donnees.pop("lien", None)
        reponse = requests.post(url, headers=headers, json=donnees, timeout=30)
    if not reponse.ok:
        raise RuntimeError(f"Erreur Supabase : {reponse.status_code} {reponse.text}")
    resultat = reponse.json()
    if not resultat:
        raise RuntimeError("Supabase n'a confirmé aucun article enregistré.")
    print(f"Article enregistré. Image utilisée : {image[:100]}")
    return resultat

def envoyer_notification(titre, categorie, contenu):
    if not GMAIL_APP_PASSWORD:
        print("Gmail non configuré : notification ignorée.")
        return
    try:
        message = MIMEMultipart()
        message["From"] = GMAIL_ADRESSE
        message["To"] = GMAIL_ADRESSE
        message["Subject"] = f"GLX 12 - Nouvel article publié : {titre}"
        corps = f"Bonjour,\n\nUn nouvel article vient d'être publié automatiquement sur GLX 12.\n\nTITRE : {titre}\nCATEGORIE : {categorie}\n\nCONTENU :\n\n{contenu}\n\nGLX 12 - Média
