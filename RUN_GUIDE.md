# 🚀 SurfaceAI - VS Code Terminal Run Guide

## ✅ Dependencies Installed Successfully

Both frontend and backend dependencies are now installed and ready to run.

---

## 📋 How to Run SurfaceAI from VS Code

### **Method 1: Two Separate Terminals (Recommended)**

#### **Step 1: Start Backend Server**

1. **Open a new terminal** in VS Code:
   - Press `` Ctrl + Shift + ` `` (backtick)
   - Or: `Terminal` → `New Terminal`

2. **Run these commands:**
   ```powershell
   cd backend
   .\venv\Scripts\Activate.ps1
   python main.py
   ```

3. **Expected Output:**
   ```
   INFO:     Started server process [XXXX]
   INFO:     Waiting for application startup.
   INFO:     Application startup complete.
   INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
   ```

4. **Verify Backend:**
   - Open browser: http://localhost:8000
   - API Docs: http://localhost:8000/api/docs

**✅ Keep this terminal running!**

---

#### **Step 2: Start Frontend Server**

1. **Open a SECOND terminal** in VS Code:
   - Press `` Ctrl + Shift + ` `` again
   - Or: Click the `+` icon in terminal panel

2. **Run these commands:**
   ```powershell
   cd frontend
   npm run dev
   ```

3. **Expected Output:**
   ```
   > surfaceai-frontend@1.0.0 dev
   > next dev

   ▲ Next.js 14.1.0
   - Local:        http://localhost:3000
   - Ready in 2.5s
   ```

4. **Open the Application:**
   - Browser will auto-open, or visit: http://localhost:3000

**✅ Keep this terminal running too!**

---

### **Method 2: Using VS Code Split Terminals**

1. **Open first terminal** and start backend:
   ```powershell
   cd backend
   .\venv\Scripts\Activate.ps1
   python main.py
   ```

2. **Split the terminal:**
   - Click the split icon in terminal panel
   - Or press: `Ctrl + Shift + 5`

3. **In the second split**, start frontend:
   ```powershell
   cd frontend
   npm run dev
   ```

---

## 🎯 Quick Commands Cheat Sheet

### Backend Commands
```powershell
# Navigate to backend
cd backend

# Activate virtual environment (Windows)
.\venv\Scripts\Activate.ps1

# Start server
python main.py

# Alternative: Run with uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Deactivate virtual environment (when done)
deactivate
```

### Frontend Commands
```powershell
# Navigate to frontend
cd frontend

# Start development server
npm run dev

# Build for production
npm run build

# Start production server (after build)
npm start

# Run linter
npm run lint
```

---

## 🌐 Access Points

Once both servers are running:

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend App** | http://localhost:3000 | Main SurfaceAI dashboard |
| **Backend API** | http://localhost:8000 | REST API server |
| **API Docs** | http://localhost:8000/api/docs | Interactive Swagger UI |
| **Health Check** | http://localhost:8000/health | Backend health status |

---

## 🧪 Test Your Setup

### 1. Test Backend
```powershell
# In a new terminal
curl http://localhost:8000/health
```

Expected response:
```json
{"status":"healthy","service":"SurfaceAI Backend"}
```

### 2. Test Frontend
- Open http://localhost:3000
- Enter domain: `example.com`
- Click "Start Scan"
- Watch the real-time progress

---

## 🛑 How to Stop the Servers

### Stop Backend:
- In the backend terminal, press: `Ctrl + C`
- Type: `deactivate` (to exit virtual environment)

### Stop Frontend:
- In the frontend terminal, press: `Ctrl + C`
- Confirm with: `Y` if prompted

---

## 🔧 Troubleshooting

### Backend Issues

**Issue: "venv\Scripts\Activate.ps1 cannot be loaded"**
```powershell
# Run this in PowerShell as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Issue: Port 8000 already in use**
```powershell
# Find and kill process on port 8000
netstat -ano | findstr :8000
taskkill /PID <PID_NUMBER> /F
```

**Issue: Module not found**
```powershell
# Reinstall dependencies
cd backend
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

### Frontend Issues

**Issue: Port 3000 already in use**
```powershell
# Use different port
npm run dev -- -p 3001
```

**Issue: Module not found**
```powershell
# Clear cache and reinstall
cd frontend
Remove-Item -Recurse -Force node_modules
Remove-Item -Force package-lock.json
npm install
```

**Issue: Connection to backend fails**
- Ensure backend is running on port 8000
- Check CORS settings in backend/main.py
- Verify .env.local has correct API URL

---

## 🎬 Complete Startup Sequence

Copy and paste these commands for quick startup:

**Terminal 1 (Backend):**
```powershell
cd backend; .\venv\Scripts\Activate.ps1; python main.py
```

**Terminal 2 (Frontend):**
```powershell
cd frontend; npm run dev
```

Then open: http://localhost:3000

---

## 📝 Development Workflow

### Making Backend Changes
1. Edit files in `backend/` directory
2. Server auto-reloads (uvicorn --reload)
3. Test at http://localhost:8000/api/docs

### Making Frontend Changes
1. Edit files in `frontend/src/` directory
2. Next.js hot-reloads automatically
3. Changes appear instantly in browser

---

## 🎓 VS Code Tips

### Useful Keyboard Shortcuts
- **New Terminal**: `` Ctrl + Shift + ` ``
- **Split Terminal**: `Ctrl + Shift + 5`
- **Toggle Terminal**: `` Ctrl + ` ``
- **Kill Terminal**: Click trash icon or `exit`

### Terminal Panel Features
- **Multiple tabs**: Create separate terminals
- **Split view**: Run both servers side-by-side
- **Rename terminal**: Right-click → Rename
- **Color coding**: Identify terminals easily

---

## 🚀 Quick Start (Copy-Paste Ready)

Open VS Code, then:

**Option A: Sequential Commands**
```powershell
# Terminal 1
cd backend
.\venv\Scripts\Activate.ps1
python main.py

# Terminal 2 (new terminal)
cd frontend
npm run dev
```

**Option B: One-Line Commands**
```powershell
# Terminal 1
cd backend; .\venv\Scripts\Activate.ps1; python main.py

# Terminal 2
cd frontend; npm run dev
```

---

## ✅ Verification Checklist

- [ ] Backend terminal shows "Uvicorn running on http://0.0.0.0:8000"
- [ ] Frontend terminal shows "Local: http://localhost:3000"
- [ ] Can access http://localhost:3000 in browser
- [ ] Can access http://localhost:8000/api/docs in browser
- [ ] Test scan works (enter example.com and click "Start Scan")

---

## 🎉 You're Ready!

Both servers are now running. You can:
- Access the app at http://localhost:3000
- View API docs at http://localhost:8000/api/docs
- Start scanning domains for subdomain enumeration

**Happy Scanning! 🔍**

---

## 📚 Additional Resources

- [README.md](README.md) - Full project documentation
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) - API reference
- [ARCHITECTURE.md](ARCHITECTURE.md) - System design
- [QUICKSTART.md](QUICKSTART.md) - Quick setup guide

---

**Project:** SurfaceAI v1.0.0  
**Author:** Bhavya Manvar  
**Date:** February 19, 2026
