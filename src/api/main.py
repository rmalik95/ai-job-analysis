"""
FastAPI backend server for AutoApply AI Agent.
Provides REST API endpoints for the frontend.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pathlib import Path
import json
import sqlite3

from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.agents.orchestrator import AutoApplyAgent
from src.config.settings import Settings
from src.utils.logging_config import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="AutoApply AI Agent API",
    description="REST API for AI-powered job application automation",
    version="2.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state for tracking runs
active_runs: Dict[str, Dict] = {}
run_history: List[Dict] = []
websocket_connections: List[WebSocket] = []


# ============================================================================
# Pydantic Models
# ============================================================================

class JobSearchRequest(BaseModel):
    """Request model for job search."""
    keywords: str = Field(..., description="Job search keywords")
    location: str = Field(default="Remote", description="Job location")
    cv_path: Optional[str] = Field(default="sample_cv.txt", description="Path to CV file")
    generate_documents: bool = Field(default=True, description="Generate cover letters and tailored CVs")
    send_email: bool = Field(default=False, description="Send email digest after completion")


class AgentRunResponse(BaseModel):
    """Response model for agent run."""
    run_id: str
    status: str
    message: str
    started_at: datetime


class JobApplication(BaseModel):
    """Job application model."""
    id: Optional[int] = None
    title: str
    company: str
    location: str
    source: str
    url: str
    description: str
    match_score: Optional[float] = None
    cover_letter_path: Optional[str] = None
    cv_path: Optional[str] = None
    applied: bool = False
    applied_at: Optional[datetime] = None
    scraped_at: datetime
    status: str = "pending"  # pending, shortlisted, applied, rejected
    
    # Salary Intelligence fields
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: str = "GBP"
    salary_raw: Optional[str] = None
    
    # Application Tracking CRM fields
    application_status: str = "new"  # new, applied, interviewing, offer, rejected, accepted
    interview_date: Optional[datetime] = None
    notes: Optional[str] = None
    last_updated: Optional[datetime] = None


class DashboardStats(BaseModel):
    """Dashboard statistics model."""
    total_jobs_scraped: int
    total_applications: int
    high_match_jobs: int
    documents_generated: int
    avg_match_score: float
    scraper_stats: Dict[str, int]
    recent_activity: List[Dict]


class AgentStats(BaseModel):
    """Agent usage statistics."""
    total_runs: int
    successful_runs: int
    failed_runs: int
    total_runtime_seconds: float
    avg_runtime_seconds: float
    total_api_calls: int
    total_tokens_used: int
    last_run_at: Optional[datetime]
    tools_usage: Dict[str, int]
    api_costs: Dict[str, float]


# ============================================================================
# Helper Functions
# ============================================================================

def get_db_connection():
    """Get SQLite database connection."""
    db_path = Path("data/jobs.db")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(db_path))


def init_database():
    """Initialize database tables if they don't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Jobs table (extended from deduplication)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            source TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            description TEXT,
            match_score REAL,
            cover_letter_path TEXT,
            cv_path TEXT,
            applied BOOLEAN DEFAULT 0,
            applied_at TIMESTAMP,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'pending',
            url_hash TEXT UNIQUE,
            
            salary_min REAL,
            salary_max REAL,
            salary_currency TEXT DEFAULT 'GBP',
            salary_raw TEXT,
            
            application_status TEXT DEFAULT 'new',
            interview_date TIMESTAMP,
            notes TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Agent runs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS agent_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL,
            keywords TEXT,
            location TEXT,
            started_at TIMESTAMP NOT NULL,
            completed_at TIMESTAMP,
            runtime_seconds REAL,
            jobs_scraped INTEGER DEFAULT 0,
            jobs_matched INTEGER DEFAULT 0,
            documents_generated INTEGER DEFAULT 0,
            api_calls INTEGER DEFAULT 0,
            tokens_used INTEGER DEFAULT 0,
            error_message TEXT,
            result_json TEXT
        )
    """)
    
    # API usage tracking
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS api_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            api_name TEXT NOT NULL,
            model TEXT,
            tokens_used INTEGER DEFAULT 0,
            cost_usd REAL DEFAULT 0.0,
            run_id TEXT,
            FOREIGN KEY (run_id) REFERENCES agent_runs(run_id)
        )
    """)
    
    conn.commit()
    conn.close()


async def broadcast_to_websockets(message: Dict):
    """Broadcast message to all connected WebSocket clients."""
    disconnected = []
    for ws in websocket_connections:
        try:
            await ws.send_json(message)
        except:
            disconnected.append(ws)
    
    # Clean up disconnected clients
    for ws in disconnected:
        websocket_connections.remove(ws)


def save_jobs_to_database(jobs: List[Dict]):
    """
    Save jobs to the database with salary parsing.
    
    Args:
        jobs: List of job dictionaries with match scores and paths
    """
    from src.utils.salary_parser import SalaryParser
    import hashlib
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    saved_count = 0
    for job in jobs:
        try:
            # Parse salary
            salary_data = SalaryParser.parse(job.get("salary"))
            
            # Create URL hash to prevent duplicates
            url_hash = hashlib.md5(job.get("url", job.get("job_url", "")).encode()).hexdigest()
            
            # Insert or update job
            cursor.execute("""
                INSERT OR REPLACE INTO jobs (
                    title, company, location, source, url, description,
                    match_score, cover_letter_path, cv_path,
                    salary_min, salary_max, salary_currency, salary_raw,
                    url_hash, scraped_at, last_updated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.get("title"),
                job.get("company"),
                job.get("location"),
                job.get("source", job.get("job_board")),
                job.get("url", job.get("job_url")),
                job.get("description"),
                job.get("match_score"),
                job.get("cover_letter_path"),
                job.get("cv_path"),
                salary_data.get("salary_min"),
                salary_data.get("salary_max"),
                salary_data.get("salary_currency"),
                salary_data.get("salary_raw"),
                url_hash,
                datetime.now(),
                datetime.now()
            ))
            saved_count += 1
        except Exception as e:
            logger.error(f"Failed to save job {job.get('title', 'Unknown')}: {str(e)}")
            continue
    
    conn.commit()
    conn.close()
    
    logger.info(f"Saved {saved_count} jobs to database")
    return saved_count



# ============================================================================
# API Endpoints
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_database()
    logger.info("FastAPI server started - AutoApply AI Agent API v2.0")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "AutoApply AI Agent API",
        "version": "2.0.0",
        "status": "active",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_runs": len(active_runs)
    }


@app.post("/api/jobs/search", response_model=AgentRunResponse)
async def start_job_search(request: JobSearchRequest, background_tasks: BackgroundTasks):
    """
    Start a new job search using the AI agent.
    Runs asynchronously in the background.
    """
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Create run record
    run_data = {
        "run_id": run_id,
        "status": "running",
        "started_at": datetime.now(),
        "keywords": request.keywords,
        "location": request.location,
        "progress": 0
    }
    
    active_runs[run_id] = run_data
    
    # Save to database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO agent_runs (run_id, status, keywords, location, started_at)
        VALUES (?, ?, ?, ?, ?)
    """, (run_id, "running", request.keywords, request.location, datetime.now()))
    conn.commit()
    conn.close()
    
    # Run agent in background
    background_tasks.add_task(
        execute_agent_run,
        run_id,
        request.keywords,
        request.location,
        request.cv_path,
        request.generate_documents,
        request.send_email
    )
    
    return AgentRunResponse(
        run_id=run_id,
        status="running",
        message="Job search started successfully",
        started_at=run_data["started_at"]
    )


async def execute_agent_run(
    run_id: str,
    keywords: str,
    location: str,
    cv_path: str,
    generate_documents: bool,
    send_email: bool
):
    """Execute the agent run in background."""
    start_time = datetime.now()
    
    try:
        # Broadcast start
        await broadcast_to_websockets({
            "type": "run_update",
            "run_id": run_id,
            "status": "running",
            "progress": 0,
            "message": "Starting job search..."
        })
        
        # Initialize agent
        agent = AutoApplyAgent()
        
        # Run pipeline
        result = await agent.run_pipeline(
            keywords=keywords,
            location=location,
            cv_path=cv_path
        )
        
        # Save matched jobs to database with salary parsing
        matched_jobs = result.get("matched_jobs", [])
        if matched_jobs:
            save_jobs_to_database(matched_jobs)
        
        # Calculate runtime
        end_time = datetime.now()
        runtime_seconds = (end_time - start_time).total_seconds()
        
        # Update database
        conn = get_db_connection()
        cursor = conn.cursor()
        
        stats = result.get("statistics", {})
        
        cursor.execute("""
            UPDATE agent_runs
            SET status = ?, completed_at = ?, runtime_seconds = ?,
                jobs_scraped = ?, jobs_matched = ?, documents_generated = ?,
                result_json = ?
            WHERE run_id = ?
        """, (
            result.get("status", "completed"),
            end_time,
            runtime_seconds,
            stats.get("jobs_scraped", 0),
            stats.get("jobs_matched", 0),
            stats.get("documents_generated", 0),
            json.dumps(result),
            run_id
        ))
        
        conn.commit()
        conn.close()
        
        # Update active runs
        if run_id in active_runs:
            active_runs[run_id].update({
                "status": "completed",
                "completed_at": end_time,
                "runtime_seconds": runtime_seconds,
                "result": result
            })
        
        # Add to history
        run_history.append(active_runs[run_id])
        
        # Broadcast completion
        await broadcast_to_websockets({
            "type": "run_complete",
            "run_id": run_id,
            "status": "completed",
            "progress": 100,
            "message": "Job search completed successfully",
            "stats": stats
        })
        
    except Exception as e:
        logger.error(f"Agent run {run_id} failed: {str(e)}", exc_info=True)
        
        # Update database with error
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE agent_runs
            SET status = ?, completed_at = ?, error_message = ?
            WHERE run_id = ?
        """, ("failed", datetime.now(), str(e), run_id))
        conn.commit()
        conn.close()
        
        # Update active runs
        if run_id in active_runs:
            active_runs[run_id].update({
                "status": "failed",
                "error": str(e)
            })
        
        # Broadcast error
        await broadcast_to_websockets({
            "type": "run_error",
            "run_id": run_id,
            "status": "failed",
            "message": f"Error: {str(e)}"
        })


@app.get("/api/runs/{run_id}")
async def get_run_status(run_id: str):
    """Get status of a specific run."""
    # Check active runs first
    if run_id in active_runs:
        return active_runs[run_id]
    
    # Check database
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM agent_runs WHERE run_id = ?", (run_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Run not found")
    
    return {
        "run_id": row[1],
        "status": row[2],
        "keywords": row[3],
        "location": row[4],
        "started_at": row[5],
        "completed_at": row[6],
        "runtime_seconds": row[7],
        "jobs_scraped": row[8],
        "jobs_matched": row[9],
        "documents_generated": row[10]
    }


@app.get("/api/runs")
async def list_runs(limit: int = 50, status: Optional[str] = None):
    """List all agent runs."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM agent_runs"
    params = []
    
    if status:
        query += " WHERE status = ?"
        params.append(status)
    
    query += " ORDER BY started_at DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "run_id": row[1],
            "status": row[2],
            "keywords": row[3],
            "location": row[4],
            "started_at": row[5],
            "completed_at": row[6],
            "runtime_seconds": row[7],
            "jobs_scraped": row[8],
            "jobs_matched": row[9],
            "documents_generated": row[10]
        }
        for row in rows
    ]


@app.get("/api/jobs", response_model=List[JobApplication])
async def list_jobs(
    limit: int = 100,
    status: Optional[str] = None,
    min_match_score: Optional[float] = None
):
    """List all scraped jobs."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM jobs WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    
    if min_match_score is not None:
        query += " AND match_score >= ?"
        params.append(min_match_score)
    
    query += " ORDER BY scraped_at DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    jobs = []
    for row in rows:
        jobs.append(JobApplication(
            id=row[0],
            title=row[1],
            company=row[2],
            location=row[3] or "N/A",
            source=row[4],
            url=row[5],
            description=row[6] or "",
            match_score=row[7],
            cover_letter_path=row[8],
            cv_path=row[9],
            applied=bool(row[10]),
            applied_at=row[11],
            scraped_at=row[12],
            status=row[13] or "pending",
            salary_min=row[15] if len(row) > 15 else None,
            salary_max=row[16] if len(row) > 16 else None,
            salary_currency=row[17] if len(row) > 17 else "GBP",
            salary_raw=row[18] if len(row) > 18 else None,
            application_status=row[19] if len(row) > 19 else "new",
            interview_date=row[20] if len(row) > 20 else None,
            notes=row[21] if len(row) > 21 else None,
            last_updated=row[22] if len(row) > 22 else None,
        ))
    
    return jobs


@app.get("/api/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """Get dashboard statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total jobs
    cursor.execute("SELECT COUNT(*) FROM jobs")
    total_jobs = cursor.fetchone()[0]
    
    # Applied jobs
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE applied = 1")
    total_applications = cursor.fetchone()[0]
    
    # High match jobs (>75 score)
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE match_score >= 75")
    high_match_jobs = cursor.fetchone()[0]
    
    # Documents generated
    cursor.execute("SELECT COUNT(*) FROM jobs WHERE cover_letter_path IS NOT NULL")
    documents_generated = cursor.fetchone()[0]
    
    # Average match score
    cursor.execute("SELECT AVG(match_score) FROM jobs WHERE match_score IS NOT NULL")
    avg_match = cursor.fetchone()[0] or 0.0
    
    # Scraper stats
    cursor.execute("SELECT source, COUNT(*) FROM jobs GROUP BY source")
    scraper_stats = {row[0]: row[1] for row in cursor.fetchall()}
    
    # Recent activity (last 10 runs)
    cursor.execute("""
        SELECT run_id, status, keywords, started_at, completed_at, jobs_scraped
        FROM agent_runs
        ORDER BY started_at DESC
        LIMIT 10
    """)
    recent_activity = [
        {
            "run_id": row[0],
            "status": row[1],
            "keywords": row[2],
            "started_at": row[3],
            "completed_at": row[4],
            "jobs_scraped": row[5]
        }
        for row in cursor.fetchall()
    ]
    
    conn.close()
    
    return DashboardStats(
        total_jobs_scraped=total_jobs,
        total_applications=total_applications,
        high_match_jobs=high_match_jobs,
        documents_generated=documents_generated,
        avg_match_score=round(avg_match, 2),
        scraper_stats=scraper_stats,
        recent_activity=recent_activity
    )


@app.get("/api/agent/stats", response_model=AgentStats)
async def get_agent_stats():
    """Get agent usage statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total runs
    cursor.execute("SELECT COUNT(*) FROM agent_runs")
    total_runs = cursor.fetchone()[0]
    
    # Successful runs
    cursor.execute("SELECT COUNT(*) FROM agent_runs WHERE status = 'completed'")
    successful_runs = cursor.fetchone()[0]
    
    # Failed runs
    cursor.execute("SELECT COUNT(*) FROM agent_runs WHERE status = 'failed'")
    failed_runs = cursor.fetchone()[0]
    
    # Total runtime
    cursor.execute("SELECT SUM(runtime_seconds) FROM agent_runs WHERE runtime_seconds IS NOT NULL")
    total_runtime = cursor.fetchone()[0] or 0.0
    
    # Average runtime
    avg_runtime = total_runtime / successful_runs if successful_runs > 0 else 0.0
    
    # API calls and tokens
    cursor.execute("SELECT SUM(api_calls), SUM(tokens_used) FROM agent_runs")
    row = cursor.fetchone()
    total_api_calls = row[0] or 0
    total_tokens = row[1] or 0
    
    # Last run
    cursor.execute("SELECT started_at FROM agent_runs ORDER BY started_at DESC LIMIT 1")
    last_run_row = cursor.fetchone()
    last_run_at = last_run_row[0] if last_run_row else None
    
    # API usage breakdown
    cursor.execute("SELECT api_name, COUNT(*), SUM(tokens_used), SUM(cost_usd) FROM api_usage GROUP BY api_name")
    api_usage = cursor.fetchall()
    
    tools_usage = {row[0]: row[1] for row in api_usage}
    api_costs = {row[0]: round(row[3] or 0.0, 4) for row in api_usage}
    
    conn.close()
    
    return AgentStats(
        total_runs=total_runs,
        successful_runs=successful_runs,
        failed_runs=failed_runs,
        total_runtime_seconds=round(total_runtime, 2),
        avg_runtime_seconds=round(avg_runtime, 2),
        total_api_calls=total_api_calls,
        total_tokens_used=total_tokens,
        last_run_at=last_run_at,
        tools_usage=tools_usage,
        api_costs=api_costs
    )


@app.post("/api/jobs/{job_id}/apply")
async def mark_job_applied(job_id: int):
    """Mark a job as applied."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE jobs
        SET applied = 1, applied_at = ?, status = 'applied'
        WHERE id = ?
    """, (datetime.now(), job_id))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    conn.commit()
    conn.close()
    
    return {"message": "Job marked as applied", "job_id": job_id}


@app.post("/api/jobs/{job_id}/status")
async def update_job_status(job_id: int, status: str):
    """Update job status (pending, shortlisted, applied, rejected)."""
    valid_statuses = ["pending", "shortlisted", "applied", "rejected"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    conn.commit()
    conn.close()
    
    return {"message": f"Job status updated to {status}", "job_id": job_id}


@app.get("/api/jobs/{job_id}/documents")
async def get_job_documents(job_id: int):
    """Get generated documents for a job."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT cover_letter_path, cv_path FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return {
        "job_id": job_id,
        "cover_letter_path": row[0],
        "cv_path": row[1],
        "has_documents": row[0] is not None or row[1] is not None
    }


# ============================================================================
# Salary Intelligence & Application Tracking CRM Endpoints
# ============================================================================

class SalaryUpdate(BaseModel):
    """Model for updating salary information."""
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: str = "GBP"
    salary_raw: Optional[str] = None


class InterviewUpdate(BaseModel):
    """Model for updating interview information."""
    interview_date: Optional[datetime] = None


class NotesUpdate(BaseModel):
    """Model for updating job notes."""
    notes: str


class ApplicationStatusUpdate(BaseModel):
    """Model for updating application status."""
    application_status: str  # new, applied, interviewing, offer, rejected, accepted


@app.patch("/api/jobs/{job_id}/salary")
async def update_job_salary(job_id: int, salary_data: SalaryUpdate):
    """Update salary information for a job."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE jobs
        SET salary_min = ?, salary_max = ?, salary_currency = ?, salary_raw = ?, last_updated = ?
        WHERE id = ?
    """, (
        salary_data.salary_min,
        salary_data.salary_max,
        salary_data.salary_currency,
        salary_data.salary_raw,
        datetime.now(),
        job_id
    ))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    conn.commit()
    conn.close()
    
    return {
        "message": "Salary information updated",
        "job_id": job_id,
        "salary_range": f"{salary_data.salary_currency} {salary_data.salary_min or 0}-{salary_data.salary_max or 0}"
    }


@app.patch("/api/jobs/{job_id}/interview")
async def update_job_interview(job_id: int, interview_data: InterviewUpdate):
    """Set or update interview date for a job."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE jobs
        SET interview_date = ?, application_status = CASE 
            WHEN application_status = 'new' OR application_status = 'applied' THEN 'interviewing'
            ELSE application_status
        END, last_updated = ?
        WHERE id = ?
    """, (interview_data.interview_date, datetime.now(), job_id))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    conn.commit()
    conn.close()
    
    return {
        "message": "Interview date updated",
        "job_id": job_id,
        "interview_date": interview_data.interview_date
    }


@app.patch("/api/jobs/{job_id}/notes")
async def update_job_notes(job_id: int, notes_data: NotesUpdate):
    """Add or update notes for a job."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE jobs
        SET notes = ?, last_updated = ?
        WHERE id = ?
    """, (notes_data.notes, datetime.now(), job_id))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    conn.commit()
    conn.close()
    
    return {
        "message": "Notes updated",
        "job_id": job_id
    }


@app.patch("/api/jobs/{job_id}/application-status")
async def update_application_status(job_id: int, status_data: ApplicationStatusUpdate):
    """Update application status (new, applied, interviewing, offer, rejected, accepted)."""
    valid_statuses = ["new", "applied", "interviewing", "offer", "rejected", "accepted"]
    if status_data.application_status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Update applied_at timestamp if status changes to 'applied'
    applied_at_update = ""
    params = [status_data.application_status, datetime.now()]
    
    if status_data.application_status == "applied":
        cursor.execute("""
            UPDATE jobs
            SET application_status = ?, applied = 1, applied_at = ?, last_updated = ?
            WHERE id = ?
        """, (status_data.application_status, datetime.now(), datetime.now(), job_id))
    else:
        cursor.execute("""
            UPDATE jobs
            SET application_status = ?, last_updated = ?
            WHERE id = ?
        """, (status_data.application_status, datetime.now(), job_id))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
    
    conn.commit()
    conn.close()
    
    return {
        "message": f"Application status updated to {status_data.application_status}",
        "job_id": job_id,
        "status": status_data.application_status
    }


@app.get("/api/jobs/filter")
async def filter_jobs(
    status: Optional[str] = None,
    application_status: Optional[str] = None,
    min_salary: Optional[float] = None,
    max_salary: Optional[float] = None,
    min_match_score: Optional[float] = None,
    source: Optional[str] = None,
    location: Optional[str] = None,
    limit: int = 100
):
    """
    Filter jobs by various criteria.
    Supports salary range, status, match score, source, and location filters.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM jobs WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = ?"
        params.append(status)
    
    if application_status:
        query += " AND application_status = ?"
        params.append(application_status)
    
    if min_salary is not None:
        query += " AND (salary_min >= ? OR salary_max >= ?)"
        params.extend([min_salary, min_salary])
    
    if max_salary is not None:
        query += " AND (salary_max <= ? OR salary_min <= ?)"
        params.extend([max_salary, max_salary])
    
    if min_match_score is not None:
        query += " AND match_score >= ?"
        params.append(min_match_score)
    
    if source:
        query += " AND source = ?"
        params.append(source)
    
    if location:
        query += " AND location LIKE ?"
        params.append(f"%{location}%")
    
    query += " ORDER BY scraped_at DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    jobs = []
    for row in rows:
        jobs.append({
            "id": row[0],
            "title": row[1],
            "company": row[2],
            "location": row[3],
            "source": row[4],
            "url": row[5],
            "description": row[6],
            "match_score": row[7],
            "cover_letter_path": row[8],
            "cv_path": row[9],
            "applied": bool(row[10]),
            "applied_at": row[11],
            "scraped_at": row[12],
            "status": row[13],
            "salary_min": row[15] if len(row) > 15 else None,
            "salary_max": row[16] if len(row) > 16 else None,
            "salary_currency": row[17] if len(row) > 17 else "GBP",
            "salary_raw": row[18] if len(row) > 18 else None,
            "application_status": row[19] if len(row) > 19 else "new",
            "interview_date": row[20] if len(row) > 20 else None,
            "notes": row[21] if len(row) > 21 else None,
            "last_updated": row[22] if len(row) > 22 else None,
        })
    
    return jobs


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates."""
    await websocket.accept()
    websocket_connections.append(websocket)
    
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            # Echo back for ping/pong
            await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
    except WebSocketDisconnect:
        websocket_connections.remove(websocket)
        logger.info("WebSocket client disconnected")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
