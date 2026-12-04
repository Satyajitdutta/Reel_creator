"""
vision.py — Parallel Gemini Vision analysis of every uploaded media file.
Analyzes 5 files simultaneously for fast processing of large libraries.
"""
import os
import base64
import mimetypes
import logging
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from google import genai
from google.genai import types

log = logging.getLogger(__name__)


def _encode_file(path: str) -> tuple[str, str]:
    mime, _ = mimetypes.guess_type(path)
    if not mime:
        ext = os.path.splitext(path)[1].lower()
        mime = "video/mp4" if ext in {".mp4", ".mov", ".avi"} else "image/jpeg"
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode(), mime


def analyze_media(file_paths: list[str], api_key: str, model: str) -> list[dict]:
    client = genai.Client(api_key=api_key)
    results = []

    def analyze_one(path):
        try:
            data, mime = _encode_file(path)
            fname = os.path.basename(path)
            ftype = "video" if mime.startswith("video") else "image"

            prompt = f"""
Analyze this {ftype} for a professional short-form social media editor.
Respond ONLY with JSON (no markdown):
{{
  "description": "one detailed sentence describing exactly what is happening",
  "subject":      "the primary person, product, place, object or idea shown",
  "visible_text": "important text visible in the frame, otherwise null",
  "mood":        "professional | educational | funny | calm | energetic | dramatic | inspiring",
  "actions":     ["list", "of", "key", "actions"],
  "best_for":    "hook | middle | payoff | outro | any",
  "quality":     "high | medium | low",
  "duration_estimate": {{"seconds": 0}}
}}
"""
            last_err = None
            for attempt in range(2):
                try:
                    response = client.models.generate_content(
                        model=model,
                        contents=[
                            types.Part.from_bytes(data=base64.b64decode(data), mime_type=mime),
                            types.Part.from_text(text=prompt),
                        ],
                    )
                    break
                except Exception as e:
                    last_err = e
                    wait = 2 * (attempt + 1)
                    log.warning(f"  Vision retry {attempt+1}: {e} — waiting {wait}s")
                    if attempt == 0:
                        time.sleep(wait)
            else:
                raise last_err

            text = response.text.strip()
            text = re.sub(r"```json|```", "", text).strip()
            info = json.loads(text)
            info["path"]     = path
            info["filename"] = fname
            info["type"]     = ftype
            log.info(f"  Analyzed: {fname} — {info.get('mood')} {info.get('subject')}")
            return info

        except Exception as e:
            log.warning(f"  Vision failed for {os.path.basename(path)}: {e}")
            return {
                "path": path,
                "filename": os.path.basename(path),
                "type": "image" if not path.lower().endswith((".mp4", ".mov")) else "video",
                "description": "A short-form media asset",
                "subject": "unknown",
                "mood": "professional",
                "actions": [],
                "best_for": "any",
                "quality": "medium",
                "duration_estimate": {"seconds": 0},
            }

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(analyze_one, path): path for path in file_paths}
        for future in as_completed(futures):
            results.append(future.result())
            log.info(f"  Progress: {len(results)}/{len(file_paths)} analyzed")

    return results
