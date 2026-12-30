"""The only file that talks to Gemini.

Every reply is saved in llm_cache/. If the same question was asked before, the
saved reply is used, so results can be reproduced without a key or any cost.
"""
import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from common.pii import mask
from common.settings import ROOT, SETTINGS

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


@dataclass
class Reply:
    data: BaseModel | None      # the checked answer, or None if it was not valid
    error: str
    seconds: float
    cost_usd: float


def ask(job: str, instructions: str, message: str, answer_type: type[BaseModel], repeat: int = 0) -> Reply:
    """Ask Gemini one question. Use a different `repeat` number to ask it again."""
    job_settings = SETTINGS["gemini"][job]
    if job_settings.get("hide_personal_data", True):
        message = mask(message)
    request = {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": message}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseJsonSchema": answer_type.model_json_schema(),
            "thinkingConfig": {"thinkingLevel": job_settings["thinking"]},
        },
    }
    key = hashlib.sha256(json.dumps([job_settings, request, repeat], sort_keys=True).encode()).hexdigest()[:20]
    saved_file = ROOT / "llm_cache" / job / f"{key}.json"
    if not saved_file.exists():
        saved_file.parent.mkdir(parents=True, exist_ok=True)
        saved_file.write_text(json.dumps(send(job_settings["model"], request), indent=1))
    return check(json.loads(saved_file.read_text()), answer_type)


def send(model: str, request: dict) -> dict:
    """Call Gemini, waiting and trying again if it is busy or we hit a rate limit."""
    retry = SETTINGS["retry"]
    headers = {"x-goog-api-key": read_key(), "Content-Type": "application/json"}
    call = urllib.request.Request(URL.format(model=model), json.dumps(request).encode(), headers)
    for attempt in range(1, retry["attempts"] + 1):
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(call, timeout=retry["timeout_seconds"]) as response:
                body = json.load(response)
            break
        except urllib.error.HTTPError as error:
            can_retry = error.code == 429 or error.code >= 500
            if not can_retry or attempt == retry["attempts"]:
                raise RuntimeError(f"Gemini error {error.code}: {error.read().decode()[:500]}") from error
        except OSError:                                 # timeout or lost connection
            if attempt == retry["attempts"]:
                raise
        time.sleep(retry["wait_seconds"] * attempt)

    parts = body["candidates"][0].get("content", {}).get("parts", [])
    usage = body["usageMetadata"]
    return {
        "model": model,
        "text": "".join(part.get("text", "") for part in parts),
        "seconds": round(time.perf_counter() - started, 3),
        "input_tokens": usage["promptTokenCount"],
        "output_tokens": usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0),
    }


def check(saved: dict, answer_type: type[BaseModel]) -> Reply:
    """Never pass on a reply that does not have the shape we asked for."""
    price = SETTINGS["prices_usd_per_million"][saved["model"]]
    cost = (saved["input_tokens"] * price["input"] + saved["output_tokens"] * price["output"]) / 1_000_000
    try:
        data, error = answer_type.model_validate_json(saved["text"]), ""
    except ValidationError as problem:
        data, error = None, str(problem)
    return Reply(data, error, saved["seconds"], cost)


def read_key() -> str:
    env_file = ROOT / ".env"
    lines = env_file.read_text().splitlines() if env_file.exists() else []
    for line in lines:
        name, _, value = line.partition("=")
        if name.strip() == "GEMINI_API_KEY" and value.strip():
            return value.strip()
    raise RuntimeError("This question has no saved reply. Add GEMINI_API_KEY to .env to ask Gemini.")
