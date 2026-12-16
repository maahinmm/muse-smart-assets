import os
import uuid
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from flask import Flask, render_template, request, jsonify
from google.cloud import storage
from google import genai

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

MODE = os.getenv("ENV_MODE", "local")
UPLOADS = Path("/app/uploads")
UPLOADS.mkdir(parents=True, exist_ok=True)

ALLOWED = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".pdf": "application/pdf",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav"
}

def db():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "postgres-db"),
        dbname=os.getenv("DB_NAME", "muse"),
        user=os.getenv("DB_USER", "muse"),
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row
    )

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/assets")
def assets():
    with db() as conn:
        rows = conn.execute("""
            SELECT id, filename, mime_type, status,
                   summary, tags, error
            FROM assets ORDER BY created_at DESC
        """).fetchall()
    return jsonify(rows)

@app.post("/upload")
def upload():
    file = request.files.get("file")

    if not file or not file.filename:
        return {"error": "Please select a file."}, 400

    ext = Path(file.filename).suffix.lower()

    if ext not in ALLOWED:
        return {"error": "Please upload an image, PDF or audio file."}, 400

    asset_id = str(uuid.uuid4())
    object_name = asset_id + ext

    with db() as conn:
        conn.execute("""
            INSERT INTO assets
            (id, filename, object_name, mime_type, status)
            VALUES (%s, %s, %s, %s, 'Pending')
        """, (asset_id, file.filename, object_name, ALLOWED[ext]))

    try:
        if MODE == "cloud":
            bucket = storage.Client().bucket(os.environ["BUCKET_NAME"])
            bucket.blob(object_name).upload_from_file(
                file.stream, content_type=ALLOWED[ext]
            )
        else:
            file.save(UPLOADS / object_name)
    except Exception:
        with db() as conn:
            conn.execute("""
                UPDATE assets SET status='Failed', error='Upload failed'
                WHERE id=%s
            """, (asset_id,))
        return {"error": "Upload failed. Please try again."}, 500

    return {"message": "Asset uploaded!", "id": asset_id}, 202

@app.post("/search")
def search():
    query = request.json.get("query", "").strip()

    with db() as conn:
        if MODE == "cloud" and query:
            client = genai.Client(
                vertexai=True,
                project=os.environ["GOOGLE_CLOUD_PROJECT"],
                location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
            )
            from google.genai import types
            result = client.models.embed_content(
                model=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
                contents=query,
                config=types.EmbedContentConfig(
                    output_dimensionality=768,
                    task_type="RETRIEVAL_QUERY"
                )
            )
            vector = str(result.embeddings[0].values)
            rows = conn.execute("""
                SELECT id, filename, mime_type, status, summary, tags
                FROM assets
                WHERE text_embedding IS NOT NULL
                ORDER BY text_embedding <=> %s::vector
                LIMIT 20
            """, (vector,)).fetchall()
        else:
            pattern = "%" + query + "%"
            rows = conn.execute("""
                SELECT id, filename, mime_type, status, summary, tags
                FROM assets
                WHERE filename ILIKE %s OR summary ILIKE %s
                OR tags::text ILIKE %s
            """, (pattern, pattern, pattern)).fetchall()

    return jsonify(rows)

@app.route("/collections", methods=["GET", "POST"])
def collections():
    with db() as conn:
        if request.method == "POST":
            name = request.json.get("name", "").strip()
            if not name:
                return {"error": "Enter a collection name."}, 400
            conn.execute("""
                INSERT INTO collections(name) VALUES (%s)
                ON CONFLICT DO NOTHING
            """, (name,))
        rows = conn.execute("""
            SELECT c.id, c.name,
            COALESCE(json_agg(a.filename)
            FILTER (WHERE a.id IS NOT NULL), '[]') AS assets
            FROM collections c
            LEFT JOIN collection_assets ca ON c.id=ca.collection_id
            LEFT JOIN assets a ON a.id=ca.asset_id
            GROUP BY c.id ORDER BY c.id
        """).fetchall()
    return jsonify(rows)

@app.post("/collections/add")
def add_to_collection():
    data = request.json
    with db() as conn:
        conn.execute("""
            INSERT INTO collection_assets(collection_id, asset_id)
            VALUES (%s, %s) ON CONFLICT DO NOTHING
        """, (data["collection_id"], data["asset_id"]))
    return {"message": "Added to moodboard!"}

@app.route("/brand-kit", methods=["GET", "POST"])
def brand_kit():
    with db() as conn:
        if request.method == "POST":
            data = request.json
            conn.execute("""
                INSERT INTO brand_kit(id, name, tone, audience, colors)
                VALUES (1, %s, %s, %s, %s)
                ON CONFLICT(id) DO UPDATE SET
                name=EXCLUDED.name, tone=EXCLUDED.tone,
                audience=EXCLUDED.audience, colors=EXCLUDED.colors
            """, tuple(data.get(k, "") for k in
                       ["name", "tone", "audience", "colors"]))

        row = conn.execute(
            "SELECT * FROM brand_kit WHERE id=1"
        ).fetchone()
    return jsonify(row or {})

@app.post("/captions")
def captions():
    data = request.json
    idea = data.get("idea", "")
    tone = data.get("tone", "casual")

    with db() as conn:
        brand = conn.execute(
            "SELECT * FROM brand_kit WHERE id=1"
        ).fetchone()

    if MODE == "local":
        return {
            "caption": f"A little inspiration for today: {idea}. #CreateWithMuse",
            "mode": "Local sample"
        }

    client = genai.Client(
        vertexai=True,
        project=os.environ["GOOGLE_CLOUD_PROJECT"],
        location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    )

    response = client.models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=f"""Write three short, creative social media captions.
        Content idea: {idea}
        Tone: {tone}
        Brand information: {brand}
        Include relevant hashtags. Avoid generic wording."""
    )
    return {"caption": response.text, "mode": "Vertex AI"}

@app.errorhandler(413)
def too_large(error):
    return {"error": "File is too large. Maximum size is 20 MB."}, 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
