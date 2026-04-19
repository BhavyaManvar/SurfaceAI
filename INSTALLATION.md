# Installation Steps for SurfaceAI

Follow these steps to get SurfaceAI up and running on your system.

## System Requirements

- **Operating System**: Windows 10/11, macOS, or Linux
- **Python**: Version 3.9 or higher
- **Node.js**: Version 18 or higher
- **RAM**: Minimum 4GB (8GB recommended)
- **Disk Space**: At least 500MB free space

---

## Installation Commands

### For Windows Users

#### Backend Setup
```powershell
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Create environment file (optional)
copy .env.example .env

# Start the server
python main.py
```

#### Frontend Setup (New Terminal)
```powershell
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Create environment file (optional)
copy .env.example .env.local

# Start development server
npm run dev
```

---

### For macOS/Linux Users

#### Backend Setup
```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Create environment file (optional)
cp .env.example .env

# Start the server
python main.py
```

#### Frontend Setup (New Terminal)
```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Create environment file (optional)
cp .env.example .env.local

# Start development server
npm run dev
```

---

## Verification Steps

### 1. Check Backend is Running

Open your browser and visit:
- Main API: http://localhost:8000
- API Docs: http://localhost:8000/api/docs
- Health Check: http://localhost:8000/health

You should see JSON responses.

### 2. Check Frontend is Running

Open your browser and visit:
- Application: http://localhost:3000

You should see the SurfaceAI dashboard.

### 3. Test a Scan

1. Enter `example.com` in the domain field
2. Click "Start Scan"
3. Watch the progress bar
4. View results when complete

---

## Common Installation Issues

### Issue: Python command not found

**Solution:**
- Windows: Install Python from python.org
- macOS: `brew install python3`
- Linux: `sudo apt-get install python3`

### Issue: Node command not found

**Solution:**
- Download Node.js from nodejs.org
- Or use nvm (Node Version Manager)

### Issue: pip install fails

**Solution:**
```bash
# Try with --user flag
pip install --user -r requirements.txt

# Or upgrade pip first
python -m pip install --upgrade pip
```

### Issue: Port 8000 already in use

**Solution:**

Windows:
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process
taskkill /PID <PID> /F
```

macOS/Linux:
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

### Issue: Port 3000 already in use

**Solution:**
```bash
# Use a different port
npm run dev -- -p 3001
```

### Issue: CORS errors in browser

**Solution:**
- Ensure backend is running on port 8000
- Check frontend is accessing http://localhost:8000/api
- Clear browser cache

### Issue: Wordlist not found

**Solution:**
```bash
# Verify wordlist exists
ls backend/wordlists/subdomains-top1million-20000.txt

# If missing, copy from file directory
cp file/subdomains-top1million-20000.txt backend/wordlists/
```

---

## Post-Installation Configuration

### Backend Configuration (Optional)

Edit `backend/.env`:
```env
HOST=0.0.0.0
PORT=8000
DEBUG=True
CORS_ORIGINS=http://localhost:3000
```

### Frontend Configuration (Optional)

Edit `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

---

## Running in Production Mode

### Backend Production

```bash
cd backend
source venv/bin/activate  # Windows: venv\Scripts\activate

# Run with production settings
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend Production

```bash
cd frontend

# Build for production
npm run build

# Start production server
npm start
```

---

## Updating Dependencies

### Update Backend Dependencies
```bash
cd backend
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install --upgrade -r requirements.txt
```

### Update Frontend Dependencies
```bash
cd frontend
npm update
```

---

## Uninstallation

### Remove Virtual Environment
```bash
# Backend
rm -rf backend/venv  # Windows: rmdir /s backend\venv

# Frontend
rm -rf frontend/node_modules  # Windows: rmdir /s frontend\node_modules
```

### Remove Build Files
```bash
# Frontend
rm -rf frontend/.next
rm -rf frontend/out
```

---

## Getting Help

If you encounter issues:

1. Check terminal output for error messages
2. Verify all dependencies are installed
3. Ensure correct directory structure
4. Check port availability
5. Review documentation files:
   - README.md
   - QUICKSTART.md
   - API_DOCUMENTATION.md

---

## Next Steps

After successful installation:

1. Read the [API Documentation](API_DOCUMENTATION.md)
2. Review the [Quick Start Guide](QUICKSTART.md)
3. Explore the codebase
4. Try running test scans
5. Customize the configuration

**Happy Scanning! 🚀**
