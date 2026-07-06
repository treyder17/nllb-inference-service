# Linguabase NLLB Inference Service

Selbst gehosteter Übersetzungsdienst auf Basis von **NLLB-200** (Meta AI,
Open Source, Apache 2.0) — kein GPT/Claude/Gemini im Loop. Stellt einen
`POST /translate`-Endpunkt bereit, den `HttpNllbEngine` im Next.js-Projekt
über `INFERENCE_SERVICE_URL` anspricht.

## Lokal testen

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.5.1
pip install -r requirements.txt

cp .env.example .env
# INFERENCE_SERVICE_SECRET setzen (z. B. mit: openssl rand -hex 32)

uvicorn app.main:app --reload --port 8000
```

Der erste Start lädt das Modell von Hugging Face herunter (~2,4 GB für
`distilled-600M`) und dauert daher ein paar Minuten. Danach:

```bash
curl http://localhost:8000/translate \
  -H "Authorization: Bearer <dein-secret>" \
  -H "Content-Type: application/json" \
  -d '{"text":"Der Wirkstoff zeigt eine gute Verträglichkeit.","sourceLang":"de","targetLang":"en","domain":"medical"}'
```

## Deployment auf Railway

Railway passt gut, da ihr es schon aus euren anderen Projekten kennt und es
Dockerfiles direkt baut.

1. Neues Projekt auf [railway.app](https://railway.app) → **"Deploy from GitHub repo"**
   → dieses Verzeichnis als eigenes Repo pushen (oder als Ordner in einem
   Monorepo, dann bei Railway den **Root Directory** auf
   `nllb-inference-service` setzen).
2. Railway erkennt das `Dockerfile` automatisch und baut das Image. Der
   Build dauert beim ersten Mal länger (Modell wird während des Docker-Builds
   heruntergeladen und ins Image gebacken).
3. Unter **Variables**: `INFERENCE_SERVICE_SECRET` setzen (gleicher Wert wie
   später in Vercel). `NLLB_MODEL` nur setzen, falls ihr ein anderes
   Checkpoint wollt.
4. Unter **Settings → Networking**: **"Generate Domain"** klicken, damit der
   Dienst eine öffentliche URL bekommt (z. B.
   `https://nllb-inference-production.up.railway.app`).
5. **Wichtig: Ressourcen.** `distilled-600M` braucht ca. 2-3 GB RAM im
   Leerlauf plus Puffer für Inferenz — Railways kostenloser Trial-Tarif
   reicht dafür meist knapp nicht dauerhaft aus. Prüft unter **Settings →
   Resources**, ob genug RAM (mind. 4 GB empfohlen) zugewiesen ist; sonst
   crasht der Container beim Modell-Laden mit einem Out-of-Memory-Fehler.

## Verbindung zum Next.js-Projekt herstellen

In Vercel unter *Project Settings → Environment Variables* ergänzen:

```
INFERENCE_SERVICE_URL=https://<deine-railway-domain>
INFERENCE_SERVICE_SECRET=<gleicher-wert-wie-oben>
```

Danach neu deployen (z. B. leerer Commit). Sobald `INFERENCE_SERVICE_URL`
gesetzt ist, verwendet `src/lib/engine/index.ts` automatisch `HttpNllbEngine`
statt des Platzhalters — kein Code muss dafür angefasst werden.

## Grenzen dieses Setups

- **Latenz:** Erste Anfrage nach einem Cold Start (z. B. nach Inaktivität)
  dauert spürbar länger, da das Modell neu in den Speicher geladen wird.
- **Domain-Steuerung:** NLLB ist kein instruierbares Sprachmodell — es
  versteht keine Anweisungen wie "übersetze medizinisch". Die
  Fachbereichs-Anpassung läuft aktuell über eine einfache
  Terminologie-Ersetzung nach der Übersetzung (`app/glossary.py`), aktuell
  nur für DE→EN und drei Beispielbegriffe pro Bereich hinterlegt. Für
  produktionsreife Qualität müsstet ihr das zu einer echten Glossar-Tabelle
  pro Sprachpaar/Fachbereich ausbauen (ließe sich später auch aus einer
  Datenbank statt hartcodiert laden).
- **Qualität vs. Ressourcen:** `distilled-600M` ist die kleinste NLLB-Variante.
  Für bessere Übersetzungsqualität stehen `nllb-200-1.3B` und `-3.3B` bereit,
  brauchen aber deutlich mehr RAM/CPU-Zeit pro Anfrage.
