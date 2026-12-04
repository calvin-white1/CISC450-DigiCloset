--
-- PostgreSQL database dump
--

\restrict PKOeS17tBDGBLV3caOiXXl8Xj3LwMAqfgFw8BwPbV624DaJOiAaLy22ghnfUnZp

-- Dumped from database version 19.0 (Postgres.app)
-- Dumped by pg_dump version 19.0 (Postgres.app)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: Closet; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."Closet" (
    "Closet_ID" integer NOT NULL,
    "user_ID" integer NOT NULL,
    "Size" integer DEFAULT 0 NOT NULL,
    "Closet_name" character varying(20) NOT NULL,
    CONSTRAINT "Closet_Closet_ID_check" CHECK (("Closet_ID" >= 1000000)),
    CONSTRAINT "Closet_Closet_name_check" CHECK (((length(("Closet_name")::text) > 4) AND (("Closet_name")::text !~~ '% %'::text))),
    CONSTRAINT "Closet_Size_check" CHECK (("Size" >= 0))
);


--
-- Name: Closet_Closet_ID_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."Closet" ALTER COLUMN "Closet_ID" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public."Closet_Closet_ID_seq"
    START WITH 1000000
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: Clothing; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."Clothing" (
    "Clothing_ID" integer NOT NULL,
    "Type" text,
    "Color" text,
    "Material" text
);


--
-- Name: Outfits; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."Outfits" (
    "Outfit_ID" integer NOT NULL,
    outfit_name character varying(20) NOT NULL,
    "Closet_ID" integer NOT NULL,
    CONSTRAINT "Outfits_Outfit_ID_check" CHECK (("Outfit_ID" >= 1000000)),
    CONSTRAINT "Outfits_outfit_name_check" CHECK ((length(TRIM(BOTH FROM outfit_name)) > 0))
);


--
-- Name: Outfits_Outfit_ID_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."Outfits" ALTER COLUMN "Outfit_ID" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public."Outfits_Outfit_ID_seq"
    START WITH 1000000
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: Usage; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."Usage" (
    "usage_ID" integer NOT NULL,
    "activity_ID" integer,
    "outfit_ID" integer,
    "Date_worn" date
);


--
-- Name: Users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."Users" (
    "userName" character varying(20) NOT NULL,
    email text NOT NULL,
    password text NOT NULL,
    "user_ID" integer NOT NULL,
    CONSTRAINT "Users_password_check" CHECK ((length(password) >= 8)),
    CONSTRAINT "Users_userName_check" CHECK (((length(("userName")::text) > 4) AND (("userName")::text !~~ '% %'::text))),
    CONSTRAINT "Users_user_ID_check" CHECK (("user_ID" >= 1000000))
);


--
-- Name: Users_user_ID_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public."Users" ALTER COLUMN "user_ID" ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public."Users_user_ID_seq"
    START WITH 1000000
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: Wearing; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."Wearing" (
    "Wear_ID" integer NOT NULL,
    "Outfit_ID" integer,
    "Clothing_ID" integer
);


--
-- Data for Name: Closet; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public."Closet" OVERRIDING SYSTEM VALUE VALUES (1000000, 1000000, 0, 'Summer');


--
-- Data for Name: Clothing; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: Outfits; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public."Outfits" OVERRIDING SYSTEM VALUE VALUES (1000001, 'Date Night', 1000000);


--
-- Data for Name: Usage; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Data for Name: Users; Type: TABLE DATA; Schema: public; Owner: -
--

INSERT INTO public."Users" OVERRIDING SYSTEM VALUE VALUES ('alice1', 'a@a.com', 'password123', 1000000);


--
-- Data for Name: Wearing; Type: TABLE DATA; Schema: public; Owner: -
--



--
-- Name: Closet_Closet_ID_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public."Closet_Closet_ID_seq"', 1000000, true);


--
-- Name: Outfits_Outfit_ID_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public."Outfits_Outfit_ID_seq"', 1000002, true);


--
-- Name: Users_user_ID_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public."Users_user_ID_seq"', 1000000, true);


--
-- Name: Closet Closet_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Closet"
    ADD CONSTRAINT "Closet_pkey" PRIMARY KEY ("Closet_ID");


--
-- Name: Closet Closet_user_ID_Closet_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Closet"
    ADD CONSTRAINT "Closet_user_ID_Closet_name_key" UNIQUE ("user_ID", "Closet_name");


--
-- Name: Clothing Clothing_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Clothing"
    ADD CONSTRAINT "Clothing_pkey" PRIMARY KEY ("Clothing_ID");


--
-- Name: Outfits Outfits_Closet_ID_outfit_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Outfits"
    ADD CONSTRAINT "Outfits_Closet_ID_outfit_name_key" UNIQUE ("Closet_ID", outfit_name);


--
-- Name: Outfits Outfits_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Outfits"
    ADD CONSTRAINT "Outfits_pkey" PRIMARY KEY ("Outfit_ID");


--
-- Name: Usage Usage_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Usage"
    ADD CONSTRAINT "Usage_pkey" PRIMARY KEY ("usage_ID");


--
-- Name: Users Users_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Users"
    ADD CONSTRAINT "Users_email_key" UNIQUE (email);


--
-- Name: Users Users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Users"
    ADD CONSTRAINT "Users_pkey" PRIMARY KEY ("user_ID");


--
-- Name: Users Users_userName_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Users"
    ADD CONSTRAINT "Users_userName_key" UNIQUE ("userName");


--
-- Name: Wearing Wearing_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Wearing"
    ADD CONSTRAINT "Wearing_pkey" PRIMARY KEY ("Wear_ID");


--
-- Name: Closet FK_Closet_user_ID; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Closet"
    ADD CONSTRAINT "FK_Closet_user_ID" FOREIGN KEY ("user_ID") REFERENCES public."Users"("user_ID");


--
-- Name: Outfits FK_Outfits_Closet_ID; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Outfits"
    ADD CONSTRAINT "FK_Outfits_Closet_ID" FOREIGN KEY ("Closet_ID") REFERENCES public."Closet"("Closet_ID");


--
-- Name: Usage FK_Usage_outfit_ID; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."Usage"
    ADD CONSTRAINT "FK_Usage_outfit_ID" FOREIGN KEY ("outfit_ID") REFERENCES public."Outfits"("Outfit_ID");


--
-- PostgreSQL database dump complete
--

\unrestrict PKOeS17tBDGBLV3caOiXXl8Xj3LwMAqfgFw8BwPbV624DaJOiAaLy22ghnfUnZp

