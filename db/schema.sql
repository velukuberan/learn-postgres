--
-- PostgreSQL database dump
--

\restrict rFU9yTe9jeAjtIYYOgsYHFJTAsXipCsy6uriaHua4RwhveE0gqwlb4TfqN5zUQF

-- Dumped from database version 17.11 (Debian 17.11-1.pgdg13+2)
-- Dumped by pg_dump version 17.11 (Debian 17.11-1.pgdg13+2)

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

--
-- Name: pg_stat_statements; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pg_stat_statements WITH SCHEMA public;


--
-- Name: EXTENSION pg_stat_statements; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION pg_stat_statements IS 'track planning and execution statistics of all SQL statements executed';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    email text NOT NULL,
    normalized_email text NOT NULL,
    display_name character varying(150) NOT NULL,
    job_title character varying(100),
    password_hash text,
    password_reset_required boolean NOT NULL,
    status character varying(20) NOT NULL,
    system_role character varying(20) NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    activated_at timestamp with time zone,
    CONSTRAINT ck_users_password_state CHECK (((((status)::text = 'pending'::text) AND (password_hash IS NULL)) OR (((status)::text = ANY ((ARRAY['active'::character varying, 'suspended'::character varying])::text[])) AND (password_hash IS NOT NULL) AND (length(TRIM(BOTH FROM password_hash)) > 0)))),
    CONSTRAINT ck_users_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'active'::character varying, 'suspended'::character varying])::text[]))),
    CONSTRAINT ck_users_system_role CHECK (((system_role)::text = ANY ((ARRAY['administrator'::character varying, 'user'::character varying])::text[])))
);


--
-- Name: users users_normalized_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_normalized_email_key UNIQUE (normalized_email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: idx_users_email; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_users_email ON public.users USING btree (email);


--
-- Name: idx_users_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_users_status ON public.users USING btree (status);


--
-- PostgreSQL database dump complete
--

\unrestrict rFU9yTe9jeAjtIYYOgsYHFJTAsXipCsy6uriaHua4RwhveE0gqwlb4TfqN5zUQF

