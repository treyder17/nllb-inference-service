import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
import torch

from app.langs import to_nllb_code, normalize_detected
from app.glossary import apply_glossary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nllb-service")

MODEL_NAME = os.environ.get("NLLB_MODEL", "facebook/nllb-200-distilled-600M")
# Shared secret expected in the Authorization header, matched against
# INFERENCE_SERVICE_SECRET on the Next.js side. Leave unset to disable auth
# (not recommended once this service is publicly reachable).
SERVICE_SECRET = os.environ.get("INFERENCE_SERVICE_SECRET")

MAX_INPUT_LENGTH = 512  # tokens; keeps latency/memory predictable on small hosts

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Loading model {MODEL_NAME} ...")
    state["tokenizer"] = AutoTokenizer.from_pretrained(MODEL_NAME)
    state["model"] = AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME)
    state["model"].eval()
    logger.info("Model loaded.")
    yield
    state.clear()


app = FastAPI(title="Linguabase NLLB Inference Service", lifespan=lifespan)


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    sourceLang: str
    targetLang: str
    domain: str = "general"


class TranslateResponse(BaseModel):
    translatedText: str
    detectedSourceLang: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "loaded": "model" in state}


@app.post("/translate", response_model=TranslateResponse)
def translate(req: TranslateRequest, authorization: str | None = Header(default=None)):
    if SERVICE_SECRET:
        expected = f"Bearer {SERVICE_SECRET}"
        if authorization != expected:
            raise HTTPException(status_code=401, detail="Invalid or missing service credentials.")

    detected_source_lang = None
    source_lang = req.sourceLang

    if source_lang == "auto":
        source_lang, detected_source_lang = _detect_language(req.text)

    try:
        src_code = to_nllb_code(source_lang)
        tgt_code = to_nllb_code(req.targetLang)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    translated = _run_translation(req.text, src_code, tgt_code)
    translated = apply_glossary(req.text, translated, req.domain, source_lang, req.targetLang)

    return TranslateResponse(translatedText=translated, detectedSourceLang=detected_source_lang)


def _detect_language(text: str) -> tuple[str, str]:
    from langdetect import detect, LangDetectException

    try:
        raw = detect(text)
    except LangDetectException:
        raw = "en"
    normalized = normalize_detected(raw)
    return normalized, normalized


def _run_translation(text: str, src_code: str, tgt_code: str) -> str:
    tokenizer = state["tokenizer"]
    model = state["model"]

    tokenizer.src_lang = src_code
    inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=MAX_INPUT_LENGTH)

    forced_bos_token_id = tokenizer.convert_tokens_to_ids(tgt_code)

    with torch.no_grad():
        generated = model.generate(
            **inputs,
            forced_bos_token_id=forced_bos_token_id,
            max_length=MAX_INPUT_LENGTH,
            num_beams=4,
        )

    return tokenizer.batch_decode(generated, skip_special_tokens=True)[0]
