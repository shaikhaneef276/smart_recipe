"""
seed_db.py — Upload recipes from data/recipes.json to Supabase.

Run once:
    python seed_db.py

It uses the Supabase REST API via httpx — no heavy SDK needed.
"""

import json
import os
import httpx

# ── Supabase config ──────────────────────────────────────────
SUPABASE_URL = "https://gdndosgloomigxtjeovl.supabase.co"
SUPABASE_KEY = "sb_publishable_b9PN-e_fE9kY4VhBZsb9cg_Pw5E5YvX"

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "recipes.json")
TABLE     = "recipes"

HEADERS = {
    "apikey":        SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type":  "application/json",
    "Prefer":        "return=minimal",
}


def load_recipes() -> list[dict]:
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def clear_existing(client: httpx.Client) -> None:
    """Delete all rows so we don't duplicate on re-runs."""
    url = f"{SUPABASE_URL}/rest/v1/{TABLE}?id=gte.0"
    headers = {**HEADERS, "Prefer": "return=minimal"}
    resp = client.delete(url, headers=headers)
    if resp.status_code in (200, 204):
        print("  ✓ Cleared existing rows.")
    else:
        print(f"  ⚠ Could not clear rows: {resp.status_code} — {resp.text}")


def insert_recipes(client: httpx.Client, recipes: list[dict]) -> None:
    url = f"{SUPABASE_URL}/rest/v1/{TABLE}"
    # Send all recipes in one bulk insert
    payload = [
        {
            "name":        r["name"],
            "ingredients": r["ingredients"],
            "steps":       r["steps"],
        }
        for r in recipes
    ]
    resp = client.post(url, headers=HEADERS, json=payload)
    if resp.status_code in (200, 201):
        print(f"  ✓ Inserted {len(payload)} recipes successfully.")
    else:
        print(f"  ✗ Insert failed: {resp.status_code}")
        print(f"    {resp.text}")


def main() -> None:
    print("─" * 50)
    print("  Smart Leftover Recipe Suggestor — DB Seeder")
    print("─" * 50)

    recipes = load_recipes()
    print(f"  Loaded {len(recipes)} recipes from recipes.json")

    with httpx.Client(timeout=30) as client:
        clear_existing(client)
        insert_recipes(client, recipes)

    print("─" * 50)
    print("  Done! Your Supabase table is ready.")
    print("─" * 50)


if __name__ == "__main__":
    main()
