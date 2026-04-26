"""
setup_and_seed.py
═══════════════════════════════════════════════════════════════════
One-shot script that:
  1. Checks if the Supabase `recipes` table exists by doing a test query
  2. Seeds all recipes from data/recipes.json into Supabase

NOTE: Table creation requires the SQL Editor in the Supabase Dashboard
(free tier does not allow DDL via the anon key).
Run this AFTER you have created the table using supabase_setup.sql.
═══════════════════════════════════════════════════════════════════
Run:
    python setup_and_seed.py
"""

import json
import os
import sys
import httpx

# ── Config ────────────────────────────────────────────────────────────────────
SUPABASE_URL = "https://gdndosgloomigxtjeovl.supabase.co"
SUPABASE_KEY = "sb_publishable_b9PN-e_fE9kY4VhBZsb9cg_Pw5E5YvX"
TABLE        = "recipes"
DATA_PATH    = os.path.join(os.path.dirname(__file__), "data", "recipes.json")

HEADERS = {
    "apikey":        SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type":  "application/json",
}

BANNER = "─" * 55


def check_connection(client: httpx.Client) -> bool:
    """Probe the table; return True if reachable."""
    url  = f"{SUPABASE_URL}/rest/v1/{TABLE}?select=id&limit=1"
    resp = client.get(url, headers=HEADERS)
    if resp.status_code == 200:
        print("  ✓ Connected to Supabase table 'recipes'.")
        return True
    elif resp.status_code == 404:
        print("  ✗ Table 'recipes' not found.")
        print("    → Please run supabase_setup.sql in the Supabase SQL editor first.")
        return False
    else:
        print(f"  ✗ Unexpected response: {resp.status_code}")
        print(f"    {resp.text[:400]}")
        return False


def count_existing(client: httpx.Client) -> int:
    url  = f"{SUPABASE_URL}/rest/v1/{TABLE}?select=id"
    resp = client.get(url, headers={**HEADERS, "Prefer": "count=exact"})
    count_header = resp.headers.get("content-range", "")
    # content-range: 0-24/25  → total is after the slash
    try:
        return int(count_header.split("/")[1])
    except (IndexError, ValueError):
        return len(resp.json()) if resp.status_code == 200 else 0


def clear_table(client: httpx.Client) -> None:
    """Delete every row so re-runs don't produce duplicates."""
    url  = f"{SUPABASE_URL}/rest/v1/{TABLE}?id=gte.0"
    resp = client.delete(url, headers={**HEADERS, "Prefer": "return=minimal"})
    if resp.status_code in (200, 204):
        print("  ✓ Cleared existing rows.")
    else:
        print(f"  ⚠ Could not clear rows ({resp.status_code}): {resp.text[:200]}")


def insert_recipes(client: httpx.Client, recipes: list[dict]) -> bool:
    url = f"{SUPABASE_URL}/rest/v1/{TABLE}"
    payload = [
        {
            "name":        r["name"],
            "ingredients": r["ingredients"],  # stored as JSONB array
            "steps":       r["steps"],
        }
        for r in recipes
    ]
    resp = client.post(url, headers={**HEADERS, "Prefer": "return=minimal"}, json=payload)
    if resp.status_code in (200, 201):
        print(f"  ✓ Inserted {len(payload)} recipes into Supabase.")
        return True
    else:
        print(f"  ✗ Insert failed ({resp.status_code}): {resp.text[:400]}")
        return False


def verify(client: httpx.Client) -> None:
    total = count_existing(client)
    print(f"  ✓ Verification: {total} rows now in 'recipes' table.")


def main() -> None:
    print(BANNER)
    print("  Smart Leftover Recipe Suggestor — Supabase Seeder")
    print(BANNER)

    # Load local JSON
    if not os.path.exists(DATA_PATH):
        print(f"  ✗ recipes.json not found at: {DATA_PATH}")
        sys.exit(1)

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        recipes = json.load(f)
    print(f"  Loaded {len(recipes)} recipes from recipes.json")

    with httpx.Client(timeout=20) as client:
        if not check_connection(client):
            sys.exit(1)

        existing = count_existing(client)
        if existing > 0:
            print(f"  Found {existing} existing row(s) — clearing before re-seed...")
            clear_table(client)

        success = insert_recipes(client, recipes)
        if success:
            verify(client)

    print(BANNER)
    print("  All done! Your Supabase 'recipes' table is ready." if success
          else "  Seeding failed. Check errors above.")
    print(BANNER)


if __name__ == "__main__":
    main()
