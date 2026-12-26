
# -*- coding: utf-8 -*-
import os
import json
import requests
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ==========================================
# CONFIGURATION GLX 12
# ==========================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")

SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

GMAIL_ADRESSE = os.environ.get(
    "GMAIL_ADRESSE", "christianoroman54@gmail.com"
)
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

PUBLISH_APPROVED = (
    os.environ.get("PUBLISH_APPROVED", "false").lower() == "true"
)

TABLE = "Article"

IMAGE_URL = os.environ.get(
    "GLX_IMAGE_URL",
    "https://images.unsplash.com/photo-1504711434969-e33886168f5c"
)

VIDEO_URL = os.environ.get("GLX_VIDEO_URL", "")

# ==========================================
# VERIFICATION DES CONFIGURATIONS
# ==========================================

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")

# ==========================================
# SUJETS DES PUBLICATIONS
# ==========================================

SUJETS = [
    ("Actualites", "Le role des medias dans la societe congolaise"),
    ("Technologie", "La transformation numerique en Afrique"),
    ("Sport", "Le developpement du sport chez les jeunes africains"),
    ("Culture", "La richesse de la musique congolaise"),
    ("Economie", "L'entrepreneuriat et les petites entreprises au Congo"),
    ("Sante", "Prevention et education a la sante"),
]

# ==========================================
# ENVOI EMAIL GMAIL
# ==========================================

def envoyer_email_validation(titre, categorie, contenu):

    if not GMAIL_APP_PASSWORD:
        print("ERREUR : GMAIL_APP_PASSWORD manquante")
        return False

    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_ADRESSE
        msg["To"] = GMAIL_ADRESSE
        msg["Subject"] = f"GLX 12 - ARTICLE A VALIDER : {titre}"

        corps = f"""
Bonjour Patron GLX 12,

Un nouvel article vient d'être généré.

TITRE : {titre}

CATEGORIE : {categorie}

CONTENU :
{contenu}

Pour approuver cet article, utilise le workflow GitHub
avec PUBLISH_APPROVED = true.

GLX 12 - Votre média d'information.
"""

        msg.attach(MIMEText(corps, "plain", "utf-8"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as serveur:
            serveur.login(GMAIL_ADRESSE, GMAIL_APP_PASSWORD)
            serveur.send_message(msg)

        print("Email de validation envoyé.")
        return True

    except Exception as erreur:
        print("Erreur Gmail :", erreur)
        return False

# ==========================================
# GENERATION GEMINI
# ==========================================

def generer_article(categorie, sujet):

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        "models/gemini-3.5-flash-lite:generateContent"
        f"?key={GEMINI_API_KEY}"
    )

    prompt = f"""
Tu es le journaliste professionnel du média GLX 12.

Rédige un article journalistique sérieux, détaillé et intéressant.

Catégorie : {categorie}
Sujet : {sujet}

Consignes :
- Propose un titre accrocheur.
- Rédige une introduction.
- Développe le sujet avec plusieurs paragraphes.
- Donne des exemples concrets.
- Ajoute une conclusion.
- N'invente pas de chiffres ni de faits.
- Utilise un français professionnel et naturel.

Réponds uniquement en JSON sous cette forme :
{{
    "titre": "Titre de l'article",
    "contenu": "Contenu complet de l'article"
}}
"""

    donnees = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "responseMimeType": "application/json"
        }
    }

    reponse = requests.post(
        url,
        json=donnees,
        timeout=120
    )

    reponse.raise_for_status()

    resultat = reponse.json()

    texte = resultat["candidates"][0]["content"]["parts"][0]["text"]

    article = json.loads(texte)

    titre = article["titre"]
    contenu = article["contenu"]

    if not titre or not contenu:
        raise ValueError("Article Gemini incomplet")

    return titre, contenu

# ==========================================
# ENREGISTREMENT SUPABASE
# ==========================================

def enregistrer_supabase(titre, categorie, contenu, statut):

    url = f"{SUPABASE_URL}/rest/v1/{TABLE}"

    donnees = {
        "titre": titre,
        "categorie": categorie,
        "contenu": contenu,
        "image": IMAGE_URL,
        "video": VIDEO_URL,
        "statut": statut
    }

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }

    reponse = requests.post(
        url,
        headers=headers,
        json=donnees,
        timeout=30
    )

    if not reponse.ok:
        raise RuntimeError(
            f"Erreur Supabase {reponse.status}: {reponse.text}"
        )

    print("Article enregistré dans Supabase :", statut)

    return reponse.json()

# ==========================================
# PUBLICATION ET VALIDATION
# ==========================================

def traiter_article(titre, categorie, contenu):

    if PUBLISH_APPROVED:
        statut = "publie"
    else:
        statut = "en_attente"

    enregistrer_supabase(
        titre,
        categorie,
        contenu,
        statut
    )

    if not PUBLISH_APPROVED:
        email_envoye = envoyer_email_validation(
            titre,
            categorie,
            contenu
        )

        if not email_envoye:
            print("Attention : article enregistré, mais email non envoyé.")

    else:
        print("Article marqué comme publié.")

# ==========================================
# EXECUTION PRINCIPALE
# ==========================================

def main():

    print("================================")
    print("       GLX 12 ROBOT")
    print("================================")

    if PUBLISH_APPROVED:
        print("MODE : VALIDATION / PUBLICATION")
    else:
        print("MODE : GENERATION ET VALIDATION")

    categorie, sujet = random.choice(SUJETS)

    print("Catégorie :", categorie)
    print("Sujet :", sujet)

    titre, contenu = generer_article(
        categorie,
        sujet
    )

    print("Article généré :", titre)

    traiter_article(
        titre,
        categorie,
        contenu
    )

    print("================================")
    print("       GLX 12 TERMINE")
    print("================================")


if __name__ == "__main__":
    main()
