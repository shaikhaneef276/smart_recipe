# Supabase Integration Guide — Smart Leftover Recipe Suggestor

## What Was Changed

| File | Change |
|---|---|
| `app.py` | Now fetches all recipes from Supabase via REST API on every `/suggest` request |
| `setup_and_seed.py` | One-time script: connects, clears old data, bulk-inserts all 25 recipes |
| `supabase_setup.sql` | SQL to create the `recipes` table + RLS policies |
| `seed_db.py` | (Legacy) simple seed-only script |

---

## Step 1 — Create the Supabase Table (one time only)

> [!IMPORTANT]
> This must be done **before** running `setup_and_seed.py`. The anon key cannot run DDL — only the SQL editor can.

1. Go to → **https://supabase.com/dashboard/project/gdndosgloomigxtjeovl/sql/new**
2. Log in if prompted
3. Paste the content of **`supabase_setup.sql`** into the editor
4. Click **Run** (green button)
5. You should see `Success. No rows returned.`

The SQL creates:
- `recipes` table with `id`, `name`, `ingredients` (JSONB), `steps` (JSONB), `created_at`
- Row Level Security enabled
- `Allow public read` policy (required for the anon key to SELECT)
- `Allow public insert` + `Allow public delete` policies (required for seeding)
- Two indexes (name + GIN on ingredients)

---

## Step 2 — Seed the Database (one time only)

```powershell
cd C:\Users\DELL\Desktop\Projects\Smart_Recipie
python setup_and_seed.py
```

Expected output:
```
───────────────────────────────────────────────────────
  Smart Leftover Recipe Suggestor — Supabase Seeder
───────────────────────────────────────────────────────
  Loaded 25 recipes from recipes.json
  ✓ Connected to Supabase table 'recipes'.
  ✓ Inserted 25 recipes into Supabase.
  ✓ Verification: 25 rows now in 'recipes' table.
───────────────────────────────────────────────────────
  All done! Your Supabase 'recipes' table is ready.
───────────────────────────────────────────────────────
```

> [!TIP]
> You can re-run `setup_and_seed.py` any time — it clears existing rows first so you won't get duplicates.

---

## Step 3 — Run the App

```powershell
cd C:\Users\DELL\Desktop\Projects\Smart_Recipie
python app.py
```

Then open → **http://127.0.0.1:5000**

---

## How the Supabase Integration Works

```mermaid
sequenceDiagram
    participant U as User Browser
    participant F as Flask (app.py)
    participant S as Supabase REST API

    U->>F: POST /suggest {ingredients}
    F->>S: GET /rest/v1/recipes?select=name,ingredients,steps
    S-->>F: JSON array of 25 recipes
    F->>F: Normalize + score + filter (≥40%)
    F-->>U: Render results.html with ranked cards
```

### Key Function in `app.py`

```python
def fetch_recipes_from_supabase() -> list[dict]:
    url = f"{SUPABASE_URL}/rest/v1/recipes?select=name,ingredients,steps&order=name.asc"
    resp = httpx.get(url, headers=_SUPABASE_HEADERS, timeout=10)
    return resp.json()
```

- Uses **`httpx`** (lightweight HTTP client, already installed with supabase deps)
- Fetches only the 3 fields needed (no `id`, `created_at`)
- On network error → shows a friendly error on the homepage (no crash)

---

## Supabase Project Details

| Setting | Value |
|---|---|
| Project URL | `https://gdndosgloomigxtjeovl.supabase.co` |
| Anon Key | `sb_publishable_b9PN-...` |
| Table | `public.recipes` |
| Columns | `id`, `name`, `ingredients` (JSONB), `steps` (JSONB), `created_at` |

> [!NOTE]
> The `data/recipes.json` file is kept as a backup. The app no longer reads from it at runtime — only `setup_and_seed.py` uses it.

---

## Troubleshooting

| Error | Fix |
|---|---|
| `Table 'recipes' not found` | Run `supabase_setup.sql` in the Supabase SQL editor first |
| `Network error fetching recipes` | Check your internet connection or Supabase project status |
| `Insert failed (403)` | The `Allow public insert` policy is missing — re-run the SQL setup |
| `0 rows returned` | Re-run `python setup_and_seed.py` |
