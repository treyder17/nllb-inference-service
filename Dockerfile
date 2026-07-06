FROM python:3.11-slim

WORKDIR /srv

# System deps needed to build sentencepiece / torch wheels on some platforms
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# CPU-only torch wheel keeps the image small; drop --index-url to use a
# GPU build if your host provides one.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.5.1 \
    && pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Pre-download the model at build time so the first request isn't slow and
# cold starts don't time out on platforms with strict request timeouts.
ARG NLLB_MODEL=facebook/nllb-200-distilled-600M
ENV NLLB_MODEL=${NLLB_MODEL}
RUN python -c "from transformers import AutoModelForSeq2SeqLM, AutoTokenizer; \
    AutoTokenizer.from_pretrained('${NLLB_MODEL}'); \
    AutoModelForSeq2SeqLM.from_pretrained('${NLLB_MODEL}')"

ENV PORT=8000
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
