-- ============================================================
-- Smart Leftover Recipe Suggestor — Supabase Table Setup
-- Run this in the Supabase SQL Editor:
-- https://supabase.com/dashboard/project/gdndosgloomigxtjeovl/sql
-- ============================================================

-- 1. Create the recipes table
CREATE TABLE IF NOT EXISTS public.recipes (
    id          BIGSERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    ingredients JSONB NOT NULL DEFAULT '[]'::jsonb,
    steps       JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Enable Row Level Security
ALTER TABLE public.recipes ENABLE ROW LEVEL SECURITY;

-- 3. Allow public read access (anon key can SELECT)
CREATE POLICY "Allow public read" ON public.recipes
    FOR SELECT USING (true);

-- 4. Allow public insert (anon key can INSERT for seeding)
CREATE POLICY "Allow public insert" ON public.recipes
    FOR INSERT WITH CHECK (true);

-- 5. Allow public delete (anon key can DELETE for re-seeding)
CREATE POLICY "Allow public delete" ON public.recipes
    FOR DELETE USING (true);

-- 6. Index on name for fast lookups
CREATE INDEX IF NOT EXISTS idx_recipes_name ON public.recipes (name);

-- 7. GIN index on ingredients JSONB for fast JSON queries
CREATE INDEX IF NOT EXISTS idx_recipes_ingredients ON public.recipes USING GIN (ingredients);
