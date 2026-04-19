# SurfaceAI - Quick Start Guide

## Prerequisites Check

Before starting, ensure you have:
- ✅ Python 3.9 or higher
- ✅ Node.js 18 or higher
- ✅ npm or yarn package manager

Check versions:
```bash
python --version
node --version
npm --version
```

---

## Step-by-Step Installation

### 1️⃣ Backend Setup (Python FastAPI)

Open a terminal and navigate to the backend folder:

```bash
cd backend
```

**Create a Python virtual environment:**

Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

**Install Python dependencies:**
```bash
pip install -r requirements.txt
```

**Start the backend server:**
```bash
python main.py
```

✅ Backend should now be running on: `http://localhost:8000`

📚 API Documentation available at: `http://localhost:8000/api/docs`

Keep this terminal open!

---

### 2️⃣ Frontend Setup (Next.js)

Open a NEW terminal and navigate to the frontend folder:

```bash
cd frontend
```

**Install Node.js dependencies:**
```bash
npm install
```

This may take a few minutes...

**Start the development server:**
```bash
npm run dev
```

✅ Frontend should now be running on: `http://localhost:3000`

Keep this terminal open too!

---

## 🎉 You're Ready!

Open your browser and go to: **http://localhost:3000**

### Quick Test Scan

1. Enter a test domain: `example.com`
2. Click "Start Scan"
3. Watch the real-time progress
4. View results in the table

---

## Troubleshooting

### Backend Issues

**Problem: Port 8000 already in use**
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Mac/Linux
lsof -ti:8000 | xargs kill -9
```

**Problem: Module not found**
```bash
pip install -r requirements.txt --force-reinstall
```

**Problem: Wordlist not found**
- Ensure `subdomains-top1million-20000.txt` exists in `backend/wordlists/`
- Copy it from the `file/` directory if missing

### Frontend Issues

**Problem: Port 3000 already in use**
```bash
# Change port in package.json or kill the process
npm run dev -- -p 3001
```

**Problem: Module not found**
```bash
# Delete node_modules and reinstall
rm -rf node_modules
npm install
```

**Problem: Connection refused to backend**
- Check backend is running on port 8000
- Check `.env` file has correct API URL
- Verify CORS settings in backend

---

## Environment Configuration (Optional)

### Backend (.env)

Create `backend/.env`:
```env
HOST=0.0.0.0
PORT=8000
DEBUG=True
CORS_ORIGINS=http://localhost:3000
```

### Frontend (.env)

Create `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

---

## Production Deployment

### Backend

```bash
# Install production dependencies
pip install -r requirements.txt

# Run with production server
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend

```bash
# Build optimized production bundle
npm run build

# Start production server
npm start
```

---

## Commands Cheat Sheet

### Backend
```bash
# Activate virtual environment (Windows)
venv\Scripts\activate

# Activate virtual environment (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run server
python main.py

# Deactivate virtual environment
deactivate
```

### Frontend
```bash
# Install dependencies
npm install

# Development server
npm run dev

# Production build
npm run build

# Start production server
npm start

# Lint code
npm run lint
```

---

## Need Help?

- Check the terminal output for error messages
- Ensure both servers are running simultaneously
- Verify you're in the correct directory
- Check that all dependencies are installed

---

**Happy Scanning! 🚀**
