-- Initialize the resume screening database
-- This file runs on first postgres startup

-- Ensure extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create indexes for full-text search
-- (tables are created by Alembic migrations, this file sets up extensions)

SELECT 'Database initialized successfully' AS status;
