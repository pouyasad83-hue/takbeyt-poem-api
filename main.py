import json
import os
import urllib.request
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="TakBeyt Poem API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).parent


def read_json(filename):
    path = BASE_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=500, detail=f"{filename} not found")
    with path.open(encoding="utf-8") as file:
        return json.load(file)


@app.get("/")
def home():
    return {"message": "TakBeyt Poem API is running"}


@app.get("/poets")
def poets():
    return read_json("persian_poets_map.json")


@app.get("/poem/{index}")
def poem(index: int):
    poets_list = read_json("persian_poets_map.json")

    if index < 0 or index >= len(poets_list):
        raise HTTPException(status_code=404, detail="Poet not found")

    poet = poets_list[index]
    poet_id = poet.get("ganjoor_id")

    if poet_id:
        url = (
            "https://api.ganjoor.net/api/ganjoor/poem/random"
            f"?poetId={poet_id}"
        )
        with urllib.request.urlopen(url, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))

        return {
            "poet": poet["name"],
            "title": result.get("fullTitle") or poet["name"],
            "text": result.get("plainText") or "",
        }

    report = read_json("poets_api_report.json")
    entry = next(
        (item for item in report if item.get("name") == poet["name"]),
        None,
    )

    if not entry:
        raise HTTPException(
            status_code=404,
            detail="No verified source for this poet",
        )

    from urllib.parse import urlencode

    params = urlencode({
        "poet": entry["api_poet"],
        "random": "true",
        "limit": 1,
    })

    url = "https://pq.arsamadineh.ir/api/quotes/shereno?" + params

    with urllib.request.urlopen(url, timeout=25) as response:
        result = json.loads(response.read().decode("utf-8"))

    items = result.get("data", [])

    if not result.get("success") or not items:
        raise HTTPException(status_code=502, detail="Poem unavailable")

    item = items[0]

    if item.get("poet") != entry["api_poet"]:
        raise HTTPException(status_code=502, detail="Poet mismatch")

    return {
        "poet": poet["name"],
        "title": item.get("title") or poet["name"],
        "text": item.get("text_persian") or "",
    }
