# Supabase Migration Guide

## Overview
This guide walks through migrating from SQLite + local file storage to Supabase (PostgreSQL + Storage + Auth + Realtime).

---

## Prerequisites

1. **Supabase Account**: Sign up at https://supabase.com
2. **Supabase Project**: Create a new project
3. **Supabase Keys**: Get from Project Settings → API
   - `SUPABASE_URL`
   - `SUPABASE_ANON_KEY` (public key for client-side)
   - `SUPABASE_SERVICE_ROLE_KEY` (private key for server-side)

---

## Phase 1: Database Migration (Week 1)

### Step 1: Install Supabase Client

Add to `requirements.txt`:
```txt
supabase==2.4.0
postgrest-py==0.16.0
```

Install:
```bash
pip install supabase
```

### Step 2: Environment Variables

Add to `.env`:
```bash
# Supabase Configuration
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
```

### Step 3: Create Database Schema

Run this SQL in Supabase SQL Editor:

```sql
-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Jobs table (main job listings)
CREATE TABLE jobs (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Job Details
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    source TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    description TEXT,
    
    -- Matching
    match_score REAL,
    
    -- Generated Documents
    cover_letter_path TEXT,
    cv_path TEXT,
    
    -- Application Tracking
    applied BOOLEAN DEFAULT FALSE,
    applied_at TIMESTAMPTZ,
    status TEXT DEFAULT 'pending',
    
    -- Salary Intelligence
    salary_min REAL,
    salary_max REAL,
    salary_currency TEXT DEFAULT 'GBP',
    salary_raw TEXT,
    
    -- CRM Tracking
    application_status TEXT DEFAULT 'new',
    interview_date TIMESTAMPTZ,
    notes TEXT,
    
    -- Deduplication
    url_hash TEXT UNIQUE,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    scraped_at TIMESTAMPTZ DEFAULT NOW()
);

-- Agent runs table (pipeline execution tracking)
CREATE TABLE agent_runs (
    id BIGSERIAL PRIMARY KEY,
    run_id TEXT UNIQUE NOT NULL,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    
    status TEXT NOT NULL CHECK (status IN ('running', 'completed', 'failed')),
    keywords TEXT,
    location TEXT,
    
    started_at TIMESTAMPTZ NOT NULL,
    completed_at TIMESTAMPTZ,
    runtime_seconds REAL,
    
    jobs_scraped INTEGER DEFAULT 0,
    jobs_matched INTEGER DEFAULT 0,
    documents_generated INTEGER DEFAULT 0,
    
    api_calls INTEGER DEFAULT 0,
    tokens_used INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0.0,
    
    error_message TEXT,
    result_json JSONB,
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- API usage tracking
CREATE TABLE api_usage (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    run_id TEXT REFERENCES agent_runs(run_id) ON DELETE SET NULL,
    
    api_name TEXT NOT NULL,
    model TEXT,
    tokens_used INTEGER DEFAULT 0,
    cost_usd REAL DEFAULT 0.0,
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Seen jobs (deduplication)
CREATE TABLE seen_jobs (
    job_id TEXT PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    job_url TEXT NOT NULL,
    job_board TEXT NOT NULL,
    first_seen TIMESTAMPTZ DEFAULT NOW(),
    last_seen TIMESTAMPTZ DEFAULT NOW(),
    seen_count INTEGER DEFAULT 1
);

-- Indexes for performance
CREATE INDEX idx_jobs_user_id ON jobs(user_id);
CREATE INDEX idx_jobs_match_score ON jobs(match_score DESC);
CREATE INDEX idx_jobs_application_status ON jobs(application_status);
CREATE INDEX idx_jobs_created_at ON jobs(created_at DESC);
CREATE INDEX idx_agent_runs_user_id ON agent_runs(user_id);
CREATE INDEX idx_agent_runs_created_at ON agent_runs(created_at DESC);
CREATE INDEX idx_seen_jobs_user_id ON seen_jobs(user_id);

-- Updated_at trigger function
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply trigger to jobs table
CREATE TRIGGER update_jobs_updated_at
    BEFORE UPDATE ON jobs
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Row Level Security (RLS)
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_usage ENABLE ROW LEVEL SECURITY;
ALTER TABLE seen_jobs ENABLE ROW LEVEL SECURITY;

-- RLS Policies
CREATE POLICY "Users can view their own jobs"
    ON jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own jobs"
    ON jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own jobs"
    ON jobs FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete their own jobs"
    ON jobs FOR DELETE
    USING (auth.uid() = user_id);

-- Similar policies for other tables
CREATE POLICY "Users can view their own runs"
    ON agent_runs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own runs"
    ON agent_runs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can view their own API usage"
    ON api_usage FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can view their own seen jobs"
    ON seen_jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own seen jobs"
    ON seen_jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);
```

### Step 4: Create Supabase Client Module

Create `src/database/supabase_client.py`:

```python
"""Supabase client initialization and utilities."""

import os
from typing import Optional
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()


class SupabaseClient:
    """Singleton Supabase client."""
    
    _instance: Optional[Client] = None
    
    @classmethod
    def get_client(cls) -> Client:
        """Get or create Supabase client instance."""
        if cls._instance is None:
            url = os.getenv("SUPABASE_URL")
            key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
            
            if not url or not key:
                raise ValueError(
                    "Missing Supabase credentials. "
                    "Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in .env"
                )
            
            cls._instance = create_client(url, key)
        
        return cls._instance


# Convenience function
def get_supabase() -> Client:
    """Get Supabase client instance."""
    return SupabaseClient.get_client()
```

### Step 5: Migrate Database Operations

Replace `src/storage/deduplication.py`:

```python
"""Job deduplication using Supabase."""

import logging
from typing import List
from src.database.supabase_client import get_supabase
from src.scrapers.base_scraper import JobListing

logger = logging.getLogger(__name__)


class JobDeduplicator:
    """Manages job deduplication using Supabase."""
    
    def __init__(self, user_id: str):
        """Initialize deduplicator for specific user."""
        self.user_id = user_id
        self.supabase = get_supabase()
    
    def filter_duplicates(self, jobs: List[JobListing]) -> List[JobListing]:
        """
        Filter out jobs that have been seen before.
        
        Args:
            jobs: List of JobListing objects
        
        Returns:
            List of new jobs (not previously seen)
        """
        if not jobs:
            return []
        
        # Get all seen job IDs for this user
        response = self.supabase.table("seen_jobs") \
            .select("job_id") \
            .eq("user_id", self.user_id) \
            .execute()
        
        seen_ids = {row["job_id"] for row in response.data}
        new_jobs = []
        
        for job in jobs:
            job_id = job["job_id"]
            
            if job_id in seen_ids:
                # Update last_seen and increment count
                self.supabase.table("seen_jobs") \
                    .update({
                        "last_seen": "now()",
                        "seen_count": "seen_count + 1"
                    }) \
                    .eq("job_id", job_id) \
                    .eq("user_id", self.user_id) \
                    .execute()
                
                logger.debug(f"Duplicate filtered: {job['title']}")
            else:
                # New job - add to database
                self.supabase.table("seen_jobs").insert({
                    "job_id": job_id,
                    "user_id": self.user_id,
                    "job_url": job["job_url"],
                    "job_board": job["job_board"]
                }).execute()
                
                new_jobs.append(job)
        
        logger.info(
            f"Deduplication: {len(new_jobs)} new, "
            f"{len(jobs) - len(new_jobs)} duplicates"
        )
        
        return new_jobs
    
    def get_stats(self) -> dict:
        """Get deduplication statistics."""
        total = self.supabase.table("seen_jobs") \
            .select("*", count="exact") \
            .eq("user_id", self.user_id) \
            .execute()
        
        repeated = self.supabase.table("seen_jobs") \
            .select("*", count="exact") \
            .eq("user_id", self.user_id) \
            .gt("seen_count", 1) \
            .execute()
        
        return {
            "total_unique_jobs": total.count,
            "repeated_jobs": repeated.count
        }
```

### Step 6: Update API Endpoints

Update `src/api/main.py` - replace `get_db_connection()` function:

```python
from src.database.supabase_client import get_supabase

def get_db():
    """Get Supabase client (replaces SQLite connection)."""
    return get_supabase()

# Example: Update list jobs endpoint
@app.get("/api/jobs")
async def list_jobs(
    limit: int = 100,
    user_id: str = None  # Will come from auth middleware later
):
    """List all jobs for authenticated user."""
    supabase = get_db()
    
    query = supabase.table("jobs") \
        .select("*") \
        .order("created_at", desc=True) \
        .limit(limit)
    
    if user_id:
        query = query.eq("user_id", user_id)
    
    response = query.execute()
    
    return response.data
```

---

## Phase 2: File Storage Migration (Week 2)

### Step 1: Create Storage Buckets

In Supabase Dashboard → Storage, create buckets:
- `cover-letters` (private)
- `tailored-cvs` (private)
- `excel-reports` (private)
- `user-cvs` (private)

### Step 2: Set Storage Policies

For each bucket, add RLS policies:

```sql
-- Allow authenticated users to upload their own files
CREATE POLICY "Users can upload their own files"
ON storage.objects FOR INSERT
TO authenticated
WITH CHECK (
    bucket_id = 'cover-letters' AND
    auth.uid()::text = (storage.foldername(name))[1]
);

-- Allow users to read their own files
CREATE POLICY "Users can read their own files"
ON storage.objects FOR SELECT
TO authenticated
USING (
    bucket_id = 'cover-letters' AND
    auth.uid()::text = (storage.foldername(name))[1]
);
```

### Step 3: Create Storage Helper Module

Create `src/storage/supabase_storage.py`:

```python
"""Supabase Storage utilities."""

import logging
from pathlib import Path
from typing import Optional
from src.database.supabase_client import get_supabase

logger = logging.getLogger(__name__)


class SupabaseStorage:
    """Helper for Supabase Storage operations."""
    
    def __init__(self, user_id: str):
        """Initialize storage helper."""
        self.user_id = user_id
        self.supabase = get_supabase()
    
    def upload_cover_letter(
        self,
        job_id: str,
        file_path: str
    ) -> Optional[str]:
        """
        Upload cover letter to Supabase Storage.
        
        Returns:
            Public URL or None on error
        """
        try:
            path = Path(file_path)
            if not path.exists():
                logger.error(f"File not found: {file_path}")
                return None
            
            # Storage path: {user_id}/{job_id}/cover_letter.txt
            storage_path = f"{self.user_id}/{job_id}/{path.name}"
            
            with open(file_path, "rb") as f:
                self.supabase.storage.from_("cover-letters") \
                    .upload(storage_path, f, {"content-type": "text/plain"})
            
            # Get public URL (signed if bucket is private)
            url = self.supabase.storage.from_("cover-letters") \
                .get_public_url(storage_path)
            
            logger.info(f"✅ Uploaded cover letter to: {url}")
            return url
            
        except Exception as e:
            logger.error(f"Storage upload failed: {e}")
            return None
    
    def upload_excel_report(
        self,
        run_id: str,
        file_path: str
    ) -> Optional[str]:
        """Upload Excel report to Supabase Storage."""
        try:
            path = Path(file_path)
            storage_path = f"{self.user_id}/{run_id}/{path.name}"
            
            with open(file_path, "rb") as f:
                self.supabase.storage.from_("excel-reports") \
                    .upload(
                        storage_path,
                        f,
                        {"content-type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
                    )
            
            url = self.supabase.storage.from_("excel-reports") \
                .get_public_url(storage_path)
            
            logger.info(f"✅ Uploaded Excel report to: {url}")
            return url
            
        except Exception as e:
            logger.error(f"Excel upload failed: {e}")
            return None
```

### Step 4: Update Document Generation Tools

Modify `src/tools/generation_tools.py`:

```python
from src.storage.supabase_storage import SupabaseStorage

@tool
async def generate_documents_tool(jobs: List[Dict], cv_path: str, user_id: str) -> Dict:
    """Generate documents and upload to Supabase Storage."""
    
    storage = SupabaseStorage(user_id)
    generator = CoverLetterGenerator()
    
    for job in jobs:
        if job.get("match_score", 0) > 75:
            # Generate cover letter locally first
            result = await generator.generate(job, cv_path)
            
            # Upload to Supabase Storage
            if result["cover_letter_path"]:
                url = storage.upload_cover_letter(
                    job["job_id"],
                    result["cover_letter_path"]
                )
                
                # Update job record with storage URL
                job["cover_letter_path"] = url
    
    return {"documents_generated": len([j for j in jobs if "cover_letter_path" in j])}
```

---

## Phase 3: Authentication (Week 3)

### Step 1: Enable Email Auth in Supabase

1. Go to Authentication → Providers
2. Enable Email provider
3. Configure email templates

### Step 2: Create Auth Middleware

Create `src/auth/middleware.py`:

```python
"""Authentication middleware using Supabase Auth."""

from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from src.database.supabase_client import get_supabase

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security)
) -> dict:
    """
    Verify JWT token and return user.
    
    Raises:
        HTTPException: If token is invalid
    """
    token = credentials.credentials
    supabase = get_supabase()
    
    try:
        # Verify token with Supabase
        user = supabase.auth.get_user(token)
        return user.user
        
    except Exception as e:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )
```

### Step 3: Protect API Endpoints

Update `src/api/main.py`:

```python
from src.auth.middleware import get_current_user
from fastapi import Depends

@app.get("/api/jobs")
async def list_jobs(
    current_user: dict = Depends(get_current_user),
    limit: int = 100
):
    """List jobs for authenticated user."""
    user_id = current_user["id"]
    
    supabase = get_db()
    response = supabase.table("jobs") \
        .select("*") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .limit(limit) \
        .execute()
    
    return response.data
```

### Step 4: Frontend Auth Integration

Update `frontend/.env`:
```bash
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your-anon-key
```

Install Supabase client:
```bash
cd frontend
npm install @supabase/supabase-js
```

Create `frontend/src/lib/supabase.ts`:
```typescript
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY

export const supabase = createClient(supabaseUrl, supabaseAnonKey)
```

---

## Phase 4: Real-time Updates (Week 4)

### Step 1: Subscribe to Database Changes

In frontend, replace WebSocket with Supabase Realtime:

```typescript
import { supabase } from '../lib/supabase'

// Subscribe to job insertions
const channel = supabase
  .channel('jobs-changes')
  .on(
    'postgres_changes',
    {
      event: 'INSERT',
      schema: 'public',
      table: 'jobs'
    },
    (payload) => {
      console.log('New job added:', payload.new)
      // Update UI
    }
  )
  .subscribe()

// Cleanup
channel.unsubscribe()
```

---

## Migration Checklist

- [ ] Install Supabase Python client
- [ ] Add Supabase credentials to .env
- [ ] Create database schema in Supabase
- [ ] Create storage buckets
- [ ] Migrate deduplication module
- [ ] Update API endpoints to use Supabase
- [ ] Create storage helper module
- [ ] Update document generation tools
- [ ] Implement authentication middleware
- [ ] Protect API endpoints with auth
- [ ] Add frontend auth integration
- [ ] Replace WebSocket with Realtime
- [ ] Test end-to-end flow
- [ ] Migrate existing SQLite data (if any)
- [ ] Update deployment configuration

---

## Cost Estimates

**Supabase Free Tier:**
- 500 MB database storage
- 1 GB file storage
- 50,000 monthly active users
- 2 GB bandwidth

**Pro Tier ($25/month):**
- 8 GB database storage
- 100 GB file storage
- 100,000 monthly active users
- 250 GB bandwidth

---

## Rollback Plan

If migration fails:
1. Keep SQLite files as backup
2. Environment variable switch: `USE_SUPABASE=false`
3. Conditional imports based on config
4. Gradual migration (run both in parallel)

---

## Next Steps

1. Complete Phase 1 (Database)
2. Test thoroughly
3. Move to Phase 2 (Storage)
4. Add authentication
5. Enable real-time features
6. Deploy to production
