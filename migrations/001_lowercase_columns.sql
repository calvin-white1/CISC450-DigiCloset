-- Migration 001: make every column name lower case.
-- Table names keep their capital first letter ("Users", "Closet", ...).
--
-- Runs as ONE transaction: if any statement fails, nothing changes.
-- Data is not touched; only names change. Constraints, foreign keys and indexes
-- follow the renamed columns automatically. Function bodies do NOT, so they are
-- re-created at the end with the new names.
--
-- After this, columns no longer need double quotes in SQL:
--   SELECT user_id, username FROM "Users";

BEGIN;

-- ---------------------------------------------------------------- columns
ALTER TABLE "Users"    RENAME COLUMN "userName"    TO username;
ALTER TABLE "Users"    RENAME COLUMN "user_ID"     TO user_id;

ALTER TABLE "Closet"   RENAME COLUMN "Closet_ID"   TO closet_id;
ALTER TABLE "Closet"   RENAME COLUMN "user_ID"     TO user_id;
ALTER TABLE "Closet"   RENAME COLUMN "Size"        TO size;
ALTER TABLE "Closet"   RENAME COLUMN "Closet_name" TO closet_name;

ALTER TABLE "Clothing" RENAME COLUMN "Clothing_ID" TO clothing_id;
ALTER TABLE "Clothing" RENAME COLUMN "Type"        TO type;
ALTER TABLE "Clothing" RENAME COLUMN "Color"       TO color;
ALTER TABLE "Clothing" RENAME COLUMN "Material"    TO material;

ALTER TABLE "Storage"  RENAME COLUMN "Storage_ID"  TO storage_id;
ALTER TABLE "Storage"  RENAME COLUMN "Clothing_ID" TO clothing_id;
ALTER TABLE "Storage"  RENAME COLUMN "Closet_ID"   TO closet_id;

ALTER TABLE "Outfits"  RENAME COLUMN "Outfit_ID"   TO outfit_id;
ALTER TABLE "Outfits"  RENAME COLUMN "Closet_ID"   TO closet_id;

ALTER TABLE "Usage"    RENAME COLUMN "usage_ID"    TO usage_id;
ALTER TABLE "Usage"    RENAME COLUMN "outfit_ID"   TO outfit_id;
ALTER TABLE "Usage"    RENAME COLUMN "Date_worn"   TO date_worn;

ALTER TABLE "Wearing"  RENAME COLUMN "Outfit_ID"   TO outfit_id;
ALTER TABLE "Wearing"  RENAME COLUMN "Clothing_ID" TO clothing_id;
ALTER TABLE "Wearing"  RENAME COLUMN "Closet_ID"   TO closet_id;

-- ------------------------------------------------------- foreign key names
ALTER TABLE "Closet"  RENAME CONSTRAINT "FK_Closet_user_ID"      TO "FK_Closet_user_id";
ALTER TABLE "Outfits" RENAME CONSTRAINT "FK_Outfits_Closet_ID"   TO "FK_Outfits_closet_id";
ALTER TABLE "Usage"   RENAME CONSTRAINT "FK_Usage_outfit_ID"     TO "FK_Usage_outfit_id";
ALTER TABLE "Storage" RENAME CONSTRAINT "FK_Storage_Closet_ID"   TO "FK_Storage_closet_id";
ALTER TABLE "Storage" RENAME CONSTRAINT "FK_Storage_Clothing_ID" TO "FK_Storage_clothing_id";

-- ------------------------------------------- automatically named constraints
-- Postgres named the CHECK / UNIQUE / NOT NULL constraints after the old columns,
-- e.g. "Closet_Closet_ID_check". Rename each to what Postgres would generate today,
-- e.g. "Closet_closet_id_check", so a fresh build from digicloset_schema.sql matches.
DO $$
DECLARE
  r RECORD;
BEGIN
  FOR r IN
    SELECT c.relname AS tbl, k.conname AS old_name,
           c.relname || '_' || lower(substr(k.conname, length(c.relname) + 2)) AS new_name
    FROM pg_constraint k
    JOIN pg_class c ON c.oid = k.conrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE n.nspname = current_schema()
      AND k.contype IN ('c', 'u', 'n')
      AND k.conname LIKE c.relname || '\_%'
  LOOP
    IF r.old_name <> r.new_name THEN
      EXECUTE format('ALTER TABLE %I RENAME CONSTRAINT %I TO %I', r.tbl, r.old_name, r.new_name);
    END IF;
  END LOOP;
END;
$$;

-- --------------------------------------------------------- ID sequences
ALTER SEQUENCE "Users_user_ID_seq"        RENAME TO "Users_user_id_seq";
ALTER SEQUENCE "Closet_Closet_ID_seq"     RENAME TO "Closet_closet_id_seq";
ALTER SEQUENCE "Clothing_Clothing_ID_seq" RENAME TO "Clothing_clothing_id_seq";
ALTER SEQUENCE "Storage_Storage_ID_seq"   RENAME TO "Storage_storage_id_seq";
ALTER SEQUENCE "Outfits_Outfit_ID_seq"    RENAME TO "Outfits_outfit_id_seq";
ALTER SEQUENCE "Usage_usage_ID_seq"       RENAME TO "Usage_usage_id_seq";

-- ------------------------------------------- functions (bodies use column names)
CREATE OR REPLACE FUNCTION create_default_closet()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
BEGIN
  INSERT INTO "Closet" (user_id, closet_name, is_default)
  VALUES (NEW.user_id, 'Default', TRUE);   -- name must be 5+ chars with no spaces
  RETURN NEW;
END;
$fn$;

CREATE OR REPLACE FUNCTION add_clothing(
  p_user_id   INT,
  p_type      TEXT,
  p_color     TEXT DEFAULT NULL,
  p_material  TEXT DEFAULT NULL,
  p_closet_id INT  DEFAULT NULL
)
RETURNS INT
LANGUAGE plpgsql
AS $fn$
DECLARE
  v_closet_id   INT;
  v_clothing_id INT;
BEGIN
  IF p_closet_id IS NULL THEN
    SELECT closet_id INTO v_closet_id
    FROM "Closet" WHERE user_id = p_user_id AND is_default;
  ELSE
    SELECT closet_id INTO v_closet_id
    FROM "Closet" WHERE closet_id = p_closet_id AND user_id = p_user_id;
  END IF;

  IF v_closet_id IS NULL THEN
    RAISE EXCEPTION 'No valid closet for user %', p_user_id;
  END IF;

  INSERT INTO "Clothing" (type, color, material)
  VALUES (p_type, p_color, p_material)
  RETURNING clothing_id INTO v_clothing_id;

  INSERT INTO "Storage" (clothing_id, closet_id)
  VALUES (v_clothing_id, v_closet_id);

  RETURN v_clothing_id;
END;
$fn$;

CREATE OR REPLACE FUNCTION require_closet()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
BEGIN
  IF EXISTS (SELECT 1 FROM "Clothing" WHERE clothing_id = NEW.clothing_id)
     AND NOT EXISTS (SELECT 1 FROM "Storage" WHERE clothing_id = NEW.clothing_id) THEN
    RAISE EXCEPTION 'Clothing % must be placed in a closet (use add_clothing)', NEW.clothing_id;
  END IF;
  RETURN NULL;
END;
$fn$;

CREATE OR REPLACE FUNCTION handle_closet_delete()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
DECLARE
  default_id INT;
BEGIN
  -- User is being deleted -> let all their closets go
  IF NOT EXISTS (SELECT 1 FROM "Users" WHERE user_id = OLD.user_id) THEN
    RETURN OLD;
  END IF;

  -- User still exists -> default closet is protected
  IF OLD.is_default THEN
    RAISE EXCEPTION 'The default closet cannot be deleted. Delete the user instead.';
  END IF;

  SELECT closet_id INTO default_id
  FROM "Closet" WHERE user_id = OLD.user_id AND is_default;

  -- Skip items already in the default closet (avoids duplicate Storage rows)
  DELETE FROM "Storage" s
  WHERE s.closet_id = OLD.closet_id
    AND EXISTS (SELECT 1 FROM "Storage" d
                WHERE d.closet_id = default_id AND d.clothing_id = s.clothing_id);

  -- Move everything else into the default closet
  UPDATE "Storage" SET closet_id = default_id
  WHERE closet_id = OLD.closet_id;

  RETURN OLD;
END;
$fn$;

CREATE OR REPLACE FUNCTION delete_orphan_clothing()
RETURNS trigger
LANGUAGE plpgsql
AS $fn$
BEGIN
  DELETE FROM "Clothing" cl
  WHERE cl.clothing_id = OLD.clothing_id
    AND NOT EXISTS (SELECT 1 FROM "Storage" s WHERE s.clothing_id = OLD.clothing_id);
  RETURN NULL;
END;
$fn$;

COMMIT;
