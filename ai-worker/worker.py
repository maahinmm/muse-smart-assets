import os
import json
import time
import base64
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from flask import Flask, request
from google import genai
from google.genai import types

app = Flask(__name__)
MODE = os.getenv("ENV_MODE", "local")

def db():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "postgres-db"),
        dbname=os.getenv("DB_NAME", "muse"),
        user=os.getenv("DB_USER", "muse"),
        password=os.environ["DB_PASSWORD"],
        row_factory=dict_row
    )

def process_asset(object_name):
    with db() as conn:
        asset = conn.execute("""
            UPDATE assets SET status='Processing'
            WHERE object_name=%s AND status='Pending'
            RETURNING *
        """, (object_name,)).fetchone()

    if not asset:
        return

    try:
        embedding = None
        media_embedding = None

        if MODE == "local":
            time.sleep(2)
            result = {
                "summary": "Local processing test: " + asset["filename"],
                "tags": ["local-test", asset["mime_type"].split("/")[0]]
            }
        else:
            client = genai.Client(
                vertexai=True,
                project=os.environ["GOOGLE_CLOUD_PROJECT"],
                location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
            )

            uri = f"gs://{os.environ['BUCKET_NAME']}/{object_name}"

            prompt = """
            Analyze this creative media asset.
            For images, describe the visual content, mood and colors.
            For PDFs, summarize the document and key points.
            For audio, provide a transcription and summary.
            Return JSON with summary, tags and relevant details.
            Tags must be a list of strings.
            """

            for attempt in range(3):
                try:
                    response = client.models.generate_content(
                        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                        contents=[
                            types.Part.from_uri(
                                file_uri=uri,
                                mime_type=asset["mime_type"]
                            ),
                            prompt
                        ],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json"
                        )
                    )
                    result = json.loads(response.text)
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(2 ** attempt)

            summary = str(result.get("summary", ""))
            response = client.models.embed_content(
                model=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
                contents=summary + " " + str(result.get("tags", [])),
                config=types.EmbedContentConfig(
                    output_dimensionality=768,
                    task_type="RETRIEVAL_DOCUMENT"
                )
            )
            embedding = str(response.embeddings[0].values)

            if asset["mime_type"] in (
                "image/jpeg", "image/png", "image/webp"
            ):
                try:
                    media_response = client.models.embed_content(
                        model="gemini-embedding-2",
                        contents=[
                            types.Content(parts=[
                                types.Part.from_uri(
                                    file_uri=uri,
                                    mime_type=asset["mime_type"]
                                )
                            ])
                        ],
                        config=types.EmbedContentConfig(
                            output_dimensionality=1408
                        )
                    )
                    values = media_response.embeddings[0].values
                    if len(values) != 1408:
                        raise ValueError("Unexpected embedding dimensions")
                    media_embedding = str(values)
                    print("Media embedding generated:", len(values), flush=True)
                except Exception as error:
                    print("Media embedding failed:", error, flush=True)

        with db() as conn:
            conn.execute("""
                UPDATE assets SET status='Completed',
                summary=%s, tags=%s, analysis=%s,
                text_embedding=%s::vector,
                multimodal_embedding=%s::vector, error=NULL
                WHERE id=%s
            """, (
                str(result.get("summary", "")),
                Jsonb(result.get("tags", [])),
                Jsonb(result),
                embedding,
                media_embedding,
                asset["id"]
            ))

    except Exception as error:
        print("Processing failed:", error, flush=True)
        with db() as conn:
            conn.execute("""
                UPDATE assets SET status='Failed', error=%s
                WHERE id=%s
            """, ("AI processing failed. Check worker logs.", asset["id"]))

@app.post("/process")
def process():
    envelope = request.get_json(silent=True) or {}
    message = envelope.get("message", {})

    try:
        payload = json.loads(
            base64.b64decode(message["data"]).decode()
        )
        object_name = payload["name"]
    except (KeyError, ValueError):
        return {"error": "Invalid event"}, 400

    process_asset(object_name)
    return "", 204

@app.get("/health")
def health():
    return {"status": "ok"}

def local_worker():
    while True:
        try:
            with db() as conn:
                rows = conn.execute("""
                    SELECT object_name FROM assets
                    WHERE status='Pending'
                """).fetchall()

            for row in rows:
                if Path("/app/uploads", row["object_name"]).exists():
                    process_asset(row["object_name"])
        except Exception as error:
            print(error, flush=True)

        time.sleep(2)

if __name__ == "__main__":
    if MODE == "local":
        local_worker()
    else:
        app.run(host="0.0.0.0", port=8080)
