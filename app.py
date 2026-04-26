"""
app.py — Smart Leftover Recipe Suggestor
Backend: Flask + Supabase (via REST API / httpx)
"""

import httpx
from flask import Flask, render_template, request

app = Flask(__name__)

# ── Supabase config ──────────────────────────────────────────────────────────
SUPABASE_URL = "https://gdndosgloomigxtjeovl.supabase.co"
SUPABASE_KEY = "sb_publishable_b9PN-e_fE9kY4VhBZsb9cg_Pw5E5YvX"

_SUPABASE_HEADERS = {
    "apikey":        SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type":  "application/json",
}

# ── Plural → singular normalisation map ─────────────────────────────────────
PLURAL_MAP = {
    "tomatoes":    "tomato",
    "potatoes":    "potato",
    "bananas":     "banana",
    "onions":      "onion",
    "carrots":     "carrot",
    "eggs":        "egg",
    "lemons":      "lemon",
    "limes":       "lime",
    "mushrooms":   "mushroom",
    "shrimps":     "shrimp",
    "chickpeas":   "chickpea",
    "lentils":     "lentil",
    "olives":      "olive",
    "tortillas":   "tortilla",
    "avocados":    "avocado",
    "garlic cloves": "garlic",
    "peppers":     "pepper",
    "beans":       "bean",
}


# ── Helpers ──────────────────────────────────────────────────────────────────

def normalize(word: str) -> str:
    """Lowercase, strip whitespace, and map common plurals to singular."""
    word = word.strip().lower()
    return PLURAL_MAP.get(word, word)


def parse_user_ingredients(raw: str) -> set[str]:
    """Parse the comma-separated ingredient string submitted by the user."""
    parts = raw.split(",")
    return {normalize(p) for p in parts if p.strip()}


def fetch_recipes_from_supabase() -> list[dict]:
    """
    Fetch all rows from the Supabase `recipes` table.
    Returns a list of dicts: [{name, ingredients, steps}, ...]
    Raises RuntimeError on network / API failure.
    """
    url = f"{SUPABASE_URL}/rest/v1/recipes?select=name,ingredients,steps&order=name.asc"
    try:
        resp = httpx.get(url, headers=_SUPABASE_HEADERS, timeout=10)
    except httpx.RequestError as exc:
        raise RuntimeError(f"Network error fetching recipes: {exc}") from exc

    if resp.status_code != 200:
        raise RuntimeError(
            f"Supabase returned {resp.status_code}: {resp.text[:300]}"
        )

    return resp.json()  # list of recipe dicts


def match_recipes(user_ingredients: set[str], recipes: list[dict]) -> list[dict]:
    """
    Score every recipe and return those with match ≥ 40%, sorted descending.

    score = matched_ingredients / total_recipe_ingredients
    """
    results = []
    for recipe in recipes:
        # ingredients stored as JSON array in Supabase
        raw_ings = recipe.get("ingredients") or []
        recipe_ingredients = {normalize(i) for i in raw_ings}

        total = len(recipe_ingredients)
        if total == 0:
            continue

        matched = user_ingredients & recipe_ingredients
        score   = len(matched) / total

        if score >= 0.40:
            missing = sorted(recipe_ingredients - user_ingredients)
            results.append(
                {
                    "name":        recipe["name"],
                    "ingredients": raw_ings,
                    "steps":       recipe.get("steps") or [],
                    "score":       round(score * 100, 1),
                    "matched":     sorted(matched),
                    "missing":     missing,
                }
            )

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/suggest", methods=["POST"])
def suggest():
    raw_input = request.form.get("ingredients", "")

    if not raw_input.strip():
        return render_template("index.html", error="Please enter at least one ingredient.")

    user_ingredients = parse_user_ingredients(raw_input)

    # ── Fetch from Supabase ──
    try:
        recipes = fetch_recipes_from_supabase()
    except RuntimeError as exc:
        error = f"Could not load recipes from database: {exc}"
        return render_template("index.html", error=error)

    results = match_recipes(user_ingredients, recipes)

    return render_template(
        "results.html",
        results=results,
        user_ingredients=sorted(user_ingredients),
        raw_input=raw_input,
    )


if __name__ == "__main__":
    app.run(debug=True)
