# -*- coding: utf-8 -*-
import os
import json
import requests
import time
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# ==========================================
# GLX 12 - ROBOT JOURNALISTIQUE GEMINI + GMAIL
# ==========================================

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

PUBLISH_APPROVED = os.environ.get("PUBLISH_APPROVED", "false").lower() == "true"

# Gmail - pour la validation humaine
GMAIL_ADRESSE = os.environ.get("GMAIL_ADRESSE", "christianoroman54@gmail.com")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

TABLE = "Article"
IMAGE_URL = os.environ.get("GLX_IMAGE_URL", "https://images.unsplash.com/photo-1504711434969-e33886168f5c")
VIDEO_URL = os.environ.get("GLX_VIDEO_URL", "")

if not GEMINI_API_KEY:
    raise SystemExit("ERREUR : GEMINI_API_KEY manquante")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR : configuration Supabase manquante")

# ==========================================
# FON
