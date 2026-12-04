-- Digi Closet schema for Neon (Postgres)
-- WARNING: the DROP line deletes all existing tables and data. Run this only to reset the database.
DROP TABLE IF EXISTS "Wearing", "Usage", "Clothing", "Outfits", "Closet", "Users" CASCADE;

CREATE TABLE "Users" (
  "userName" Varchar(20) NOT NULL UNIQUE
  CHECK (length("userName") > 4 and ("userName" NOT LIKE '% %')),
  "email" TEXT NOT NULL UNIQUE
  CHECK ("email" LIKE '%_@_%._%'),
  "password" TEXT NOT NULL Check (LENGTH("password") >= 8),
  "user_ID" INT GENERATED ALWAYS AS IDENTITY (START WITH 1000000)
   CHECK ("user_ID" >= 1000000),
  PRIMARY KEY ("user_ID")
);
CREATE TABLE "Closet" (
  "Closet_ID" INT GENERATED ALWAYS AS IDENTITY (START WITH 1000000)
   CHECK ("Closet_ID" >= 1000000),
  "user_ID" INT NOT NULL,
  "Size" INT CHECK ("Size" >= 0) NOT NULL DEFAULT 0,
  "Closet_name" Varchar(20) NOT NULL 
  CHECK (length("Closet_name") > 4 and ("Closet_name" NOT LIKE '% %')),
  PRIMARY KEY ("Closet_ID"),
  unique ("user_ID", "Closet_name"),
  CONSTRAINT "FK_Closet_user_ID" FOREIGN KEY ("user_ID") REFERENCES "Users"("user_ID")
);
CREATE TABLE "Outfits" (
  "Outfit_ID" INT GENERATED ALWAYS AS IDENTITY (START WITH 1000000)
   CHECK ("Outfit_ID" >= 1000000),
  "outfit_name" Varchar(20) NOT NULL CHECK (length(trim("outfit_name")) > 0),
  "Closet_ID" INT NOT NULL,
  PRIMARY KEY ("Outfit_ID"),
  UNIQUE ("Closet_ID", "outfit_name"),
  UNIQUE ("Outfit_ID", "Closet_ID"),   -- needed so Wearing can reference (Outfit_ID, Closet_ID)
  CONSTRAINT "FK_Outfits_Closet_ID" FOREIGN KEY ("Closet_ID") REFERENCES "Closet"("Closet_ID")
);
CREATE TABLE "Usage" (
  "usage_ID" INT GENERATED ALWAYS AS IDENTITY (START WITH 1000000)
   CHECK ("usage_ID" >= 1000000),
  "outfit_ID" INT NOT NULL,
  "Date_worn" DATE NOT NULL DEFAULT CURRENT_DATE CHECK ("Date_worn" <= CURRENT_DATE),
  PRIMARY KEY ("usage_ID"),
  UNIQUE ("outfit_ID", "Date_worn"),
  CONSTRAINT "FK_Usage_outfit_ID" FOREIGN KEY ("outfit_ID") REFERENCES "Outfits"("Outfit_ID")
);
CREATE TABLE "Clothing" (
  "Clothing_ID" INT GENERATED ALWAYS AS IDENTITY (START WITH 1000000)
   CHECK ("Clothing_ID" >= 1000000),
  "Type" TEXT NOT NULL CHECK (length(trim("Type")) > 0),
  "Color" TEXT NOT NULL CHECK (length(trim("Color")) > 0),
  "Material" TEXT NOT NULL CHECK (length(trim("Material")) > 0),
  "Closet_ID" INT NOT NULL,
  PRIMARY KEY ("Clothing_ID"),
  UNIQUE ("Clothing_ID", "Closet_ID"), -- needed so Wearing can reference (Clothing_ID, Closet_ID)
  CONSTRAINT "FK_Clothing_Closet_ID" FOREIGN KEY ("Closet_ID") REFERENCES "Closet"("Closet_ID")
);
CREATE TABLE "Wearing" (
  "Outfit_ID"   INT NOT NULL,
  "Clothing_ID" INT NOT NULL,
  "Closet_ID"   INT NOT NULL,
  PRIMARY KEY ("Outfit_ID", "Clothing_ID"),
  CONSTRAINT "FK_Wearing_Outfit" FOREIGN KEY ("Outfit_ID", "Closet_ID") REFERENCES "Outfits"("Outfit_ID", "Closet_ID"),
  CONSTRAINT "FK_Wearing_Clothing" FOREIGN KEY ("Clothing_ID", "Closet_ID") REFERENCES "Clothing"("Clothing_ID", "Closet_ID")
);

-- Sample data (IDs are generated automatically, starting at 1000000)
INSERT INTO "Users" ("userName", "email", "password") VALUES ('alice1', 'a@a.com', 'password123');
INSERT INTO "Closet" ("user_ID", "Closet_name") VALUES (1000000, 'Summer');
INSERT INTO "Outfits" ("outfit_name", "Closet_ID") VALUES ('Date Night', 1000000);