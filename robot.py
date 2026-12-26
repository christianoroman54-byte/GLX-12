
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

GEMINI_MODEL = os.environ.get(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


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
    "GMAIL_APP_PASSWORD",
    ""
)

TABLE = "Article"

IMAGE_URL = os.environ.get(
    "GLX_IMAGE_URL",
    "https://images.unsplash.com/photo-1504711434969-e33886168f5c"
)


# ==========================================
# VERIFICATION CONFIGURATION
# ==========================================

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")


# ==========================================
# SUJETS DES PUBLICATIONS GLX 12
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
# GENERATION DES ARTICLES AVEC GEMINI
# ==========================================

def generer_article(categorie, sujet):

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{GEMINI_MODEL}:generateContent"
    )

    prompt = f"""
Tu es un journaliste professionnel du média GLX 12.

Rédige un article journalistique détaillé,
sérieux, intéressant et professionnel.

CATEGORIE : {categorie}
SUJET : {sujet}

CONSIGNES :

1. Propose un titre accrocheur.
2. Fais une introduction intéressante.
3. Développe le sujet avec plusieurs paragraphes.
4. Donne des exemples concrets.
5. Explique les enjeux pour le Congo et l'Afrique.
6. Ajoute une conclusion pertinente.
7. Utilise un français professionnel.
8. Ne fabrique pas de statistiques.
9. Ne présente pas des hypothèses comme des faits.
10. Ne fabrique pas de citations.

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

    for tentative in range(1, 5):

        try:

            print(
                f"Gemini : tentative {tentative}/4"
            )

            reponse = requests.post(
                url,
                params={"key": GEMINI_API_KEY},
                json=donnees,
                timeout=120
            )

            if reponse.status_code in (
                429, 500, 502, 503, 504
            ):
                raise requests.exceptions.HTTPError(
                    f"Erreur temporaire Gemini : "
                    f"{reponse.status_code}"
                )

            reponse.raise_for_status()

            resultat = reponse.json()

            candidats = resultat.get("candidates", [])

            if not candidats:
                raise ValueError(
                    "Gemini n'a retourné aucun article."
                )

            texte = (
                candidats[0]["content"]["parts"][0]["text"]
            )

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
            IndexError
        ) as erreur:

            print("Erreur Gemini :", erreur)

            if tentative == 4:
                raise

            attente = (
                2 ** tentative + random.randint(0, 2)
            )

            print(
                f"Nouvel essai dans {attente} secondes."
            )

            time.sleep(attente)


# ==========================================
# PUBLICATION AUTOMATIQUE DANS SUPABASE
# ==========================================

def publier_supabase(titre, categorie, contenu):

    url = (
        f"{SUPABASE_URL}/rest/v1/"
        + quote(TABLE, safe="")
    )

    donnees = {
        "Titre": titre,
        "contenu": contenu,
        "categorie": categorie,
        "image": IMAGE_URL,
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
            f"Erreur Supabase : {reponse.status_code} "
            f"{reponse.text}"
        )

    resultat = reponse.json()

    if not resultat:
        raise RuntimeError(
            "Supabase n'a confirmé aucun article enregistré."
        )

    print("Article enregistré dans Supabase.")
    print("Statut : publie")

    return resultat


# ==========================================
# NOTIFICATION GMAIL
# ==========================================

def envoyer_notification(titre, categorie, contenu):

    if not GMAIL_APP_PASSWORD:
        print("Gmail non configuré : notification ignorée.")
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

Un nouvel article vient d'être publié automatiquement
sur GLX 12.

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

        print(
            "Notification Gmail non envoyée :",
            erreur
        )


# ==========================================
# EXECUTION PRINCIPALE
# ==========================================

def main():

    print("====================================")
    print("          GLX 12 ROBOT")
    print("====================================")

    print("MODE : PUBLICATION AUTOMATIQUE")

    categorie, sujet = random.choice(SUJETS)

    print("Categorie :", categorie)
    print("Sujet :", sujet)

    # ETAPE 1 : GENERATION GEMINI

    titre, contenu = generer_article(
        categorie,
        sujet
    )

    print("Article généré :", titre)

    # ETAPE 2 : PUBLICATION SUPABASE

    resultat = publier_supabase(
        titre,
        categorie,
        contenu
    )

    # ETAPE 3 : NOTIFICATION GMAIL

    envoyer_notification(
        titre,
        categorie,
        contenu
    )

    print("====================================")
    print("     PUBLICATION TERMINEE")
    print("====================================")


if __name__ == "__main__":

    main()
