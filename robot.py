# -*- coding: utf-8 -*-
import os
import requests
import time
import random

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or ""
SUPABASE_URL = (os.environ.get("SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = (
    os.environ.get("SUPABASE_SECRET_KEY")
    or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_KEY")
    or ""
)

if not SUPABASE_URL or not SUPABASE_KEY:
    raise SystemExit("ERREUR: SUPABASE manquant")

sujets = [
    "le sport au Congo et en Afrique",
    "la technologie et les téléphones en Afrique",
    "la musique congolaise et africaine",
    "la cuisine congolaise et africaine",
    "les jeunes et les réseaux sociaux en Afrique",
    "l'économie et l'entrepreneuriat au Congo",
    "la santé et le bien-être au quotidien",
    "le football et la CAN",
]
sujet = random.choice(sujets)
print("Sujet choisi:", sujet)

title = ""
content = ""
models = ["gemini-2.5-flash", "gemini-3.8-flash", "gemini-2.0-flash-lite"]

for model in models:
    try:
        print(f"Essai modele: {model}")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        r = requests.post(url, json={
            "contents": [{"parts": [{"text": f"Écris un article de blog court, intéressant et original en français CORRECT, avec tous les accents (é, è, à, ç, ô). Sujet : {sujet}. TITRE sur la première ligne, puis le contenu. Français parfait, sans fautes."}]}]
        }, timeout=60)
        print(f"{model} status: {r.status_code}")
        if r.status_code == 200:
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            title = lines[0].replace("#", "").strip()[:200]
            content = "\n".join(lines[1:]).strip() or text
            break
        time.sleep(2)
    except Exception as e:
        print(f"Erreur {model}: {e}")
        continue

if not title or not content:
    print("Gemini indisponible, utilisation article de secours")
    secours = [
        ("Le sport change la vie des jeunes au Congo", "Le sport n'est pas seulement un jeu. Au Congo, il rassemble les quartiers, donne de la discipline aux jeunes et crée des opportunités. Que ce soit le football, le basket ou la boxe, le sport apprend à se dépasser et à travailler en équipe."),
        ("Pourquoi nos téléphones sont devenus indispensables", "Aujourd'hui, le téléphone sert à tout : appeler, apprendre, vendre, se divertir. En Afrique, il a changé la vie de millions de personnes. Il permet de suivre l'actualité, de monter un petit business et de rester connecté avec la famille."),
        ("La musique congolaise, une fierté qui voyage", "La rumba, le ndombolo, l'afrobeats... La musique congolaise fait danser le monde entier. Elle raconte nos histoires, nos joies et nos luttes. De Kinshasa à Brazzaville, les artistes portent haut la culture du pays."),
        ("La cuisine congolaise, un trésor à découvrir", "Saka-saka, poulet mayo, poisson braisé, fufu... La cuisine congolaise est riche et généreuse. Chaque plat raconte une histoire de famille et de partage. C'est une cuisine qui rassemble autour de la table."),
        ("Les réseaux sociaux, une chance pour les jeunes", "Les réseaux sociaux permettent aux jeunes de montrer leur talent, de vendre, d'apprendre et de se faire connaître. Bien utilisés, ils peuvent devenir un vrai outil de réussite et pas seulement un passe-temps."),
        ("Entreprendre au Congo, c'est possible", "De plus en plus de jeunes au Congo lancent leur petit business : vente en ligne, coiffure, photo, nourriture. Avec de la patience et du travail, une petite idée peut devenir une grande activité."),
    ]
    title, content = random.choice(secours)

print("Titre:", title)

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

payload = {
    "Titre": title,
    "contenu": content,
    "image": "https://images.unsplash.com/photo-1504711434969-e33886168f5c"
}

resp = requests.post(
    f"{SUPABASE_URL}/rest/v1/Article",
    headers=headers,
    json=payload,
    timeout=30
)

print("Supabase status:", resp.status_code)
print(resp.text[:1000])

if resp.status_code not in (200, 201):
    raise SystemExit(f"ERREUR Supabase: {resp.status_code}")

print("OK - Article publie !")
