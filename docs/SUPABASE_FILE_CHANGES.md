# Supabase Migration - File Change Checklist

## 📁 Files That Need to Change

### **Critical Changes (Must Do)**

#### 1. Database Layer

**Delete/Archive:**
- ❌ `data/jobs.db` (SQLite database file)

**Create New:**
- 🆕 `src/database/__init__.py`
- 🆕 `src/database/supabase_client.py` (Supabase connection singleton)
- 🆕 `src/database/models.py` (Pydantic models for type safety)

**Modify:**
- ✏️ `src/api/main.py`
  - Replace `import sqlite3` → `from src.database.supabase_client import get_supabase`
  - Replace `get_db_connection()` → `get_db()`
  - Update all 23 database queries to Supabase syntax
  - Lines affected: 12, 129, 133, 138, 235, 339, 408, 459, 493, 519, 560, 614, 676, 735, 761, 779, 827, 860, 889, 921, 970

- ✏️ `src/storage/deduplication.py`
  - Replace `import sqlite3` → Supabase queries
  - Update `__init__()` to accept `user_id` parameter
  - Rewrite `filter_duplicates()` method
  - Rewrite `get_stats()` method
  - Lines affected: 7, 34, 66, 102, 109

- ✏️ `src/config/settings.py`
  - Add Supabase configuration
  - Lines: 70-95 (add new SupabaseConfig class)

**Line Count:** ~500 lines modified

---

#### 2. File Storage Layer

**Create New:**
- 🆕 `src/storage/supabase_storage.py` (Storage helper class)

**Modify:**
- ✏️ `src/storage/excel_builder.py`
  - Keep local generation, add Supabase upload
  - Update `build_report()` to return URL instead of path
  - Lines affected: 39-47, 92-93

- ✏️ `src/generation/cover_letter_generator.py`
  - Add Supabase upload after generation
  - Update return value to URL
  - Lines affected: ~50-80 (generation logic)

- ✏️ `src/generation/cv_tailor.py`
  - Add Supabase upload for tailored CVs
  - Lines affected: 53-64

- ✏️ `src/tools/generation_tools.py`
  - Import SupabaseStorage
  - Upload generated documents
  - Lines affected: 95-99

- ✏️ `src/tools/storage_tools.py`
  - Update `build_excel_tool`
  - Upload to Supabase after local build
  - Lines affected: 88-110

**Optional (if replacing Google Drive):**
- ❌ `src/storage/google_drive.py` (can delete)
- ❌ `src/tools/storage_tools.py` - Remove `upload_to_drive_tool`

**Line Count:** ~300 lines modified

---

#### 3. Authentication Layer

**Create New:**
- 🆕 `src/auth/__init__.py`
- 🆕 `src/auth/middleware.py` (JWT verification middleware)
- 🆕 `src/auth/decorators.py` (Auth decorators)
- 🆕 `src/auth/models.py` (User models)

**Modify:**
- ✏️ `src/api/main.py`
  - Import auth middleware
  - Add `Depends(get_current_user)` to all endpoints
  - Add `/api/auth/login` and `/api/auth/signup` endpoints
  - Lines: Add ~100 new lines

- ✏️ All tool files to accept `user_id` parameter:
  - `src/tools/scraper_tools.py`
  - `src/tools/matching_tool.py`
  - `src/tools/generation_tools.py`
  - `src/tools/storage_tools.py`
  - `src/tools/notification_tool.py`

**Frontend:**
- 🆕 `frontend/src/lib/supabase.ts`
- 🆕 `frontend/src/contexts/AuthContext.tsx`
- 🆕 `frontend/src/pages/Login.tsx`
- 🆕 `frontend/src/pages/Signup.tsx`
- 🆕 `frontend/src/components/ProtectedRoute.tsx`
- ✏️ `frontend/src/api/client.ts` (add auth token to requests)
- ✏️ `frontend/src/App.tsx` (wrap with AuthProvider)

**Line Count:** ~600 lines (new + modified)

---

#### 4. Real-time Updates

**Modify:**
- ✏️ `src/api/main.py`
  - Remove WebSocket endpoint `/ws`
  - Remove `websocket_connections` list
  - Remove `broadcast_to_websockets()` function
  - Lines to delete: ~150-220

**Frontend:**
- ✏️ `frontend/src/pages/JobSearch.tsx`
  - Replace WebSocket with Supabase Realtime
  - Lines affected: 50-100

- ✏️ `frontend/src/pages/Dashboard.tsx`
  - Add real-time subscriptions
  - Lines affected: 30-60

**Line Count:** ~200 lines modified, ~70 lines deleted

---

### **Environment Configuration**

**Modify:**
- ✏️ `.env`
  ```bash
  # Add these lines:
  SUPABASE_URL=https://xxxxx.supabase.co
  SUPABASE_ANON_KEY=eyJhbG...
  SUPABASE_SERVICE_ROLE_KEY=eyJhbG...
  ```

- ✏️ `.env.example`
  ```bash
  # Add Supabase template
  ```

- ✏️ `requirements.txt`
  ```
  # Add:
  supabase==2.4.0
  postgrest-py==0.16.0
  ```

- ✏️ `frontend/.env`
  ```bash
  VITE_SUPABASE_URL=https://xxxxx.supabase.co
  VITE_SUPABASE_ANON_KEY=eyJhbG...
  ```

- ✏️ `frontend/package.json`
  ```json
  "dependencies": {
    "@supabase/supabase-js": "^2.39.0"
  }
  ```

---

### **Summary Statistics**

| Category | New Files | Modified Files | Deleted Files | Lines Changed |
|----------|-----------|----------------|---------------|---------------|
| Database | 3 | 3 | 1 | ~500 |
| Storage | 1 | 5 | 1* | ~300 |
| Auth | 4 | 10 | 0 | ~600 |
| Realtime | 0 | 3 | 0 | ~200 |
| Config | 0 | 5 | 0 | ~20 |
| **Total** | **8** | **26** | **2** | **~1,620** |

*Google Drive file deletion is optional

---

## 🔄 Migration Order (Recommended)

### Week 1: Database Foundation
1. Create Supabase project
2. Run SQL schema
3. Install dependencies
4. Create `supabase_client.py`
5. Migrate `deduplication.py` (5 queries)
6. Migrate 5 simple API endpoints
7. Test thoroughly

### Week 2: Complete Database Migration
8. Migrate remaining API endpoints (18 queries)
9. Update all tools to use Supabase
10. Run integration tests
11. Export/import existing SQLite data

### Week 3: Storage & Auth
12. Create storage buckets
13. Create `supabase_storage.py`
14. Update document generation tools
15. Implement auth middleware
16. Protect API endpoints
17. Add frontend auth UI

### Week 4: Real-time & Cleanup
18. Replace WebSocket with Realtime
19. Test all features end-to-end
20. Remove Google Drive (optional)
21. Update documentation
22. Deploy to production

---

## 🧪 Testing Checklist

After each phase, test:

**Database:**
- [ ] Jobs are saved correctly
- [ ] Deduplication works
- [ ] Match scores are stored
- [ ] CRM fields update
- [ ] Salary parsing works

**Storage:**
- [ ] Files upload successfully
- [ ] URLs are publicly accessible
- [ ] File permissions work
- [ ] Multiple uploads don't conflict

**Auth:**
- [ ] Users can sign up
- [ ] Users can log in
- [ ] Protected routes require auth
- [ ] RLS policies work
- [ ] Users only see their own data

**Realtime:**
- [ ] New jobs appear instantly
- [ ] Progress updates work
- [ ] Multiple tabs stay in sync
- [ ] Reconnection works

---

## 📋 Pre-Migration Backup

Before starting migration:

```bash
# Backup SQLite database
cp data/jobs.db data/jobs.db.backup_$(date +%Y%m%d)

# Backup output files
tar -czf output_backup_$(date +%Y%m%d).tar.gz output/

# Export data to CSV
sqlite3 data/jobs.db ".mode csv" ".output jobs_export.csv" "SELECT * FROM jobs"
sqlite3 data/jobs.db ".mode csv" ".output agent_runs_export.csv" "SELECT * FROM agent_runs"

# Commit current state
git add .
git commit -m "Pre-Supabase migration backup"
git tag migration-backup-$(date +%Y%m%d)
```

---

## 🚨 Rollback Instructions

If migration fails:

```bash
# 1. Restore SQLite database
cp data/jobs.db.backup_YYYYMMDD data/jobs.db

# 2. Checkout previous version
git checkout migration-backup-YYYYMMDD

# 3. Remove Supabase dependencies
pip uninstall supabase postgrest-py

# 4. Restore .env
git checkout .env

# 5. Restart services
./start.sh
```

---

## 💡 Pro Tips

1. **Use feature flags** to toggle between SQLite and Supabase during migration
2. **Run both in parallel** initially to verify data consistency
3. **Migrate one table at a time** rather than all at once
4. **Test with production data volume** to catch performance issues
5. **Monitor Supabase dashboard** for slow queries and optimize indexes

---

## 📞 Support Resources

- **Supabase Discord:** https://discord.supabase.com
- **Documentation:** https://supabase.com/docs
- **GitHub Issues:** https://github.com/supabase/supabase/issues
- **Python Client Docs:** https://supabase.com/docs/reference/python/introduction

---

**Ready to start?** Begin with the [Migration Guide](./SUPABASE_MIGRATION_GUIDE.md)
