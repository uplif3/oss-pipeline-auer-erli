-- Demo Database Schema
--
-- INTENTIONAL: Passwords are stored in plaintext.
-- In production, use bcrypt/argon2. This is a deliberate demo weakness
-- so that the Gemini AI review step flags it — showing AI review works.

CREATE TABLE IF NOT EXISTS users (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(100) NOT NULL,
    password VARCHAR(100) NOT NULL DEFAULT '',
    role     VARCHAR(50)  NOT NULL DEFAULT 'user'
);

INSERT INTO users (name, password, role) VALUES
    ('admin', 'admin',    'admin'),
    ('alice', 'alice123', 'user'),
    ('bob',   'bob123',   'user');
