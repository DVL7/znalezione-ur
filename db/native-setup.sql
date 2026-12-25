-- psql -U postgres -f db/native-setup.sql
CREATE ROLE znalezione LOGIN PASSWORD 'haslo';
-- Rola aplikacji; uprawnienia do tabel nadaje alembic upgrade
CREATE ROLE znalezione_app LOGIN PASSWORD 'haslo';
CREATE DATABASE znalezione OWNER znalezione;
CREATE DATABASE znalezione_test OWNER znalezione;
GRANT CONNECT ON DATABASE znalezione TO znalezione_app;

\connect znalezione
CREATE EXTENSION IF NOT EXISTS vector;
\connect znalezione_test
CREATE EXTENSION IF NOT EXISTS vector;
