# Quick Start Guide - AutoApply AI Agent with Frontend

This guide will help you get the complete AutoApply AI Agent system (backend + frontend) up and running.

## 📋 Prerequisites

- **Python 3.11+** with pip
- **Node.js 18+** with npm
- **OpenAI API key** (or Groq API key)
- **Gmail account** (for email notifications)

## 🚀 Installation Steps

### 1. Clone and Setup Backend

```bash
# Clone the repository
git clone <your-repo-url>
cd ai-job-analysis

# Create Python virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install
```

### 2. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and add your API keys
nano .env  # or use your preferred editor
```

Required variables:
```bash
OPENAI_API_KEY=sk-...
AI_PROVIDER=openai  # or "groq"
LLM_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-small

# Email (optional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_RECIPIENT=your-email@gmail.com
```

### 3. Setup Frontend

```bash
# Navigate to frontend directory
cd frontend

# Run setup script
chmod +x setup.sh
./setup.sh

# Or manually:
npm install
cp .env.example .env
```

### 4. Prepare Your CV

```bash
# Edit sample_cv.txt with your actual CV
cd ..
nano sample_cv.txt
```

## 🎬 Running the Application

### Terminal 1: Start Backend API Server

```bash
# Make sure you're in the project root and venv is activated
cd /path/to/ai-job-analysis
source venv/bin/activate

# Start FastAPI server
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

Test API: Open http://localhost:8000 in your browser

### Terminal 2: Start Frontend Dev Server

```bash
# Navigate to frontend directory
cd /path/to/ai-job-analysis/frontend

# Start Vite dev server
npm run dev
```

You should see:
```
VITE v5.1.0  ready in 500 ms

➜  Local:   http://localhost:3000/
➜  Network: use --host to expose
```

### 3. Open the Application

Open your browser and navigate to:
```
http://localhost:3000
```

## 🎯 Using the Application

### 1. **Dashboard**
- View overview of all scraped jobs
- See statistics and charts
- Monitor recent activity

### 2. **Job Search**
- Click "Job Search" in sidebar
- Enter job keywords (e.g., "Data Scientist")
- Enter location (e.g., "Remote", "London")
- Click "Start Job Search"
- Watch real-time progress
- Wait for completion (usually 2-5 minutes)

### 3. **Applications**
- View all scraped jobs
- Filter by status, score, or search
- Click a job to see details
- Mark jobs as applied
- Update job status
- View generated documents

### 4. **Agent Analytics**
- Monitor agent performance
- View API usage and costs
- See success rates
- Analyze tool usage
- Track runtime statistics

## 🔧 Common Tasks

### Run a One-Time Job Search (CLI)

```bash
# Without frontend, using Python directly
python -m src.main
```

### Schedule Automatic Runs

```bash
# Run agent every 8 hours
python -m src.main --schedule
```

### Check Database

```bash
# SQLite database is created at: data/jobs.db
sqlite3 data/jobs.db

# View jobs
SELECT * FROM jobs LIMIT 10;

# View runs
SELECT * FROM agent_runs ORDER BY started_at DESC LIMIT 10;
```

### View Logs

```bash
# Logs are in the logs/ directory
tail -f logs/autoapply_YYYYMMDD.log
```

## 📊 API Endpoints

Once the backend is running, visit:
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## 🐛 Troubleshooting

### Backend Issues

**Problem:** `ModuleNotFoundError`
```bash
# Solution: Make sure venv is activated and dependencies installed
source venv/bin/activate
pip install -r requirements.txt
```

**Problem:** `OpenAI API error`
```bash
# Solution: Check your API key in .env
cat .env | grep OPENAI_API_KEY
```

**Problem:** Port 8000 already in use
```bash
# Solution: Use a different port
uvicorn src.api.main:app --reload --port 8001

# Update frontend .env
# VITE_API_URL=http://localhost:8001
```

### Frontend Issues

**Problem:** Cannot connect to backend
```bash
# Solution: Ensure backend is running on port 8000
curl http://localhost:8000/health

# Check frontend .env
cat frontend/.env
```

**Problem:** `npm install` fails
```bash
# Solution: Clear npm cache and retry
rm -rf node_modules package-lock.json
npm cache clean --force
npm install
```

**Problem:** Build errors
```bash
# Solution: Ensure Node.js 18+ is installed
node -v  # Should be v18 or higher

# Update Node.js if needed
# Visit: https://nodejs.org/
```

### General Issues

**Problem:** Playwright browser download fails
```bash
# Solution: Manual installation
playwright install chromium
```

**Problem:** Jobs not being scraped
```bash
# Check scraper config
cat config/scraper_config.yaml

# Check logs
tail -f logs/autoapply_*.log
```

**Problem:** No jobs in database
```bash
# Run a test search
curl -X POST http://localhost:8000/api/jobs/search \
  -H "Content-Type: application/json" \
  -d '{"keywords": "Software Engineer", "location": "Remote"}'
```

## 📁 Project Structure

```
ai-job-analysis/
├── frontend/              # React frontend
│   ├── src/
│   │   ├── api/          # API client
│   │   ├── components/   # React components
│   │   ├── pages/        # Page components
│   │   └── lib/          # Utilities
│   ├── package.json
│   └── vite.config.ts
├── src/
│   ├── api/              # FastAPI backend
│   │   └── main.py       # API server
│   ├── agents/           # LangChain agents
│   ├── scrapers/         # Job board scrapers
│   ├── matching/         # AI matching engine
│   └── generation/       # Document generation
├── data/                 # SQLite database
├── logs/                 # Application logs
├── output/               # Generated documents
├── requirements.txt      # Python dependencies
└── README.md
```

## 🎓 Next Steps

1. **Customize Your CV**: Edit `sample_cv.txt` with your real experience
2. **Configure Scrapers**: Edit `config/scraper_config.yaml`
3. **Set Email Alerts**: Configure SMTP settings in `.env`
4. **Run Scheduled Jobs**: Start the scheduler with `--schedule` flag
5. **Explore API**: Visit http://localhost:8000/docs

## 📚 Additional Resources

- **Frontend Documentation**: `FRONTEND_DOCUMENTATION.md`
- **Architecture Guide**: `ARCHITECTURE.md`
- **Development Guide**: `DEVELOPMENT.md`
- **API Documentation**: http://localhost:8000/docs (when running)

## 🆘 Getting Help

- Create an issue on GitHub
- Check existing issues for solutions
- Review logs in `logs/` directory
- Enable verbose logging in settings

## 🎉 Success!

If you see:
- ✅ Backend API running on port 8000
- ✅ Frontend app running on port 3000
- ✅ No errors in browser console
- ✅ Can start a job search
- ✅ Jobs appear in the Applications page

**Congratulations! Your AutoApply AI Agent is ready to use!** 🚀

---

**Happy Job Hunting!** 🎯
