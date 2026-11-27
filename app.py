from pathlib import Path
from functools import lru_cache
from flask import Flask, jsonify, request
from aruuz.rhyme.kafiya_dict import KafiyaDict

app = Flask(__name__)
app.json.ensure_ascii = False
DATA = Path(__file__).resolve().parent / "aruuz" / "database"

@lru_cache(maxsize=1)
def engine():
    return KafiyaDict.load(
        DATA / "kafiya_index.pkl",
        metadata_path=DATA / "word_metadata.json",
        vazn_metadata_path=DATA / "word_vazn_metadata.json",
    )

@app.get("/")
@app.get("/health")
def health():
    return jsonify(name="Arooz-e-Abaid API", status="ok")

@app.get("/api/qafiya")
def qafiya():
    word = request.args.get("word", "").strip()
    if not word or len(word) > 80:
        return jsonify(error="Enter a word of 1 to 80 characters"), 400
    try:
        page = int(request.args.get("page", "1"))
        if not 1 <= page <= 1000:
            raise ValueError()
    except ValueError:
        return jsonify(error="Invalid page"), 400
    result = engine().lookup(word, max_per_bucket=50,
        page_by_bucket={k: page for k in ("exact", "close", "open")})
    return jsonify(result.to_dict())

@app.get("/api/taqti")
def taqti():
    text = request.args.get("text", "").strip()

    if not text or len(text) > 1000:
        return jsonify(error="Invalid poetry text"), 400

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    if len(lines) > 10:
        return jsonify(error="Maximum 10 lines"), 400

    try:
        from aruuz.scansion import Scansion
        from aruuz.models import Lines

        scanner = Scansion()

        for line in lines:
            scanner.add_line(Lines(line))

        result = scanner.get_scansion()
        return jsonify(result)

    except Exception:
        app.logger.exception("Scansion failed")
        return jsonify(error="Scansion failed"), 500
        
