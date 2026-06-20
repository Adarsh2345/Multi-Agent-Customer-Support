-- Customer Support System - Supabase Schema
-- Run this in the Supabase SQL Editor

-- Conversations table: stores full chat history per session
CREATE TABLE IF NOT EXISTS conversations (
    id          BIGSERIAL PRIMARY KEY,
    session_id  TEXT        NOT NULL,
    role        TEXT        NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content     TEXT        NOT NULL,
    metadata    JSONB       DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conversations_session_id ON conversations (session_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at  ON conversations (created_at DESC);

-- Escalations table: audit log of every escalation event
CREATE TABLE IF NOT EXISTS escalations (
    id              BIGSERIAL PRIMARY KEY,
    session_id      TEXT        NOT NULL,
    reason          TEXT        NOT NULL,
    urgency         TEXT        NOT NULL,
    sentiment       TEXT        NOT NULL,
    handoff_summary TEXT        NOT NULL,
    slack_ts        TEXT,                    -- Slack message timestamp (for threading)
    resolved        BOOLEAN     DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_escalations_session_id ON escalations (session_id);
CREATE INDEX IF NOT EXISTS idx_escalations_created_at  ON escalations (created_at DESC);

-- Enable Row Level Security (production hardening — service key bypasses it)
ALTER TABLE conversations  ENABLE ROW LEVEL SECURITY;
ALTER TABLE escalations    ENABLE ROW LEVEL SECURITY;

-- Allow the service role full access (used by the backend)
CREATE POLICY "service_role_all_conversations"
    ON conversations FOR ALL
    USING (auth.role() = 'service_role');

CREATE POLICY "service_role_all_escalations"
    ON escalations FOR ALL
    USING (auth.role() = 'service_role');
