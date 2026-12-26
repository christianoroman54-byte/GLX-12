
# -*- coding: utf-8 -*-
import os
import json
import time
import random
import requests
import smtplib

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from urllib.parse import quote

# ==========================================
# CONFIGURATION GLX 12
# ==========================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

GEMINI_MODEL = "gemini-3.5-flash-lite"

SUPABASE_URL = (
    os.environ.get("SUPABASE_URL") or ""
).rstrip("/")

SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

GMAIL_ADRESSE = os.environ.get(
    "GMAIL_ADRESSE",
    "christianoroman54@gmail.com"
)

GMAIL_APP_PASSWORD = os.environ.get(
    "GMAIL_APP_PASSWORD", ""
)

TABLE = "Article"

IMAGE_URL = os.environ.get(
    "GLX_IMAGE_URL",
    "https://images.unsplash.com/photo-1504711434969-e33886168f5c"
)

VIDEO_URL = os.environ.get("GLX_VIDEO_URL", "")

# ==========================================
# VERIFICATION
# ==========================================

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")

# ==========================================
# SUJETS GLX 12
# ==========================================

SUJETS = [
    ("Actualites", "Le role des medias dans la societe congolaise"),
    ("Technologie", "La transformation numerique en Afrique"),
    ("Sport", "Le developpement du sport chez les jeunes africains"),
    ("Culture", "La richesse de la musique congolaise"),
    ("Economie", "L'entrepreneuriat et les petites entreprises au Congo"),
    ("Sante", "Prevention et education a la sante"),
    ("Societe", "Les defis de la jeunesse congolaise"),
    ("Education", "L'importance de l'education en Afrique"),
    ("Environnement", "La protection de l'environnement au Congo"),
    ("Afrique", "Les opportunites de developpement en Afrique"),
]

# ==========================================
# GENERATION GEMINI AVEC NOUVELLES TENTATIVES
# ==========================================

def generer_article(categorie, sujet):

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/"
        + GEMINI_MODEL
        + ":generateContent"
    )

    prompt = f"""
Tu es un journaliste professionnel du média GLX 12.

MISSION :
Rédiger un article journalistique de qualité.

CATEGORIE : {categorie}
SUJET : {sujet}

CONSIGNES :
- Créer un titre professionnel et accrocheur.
- Rédiger une introduction intéressante.
- Développer le sujet avec des paragraphes détaillés.
- Donner des exemples concrets.
- Expliquer les enjeux pour le Congo et l'Afrique.
- Ajouter une conclusion pertinente.
- Utiliser un français correct et professionnel.
- Ne jamais inventer de statistiques ou de citations.
- Signaler clairement les informations qui nécessitent une vérification.
- Ne pas présenter une hypothèse comme un fait.

Réponds uniquement en JSON :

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

    headers = {
        "Content-Type": "application/json"
    }

    for tentative in range(1, 5):

        try:
            print(
                f"Gemini : tentative {tentative}/4"
            )

            reponse = requests.post(
                url,
                headers=headers,
                params={"key": GEMINI_API_KEY},
                json=donnees,
                timeout=120
            )

            if reponse.status_code in (429, 500, 502, 503, 504):
                raise requests.exceptions.HTTPError(
                    f"Erreur temporaire Gemini : {reponse.status_code}"
                )

            reponse.raise_for_status()

            resultat = reponse.json()

            candidats = resultat.get("candidates", [])

            if not candidats:
                raise ValueError(
                    "Gemini n'a retourné aucun article."
                )

            texte = candidats[0]["content"]["parts"][0]["text"]

            article = json.loads(texte)

            titre = article.get("titre", "").strip()
            contenu = article.get("contenu", "").strip()

            if not titre or not contenu:
                raise ValueError("Article incomplet.")

            return titre, contenu

        except (
            requests.exceptions.RequestException,
            ValueError,
            KeyError,
            IndexError,
            json.JSONDecodeError
        ) as erreur:

            print("Erreur Gemini :", erreur)

            if tentative == 4:
                raise SystemExit(
                    "Impossible de générer l'article après 4 tentatives."
                )

            attente = 2 ** tentative + random.randint(0, 2)

            print(
                f"Nouvelle tentative dans {attente} secondes..."
            )

            time.sleep(attente)

# ==========================================
# ENREGISTREMENT ET PUBLICATION SUPABASE
# ==========================================

def publier_supabase(titre, categorie, contenu):

    url = (
        f"{SUPABASE_URL}/rest/v1/"
        + quote(TABLE, safe="")
    )

    donnees = {
        "titre": titre,
        "categorie": categorie,
        "contenu": contenu,
        "image": IMAGE_URL,
        "video": VIDEO_URL,
        "statut": "publie"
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
            "Erreur Supabase : "
            + str(reponse.status_code)
            + " "
            + reponse.text
        )

    print("Article enregistre dans Supabase.")
    print("Statut : publie")

    return reponse.json()

# ==========================================
# NOTIFICATION GMAIL FACULTATIVE
# ==========================================

def envoyer_notification(titre, categorie, contenu):

    if not GMAIL_APP_PASSWORD:
        print("Notification Gmail désactivée.")
        return

    try:

        message = MIMEMultipart()

        message["From"] = GMAIL_ADRESSE
        message["To"] = GMAIL_ADRESSE
        message["Subject"] = (
            f"GLX 12 - Nouvel article publié : {titre}"
        )

        corps = f"""
Bonjour,

GLX 12 vient de publier automatiquement un nouvel article.

TITRE : {titre}

CATEGORIE : {categorie}

CONTENU :
{contenu}

Consulte ton site GLX 12 pour retrouver la publication.

GLX 12 - Média d'information.
"""

        message.attach(
            MIMEText(corps, "plain", "utf-8")
        )

        with smtplib.SMTP_SSL(
            "smtp.gmail.com",
            465,
            timeout=30
        ) as serveur:

            serveur.login(
                GMAIL_ADRESSE,
                GMAIL_APP_PASSWORD
            )

            serveur.send_message(message)

        print("Notification Gmail envoyée.")

    except Exception as erreur:

        print("Notification Gmail non envoyée :", erreur)

# ==========================================
# EXECUTION PRINCIPALE
# ==========================================

def main():

    print("================================")
    print("       GLX 12 ROBOT")
    print("================================")

    print("MODE : PUBLICATION AUTOMATIQUE")

    categorie, sujet = random.choice(SUJETS)

    print("Categorie :", categorie)
    print("Sujet :", sujet)

    # 1. Génération de l'article

    titre, contenu = generer_article(
        categorie,
        sujet
    )

    print("Article généré :", titre)

    # 2. Publication dans Supabase

    resultat = publier_supabase(
        titre,
        categorie,
        contenu
    )

    if not resultat:
        raise SystemExit(
            "ERREUR : Supabase n'a confirmé aucun enregistrement."
        )

    # 3. Notification Gmail facultative

    envoyer_notification(
        titre,
        categorie,
        contenu
    )

    print("================================")
    print(" GLX 12 : PUBLICATION TERMINEE")
    print("================================")


if __name__ == "__main__":
    main()
