
# -*- coding: utf-8 -*-
import os
import json
import requests
import time
import re

# ==========================================
# GLX 12 - ROBOT JOURNALISTIQUE GEMINI
# ==========================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

# Modération : publication désactivée par défaut
PUBLISH_APPROVED = (
    os.environ.get("PUBLISH_APPROVED", "false").lower() == "true"
)

# Table existante
TABLE = "Article"

# Image provisoire, configurable
IMAGE_URL = os.environ.get(
    "GLX_IMAGE_URL",
    "https://images.unsplash.com/photo-1504711434969-e33886168f5c"
)

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")

# ==========================================
# SUJETS
# ==========================================

SUJETS = [
    ("Société", "Les enjeux de la jeunesse au Congo"),
    ("Technologie", "La transformation numérique en Afrique"),
    ("Sport", "Le développement du sport chez les jeunes africains"),
    ("Culture", "La richesse de la musique congolaise"),
    ("Economie", "L'entrepreneuriat et les petites entreprises au Congo"),
    ("Santé", "La prévention et l'éducation à la santé"),
    ("Actualités", "Le rôle des médias dans la société congolaise"),
    ("Economie", "Les opportunités économiques en Afrique centrale"),
]

categorie, sujet = SUJETS[
    int(time.time()) % len(SUJETS)
]

print("================================")
print("GLX 12 - PRODUCTION JOURNALISTIQUE")
print("Sujet :", sujet)
print("================================")

# ==========================================
# GENERATION GEMINI
# ==========================================

prompt = f"""
Tu es un rédacteur professionnel du média GLX 12,
basé à Brazzaville, en République du Congo.

MISSION :
Rédiger un article de fond en français impeccable.

SUJET : {sujet}
CATEGORIE : {categorie}

REGLES OBLIGATOIRES :

1. Proposer un titre journalistique précis.
2. Rédiger une introduction intéressante.
3. Développer le sujet avec plusieurs paragraphes.
4. Ajouter des sous-titres pertinents.
5. Expliquer les enjeux et les conséquences.
6. Donner des exemples clairement présentés.
7. Terminer par une conclusion utile au lecteur.
8. Employer un français naturel et professionnel.
9. Ne jamais inventer des chiffres, des citations,
   des personnes ou des événements.
10. Ne jamais présenter une information ancienne
    comme une actualité récente.
11. Si une donnée nécessite une vérification,
    le signaler explicitement.
12. Ne jamais inventer de sources.

IMPORTANT :
Il s'agit d'un article de fond et non d'une
actualité urgente vérifiée.

Retourne exclusivement un objet JSON avec :
{{
  "title": "Titre de l'article",
  "category": "{categorie}",
  "content": "Article complet"
}}
"""

MODELES = [
    "gemini-2.5-flash",
    "gemini-2.0-flash"
]

article = None

for model in MODELES:
    try:
        print("Connexion Gemini :", model)

        url = (
            "https://generativelanguage.googleapis.com/"
            f"v1beta/models/{model}:generateContent"
        )

        response = requests.post(
            url,
            params={"key": GEMINI_API_KEY},
            json={
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": 0.5,
                    "responseMimeType": "application/json"
                }
            },
            timeout=90
        )

        print("Réponse :", response.status_code)

        if response.status_code != 200:
            print(response.text[:500])
            time.sleep(2)
            continue

        result = response.json()
        generated = (
            result["candidates"][0]["content"]["parts"][0]["text"]
        )

        # Nettoyage JSON
        generated = generated.strip()
        generated = re.sub(
            r"^```json\s*|\s*```$",
            "",
            generated
        )

        article = json.loads(generated)

        if not article.get("title") or not article.get("content"):
            article = None
            continue

        break

    except Exception as error:
        print("Erreur Gemini :", error)
        article = None

if not article:
    raise SystemExit(
        "ERREUR : aucun article valide généré. "
        "Aucune publication effectuée."
    )

title = article["title"].strip()[:200]
content = article["content"].strip()
category = article.get("category", categorie).strip()

print("\n========== ARTICLE GLX 12 ==========")
print("TITRE :", title)
print("CATEGORIE :", category)
print("\n", content)
print("===================================")

# ==========================================
# VERIFICATION DES DOUBLONS
# ==========================================

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

endpoint = f"{SUPABASE_URL}/rest/v1/{TABLE}"

check = requests.get(
    endpoint,
    headers=headers,
    params={
        "select": "Titre",
        "limit": "100"
    },
    timeout=30
)

if check.status_code != 200:
    raise SystemExit(
        "ERREUR lecture Supabase : " + check.text[:500]
    )

existing = check.json()

for item in existing:
    if (item.get("Titre") or "").strip().lower() == title.lower():
        raise SystemExit(
            "ARTICLE DEJA PRESENT : aucune insertion."
        )

# ==========================================
# VALIDATION HUMAINE
# ==========================================

if not PUBLISH_APPROVED:
    print("\nMODE BROUILLON")
    print("Article généré mais NON publié.")
    print("Vérifie son contenu avant toute publication.")
    raise SystemExit(0)

# ==========================================
# ENREGISTREMENT SUPABASE
# ==========================================

payload = {
    "Titre": title,
    "contenu": content,
    "catégorie": category,
    "image": IMAGE_URL
}

publication = requests.post(
    endpoint,
    headers=headers,
    json=payload,
    timeout=30
)

print("Supabase :", publication.status_code)
print(publication.text[:1000])

if publication.status_code not in (200, 201):
    raise SystemExit(
        "ERREUR PUBLICATION : " + publication.text[:500]
    )

print("\nGLX 12 : ARTICLE ENREGISTRE AVEC SUCCES !")
