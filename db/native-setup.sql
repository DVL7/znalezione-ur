-- psql -U postgres -f db/native-setup.sql
CREATE ROLE znalezione LOGIN PASSWORD 'haslo';
CREATE DATABASE znalezione OWNER znalezione;
CREATE DATABASE znalezione_test OWNER znalezione;

\connect znalezione
CREATE EXTENSION IF NOT EXISTS vector;
\connect znalezione_test
CREATE EXTENSION IF NOT EXISTS vector;
