-- Digi Closet schema for Neon (Postgres)
-- Matches the live Neon database after migrations/001_lowercase_columns.sql.
--
-- Naming: table names start with a capital letter and need double quotes ("Users").
--         column names are all lower case and need no quotes (user_id).
--
-- Running this on an empty database rebuilds every table, index, function and trigger.
-- Running it on the live database fails with "already exists" errors and changes nothing.
--
-- To wipe and rebuild, uncomment the DROP line below.
-- WARNING: that deletes ALL tables and ALL data (users, closets, clothing, outfits, history).
-- DROP TABLE IF EXISTS "Wearing", "Usage", "Storage", "Clothing", "Outfits", "Closet", "Users" CASCADE;

-- =====================================================================
-- Tables
-- All IDs are generated automatically as 8-digit numbers (10000000-99999999).
-- Deleting a row also deletes the rows that depend on it (ON DELETE CASCADE),
-- e.g. deleting a user deletes their closets, outfits and wear history.
-- =====================================================================

CREATE TABLE "Users" (
  username Varchar(20) NOT NULL UNIQUE
    CHECK (length(username) > 4 AND (username NOT LIKE '% %')),
  email TEXT NOT NULL UNIQUE
    CHECK (email LIKE '%_@_%._%'),
  password TEXT NOT NULL CHECK (length(password) >= 8),  -- stores the Argon2 hash, not the password
  user_id INT GENERATED ALWAYS AS IDENTITY (START WITH 10000000)
    CHECK (user_id BETWEEN 10000000 AND 99999999),
  PRIMARY KEY (user_id)
);

CREATE TABLE "Closet" (
  closet_id INT GENERATED ALWAYS AS IDENTITY (START WITH 10000000)
    CHECK (closet_id BETWEEN 10000000 AND 99999999),
  user_id INT NOT NULL,
  size INT NOT NULL DEFAULT 0 CHECK (size >= 0),
  closet_name Varchar(20) NOT NULL
    CHECK (length(closet_name) > 4 AND (closet_name NOT LIKE '% %')),
  is_default BOOLEAN NOT NULL DEFAULT FALSE,  -- every user gets one default closet (see trigger below)
  PRIMARY KEY (closet_id),
  UNIQUE (user_id, closet_name),
  CONSTRAINT "FK_Closet_user_id" FOREIGN KEY (user_id)
    REFERENCES "Users"(user_id) ON DELETE CASCADE
);

-- A user can have at most one default closet
CREATE UNIQUE INDEX one_default_closet_per_user ON "Closet" (user_id) WHERE is_default;

CREATE TABLE "Clothing" (
  clothing_id INT GENERATED ALWAYS AS IDENTITY (START WITH 10000000)
    CHECK (clothing_id BETWEEN 10000000 AND 99999999),
  type TEXT NOT NULL CHECK (length(trim(type)) > 0),
  color TEXT NOT NULL CHECK (length(trim(color)) > 0),
  material TEXT NOT NULL CHECK (length(trim(material)) > 0),
  PRIMARY KEY (clothing_id)
);

-- Which closet(s) each clothing item is in. One item can be in several closets.
CREATE TABLE "Storage" (
  storage_id INT GENERATED ALWAYS AS IDENTITY (START WITH 10000000)
    CHECK (storage_id BETWEEN 10000000 AND 99999999),
  clothing_id INT NOT NULL,
  closet_id INT NOT NULL,
  PRIMARY KEY (storage_id),
  UNIQUE (clothing_id, closet_id),  -- also lets Wearing reference (clothing_id, closet_id)
  CONSTRAINT "FK_Storage_clothing_id" FOREIGN KEY (clothing_id)
    REFERENCES "Clothing"(clothing_id) ON DELETE CASCADE,
  CONSTRAINT "FK_Storage_closet_id" FOREIGN KEY (closet_id)
    REFERENCES "Closet"(closet_id) ON DELETE CASCADE
);

CREATE TABLE "Outfits" (
  outfit_id INT GENERATED ALWAYS AS IDENTITY (START WITH 10000000)
    CHECK (outfit_id BETWEEN 10000000 AND 99999999),
  outfit_name Varchar(20) NOT NULL CHECK (length(trim(outfit_name)) > 0),
  closet_id INT NOT NULL,
  PRIMARY KEY (outfit_id),
  UNIQUE (closet_id, outfit_name),
  UNIQUE (outfit_id, closet_id),  -- lets Wearing reference (outfit_id, closet_id)
  CONSTRAINT "FK_Outfits_closet_id" FOREIGN KEY (closet_id)
    REFERENCES "Closet"(closet_id) ON DELETE CASCADE
);

-- Log of the days an outfit was worn (at most once per day, never in the future)
CREATE TABLE "Usage" (
  usage_id INT GENERATED ALWAYS AS IDENTITY (START WITH 10000000)
    CHECK (usage_id BETWEEN 10000000 AND 99999999),
  outfit_id INT NOT NULL,
  date_worn DATE NOT NULL DEFAULT CURRENT_DATE CHECK (date_worn <= CURRENT_DATE),
  PRIMARY KEY (usage_id),
  UNIQUE (outfit_id, date_worn),
  CONSTRAINT "FK_Usage_outfit_id" FOREIGN KEY (outfit_id)
    REFERENCES "Outfits"(outfit_id) ON DELETE CASCADE
);

-- Which clothing items make up each outfit.
-- Both keys include closet_id, so an outfit can only use items stored in its own closet.
CREATE TABLE "Wearing" (
  outfit_id   INT NOT NULL,
  clothing_id INT NOT NULL,
  closet_id   INT NOT NULL,
  PRIMARY KEY (outfit_id, clothing_id),
  CONSTRAINT "FK_Wearing_Outfit" FOREIGN KEY (outfit_id, closet_id)
    REFERENCES "Outfits"(outfit_id, closet_id) ON DELETE CASCADE,
  CONSTRAINT "FK_Wearing_Storage" FOREIGN KEY (clothing_id, closet_id)
    REFERENCES "Storage"(clothing_id, closet_id) ON DELETE CASCADE
);

-- =====================================================================
-- Functions and triggers
-- =====================================================================

-- Every new user automatically gets a default closet named 'Default'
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

CREATE TRIGGER trg_default_closet
AFTER INSERT ON "Users"
FOR EACH ROW EXECUTE FUNCTION create_default_closet();

-- Add a clothing item and put it in a closet in one step.
-- Uses the user's default closet when p_closet_id is NULL, and refuses a closet the user doesn't own.
-- Returns the new clothing_id. Example:  SELECT add_clothing(10000000, 'Shirt', 'Blue', 'Cotton');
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

-- NOTE: the three functions below exist in the live database, but NO trigger runs them yet,
-- so they currently have no effect. They are kept here so the file matches the database.

-- Meant to stop a clothing item from existing without being in any closet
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

-- Meant to run before a closet is deleted: protects the default closet
-- and moves the deleted closet's clothing into the default closet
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

-- Meant to run after a Storage row is deleted: removes the clothing item
-- once it is no longer in any closet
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
