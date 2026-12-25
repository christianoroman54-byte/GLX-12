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


Si c'est BON : va sur GitHub > Actions > Run workflow avec PUBLISH_APPROVED = true
Si c'est PAS BON : ne fais rien, il reste en brouillon.

GLX 12 Robot
"""
        msg.attach(MIMEText(corps, "plain", "utf-8"))
        serveur = smtplib.SMTP_SSL("smtp.gmail.com", 465)
        serveur.login(GMAIL_ADRESSE, GMAIL_APP_PASSWORD)
        serveur.send_message(msg)
        serveur.quit()
        print("Email de validation envoye a :", GMAIL_ADRESSE)
    except Exception as e:
        print("Erreur envoi Gmail :", e)

SUJETS = [("Actualites", "Le role des medias dans la societe congolaise")]
    ("Technologie", "La transformation numerique en Afrique"),
    ("Sport", "Le developpement du sport chez les jeunes africains"),
    ("Culture", "La richesse de la musique congolaise"),
    ("Economie", "L'entrepreneuriat et les petites entreprises au Congo"),
        ("Sante", "Prevention et education a la sante"),
