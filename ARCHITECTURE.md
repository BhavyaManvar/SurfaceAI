# SurfaceAI - Project Architecture Overview

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         Browser                              │
│                    http://localhost:3000                     │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        │ HTTP/REST
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                   Next.js Frontend                           │
│              (TypeScript + React + Tailwind)                 │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  ScanForm    │  │  Progress    │  │  Results     │     │
│  │  Component   │  │  Tracker     │  │  Table       │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │             API Client (api.ts)                      │  │
│  │      - startScan() - getProgress() - getResults()    │  │
│  └──────────────────────────────────────────────────────┘  │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        │ REST API (JSON)
                        │ http://localhost:8000/api
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                   FastAPI Backend                            │
│                  (Python + Async)                            │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              Scan Router (scan.py)                    │  │
│  │  POST /scan/start  GET /scan/progress/{id}           │  │
│  │  GET /scan/results/{id}  DELETE /scan/{id}           │  │
│  └──────────────────────────────────────────────────────┘  │
│                        │                                     │
│  ┌─────────────────────┴────────────────────────────────┐  │
│  │         Progress Manager (progress_manager.py)        │  │
│  │           Thread-safe progress tracking               │  │
│  └──────────────────────────────────────────────────────┘  │
│                        │                                     │
│  ┌─────────────────────┴────────────────────────────────┐  │
│  │      Subdomain Scanner (subdomain_scanner.py)         │  │
│  │     Async HTTP requests with httpx + semaphore        │  │
│  └──────────────────────────────────────────────────────┘  │
│                        │                                     │
│  ┌─────────────────────┴────────────────────────────────┐  │
│  │              Wordlist (20,000 subdomains)             │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                        │
                        │ Concurrent HTTP Requests
                        │ (100 simultaneous)
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                 Target Subdomains                            │
│      api.example.com  blog.example.com  admin.example.com   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📂 Directory Structure

```
Surfaceai/
│
├── backend/                          # Python FastAPI Backend
│   ├── routers/                      # API Route Handlers
│   │   ├── __init__.py
│   │   └── scan.py                   # Scan endpoints
│   │
│   ├── services/                     # Core Business Logic
│   │   ├── __init__.py
│   │   └── subdomain_scanner.py     # Scanning engine
│   │
│   ├── utils/                        # Helper Utilities
│   │   ├── __init__.py
│   │   └── progress_manager.py      # Progress tracking
│   │
│   ├── wordlists/                    # Subdomain Wordlists
│   │   └── subdomains-top1million-20000.txt
│   │
│   ├── main.py                       # FastAPI Application Entry
│   ├── requirements.txt              # Python Dependencies
│   ├── .env.example                  # Environment Template
│   └── .gitignore                    # Git Ignore Rules
│
├── frontend/                         # Next.js 14 Frontend
│   ├── src/
│   │   ├── app/                      # App Router (Next.js 14)
│   │   │   ├── layout.tsx           # Root Layout
│   │   │   ├── page.tsx             # Home Page
│   │   │   └── globals.css          # Global Styles
│   │   │
│   │   ├── components/               # React Components
│   │   │   ├── ScanForm.tsx         # Domain Input Form
│   │   │   ├── ProgressTracker.tsx  # Real-time Progress
│   │   │   └── ResultsTable.tsx     # Results Display
│   │   │
│   │   ├── lib/                      # Helper Libraries
│   │   │   ├── api.ts               # API Client
│   │   │   └── validation.ts        # Input Validation
│   │   │
│   │   └── types/                    # TypeScript Types
│   │       └── index.ts             # Type Definitions
│   │
│   ├── public/                       # Static Assets
│   ├── package.json                  # Node Dependencies
│   ├── tsconfig.json                 # TypeScript Config
│   ├── tailwind.config.js            # Tailwind Config
│   ├── postcss.config.js             # PostCSS Config
│   ├── next.config.js                # Next.js Config
│   ├── .env.example                  # Environment Template
│   ├── .eslintrc.json                # ESLint Config
│   └── .gitignore                    # Git Ignore Rules
│
├── file/                             # Original Data Files
│   └── subdomains-top1million-20000.txt
│
├── README.md                         # Main Documentation
├── QUICKSTART.md                     # Quick Start Guide
├── INSTALLATION.md                   # Installation Steps
├── API_DOCUMENTATION.md              # API Reference
└── .gitignore                        # Root Git Ignore
```

---

## 🔄 Data Flow

### Scan Initiation Flow

1. **User Input** → User enters domain in ScanForm component
2. **Validation** → Frontend validates domain format
3. **API Call** → `POST /api/scan/start` with domain
4. **Backend Processing**:
   - Generate unique scan_id (UUID)
   - Create progress tracker
   - Load wordlist (20,000 subdomains)
   - Start background task
5. **Response** → Return scan_id to frontend
6. **Polling Starts** → Frontend polls progress every 1 second

### Progress Tracking Flow

1. **Frontend** → Polls `GET /api/scan/progress/{scan_id}` every 1s
2. **Backend** → Returns current progress from ProgressManager
3. **Display** → Update progress bar, stats, and status
4. **Completion** → When status is "completed", fetch results

### Scanning Flow

1. **Load Wordlist** → Read 20,000 subdomain prefixes
2. **Generate Subdomains** → Combine with target domain
3. **Concurrent Requests**:
   - Create 100 simultaneous HTTP connections
   - Test both HTTP and HTTPS
   - 2-second timeout per request
   - Async/await pattern
4. **Filter Results** → Keep only valid status codes (200, 301, 302, 403, etc.)
5. **Deduplicate** → Remove duplicate subdomains
6. **Sort** → Alphabetical order
7. **Store** → Save results in ProgressManager
8. **Return** → Provide to frontend via API

---

## 🧩 Component Breakdown

### Backend Components

#### 1. **main.py**
- FastAPI application initialization
- CORS middleware configuration
- Router registration
- Global exception handling
- Health check endpoint

#### 2. **routers/scan.py**
- `/scan/start` - Initialize new scan
- `/scan/progress/{id}` - Get scan progress
- `/scan/results/{id}` - Get final results
- `/scan/{id}` - Delete scan
- Request/response validation with Pydantic

#### 3. **services/subdomain_scanner.py**
- SubdomainScanner class
- Async HTTP requests with httpx
- Domain validation and sanitization
- SSRF protection (blocks localhost/private IPs)
- Concurrent request management (semaphore)
- Result filtering and deduplication

#### 4. **utils/progress_manager.py**
- ProgressManager singleton
- Thread-safe operations with locks
- ScanProgress dataclass
- Progress percentage calculation
- Elapsed time tracking

### Frontend Components

#### 1. **app/page.tsx**
- Main application page
- State management for scan lifecycle
- Component orchestration
- Empty/error state handling

#### 2. **components/ScanForm.tsx**
- Domain input field
- Client-side validation
- Scan initiation button
- Loading states
- Error display

#### 3. **components/ProgressTracker.tsx**
- Real-time progress updates
- Progress bar with animation
- Stats display (live found, time, speed)
- Status indicator
- Polling mechanism (1-second interval)

#### 4. **components/ResultsTable.tsx**
- Results table with sorting
- Search/filter functionality
- Status code badges
- External links to subdomains
- Summary statistics

#### 5. **lib/api.ts**
- API client functions
- Error handling
- Type-safe requests
- Base URL configuration

#### 6. **lib/validation.ts**
- Domain format validation
- Security checks (localhost, private IPs)
- Domain sanitization
- Error message generation

---

## 🔐 Security Features

### Input Validation
- Domain format regex validation
- Length constraints (3-253 characters)
- Protocol removal
- Path stripping

### SSRF Protection
- Blocked patterns: localhost, 127.0.0.1, private IPs
- Regex-based filtering
- Both frontend and backend validation

### CORS Configuration
- Restricted origins (localhost:3000 only)
- Credential support
- All methods allowed for development

### Error Handling
- Try-catch blocks throughout
- Graceful degradation
- User-friendly error messages
- No sensitive data exposure

---

## ⚡ Performance Optimizations

### Backend Optimizations
1. **Async I/O**: All HTTP requests are non-blocking
2. **Concurrent Requests**: 100 simultaneous connections
3. **Semaphore Limiting**: Prevents resource exhaustion
4. **Short Timeouts**: 2-second timeout prevents hanging
5. **Thread-Safe**: Lock-based progress tracking

### Frontend Optimizations
1. **Client-Side Validation**: Reduces unnecessary API calls
2. **Polling Strategy**: 1-second interval balances UX and performance
3. **Conditional Rendering**: Only render what's needed
4. **Lazy Loading**: Components load on demand
5. **TailwindCSS**: Optimized CSS bundle

### Database/Storage
- **In-Memory Storage**: Progress tracked in RAM (fast)
- **No Persistence**: Scans cleared after completion (reduces memory)
- **Can be extended**: Add Redis/PostgreSQL for persistence

---

## 🧪 Testing Strategy (Recommended)

### Backend Testing
```python
# pytest tests/test_scanner.py
- Test domain validation
- Test SSRF protection
- Test concurrent scanning
- Test progress tracking
- Mock HTTP responses
```

### Frontend Testing
```javascript
// jest + react-testing-library
- Test input validation
- Test API client
- Test component rendering
- Test user interactions
- Mock API responses
```

### Integration Testing
```bash
# Playwright/Cypress
- End-to-end scan flow
- Error handling
- Progress updates
- Results display
```

---

## 📊 Performance Benchmarks

### Expected Performance
- **Wordlist Size**: 20,000 subdomains
- **Concurrent Connections**: 100
- **Request Timeout**: 2 seconds
- **Expected Speed**: 300-400 subdomains/second
- **Target Completion Time**: <60 seconds
- **Memory Usage**: ~200MB (backend), ~100MB (frontend)

### Scalability Notes
- Can handle multiple concurrent scans
- Thread-safe progress tracking
- Each scan runs in background task
- Limited by network bandwidth and CPU

---

## 🔮 Future Enhancements

### Backend Enhancements
- [ ] WebSocket support for real-time streaming
- [ ] Rate limiting per IP
- [ ] Database persistence (PostgreSQL/MongoDB)
- [ ] Multiple wordlist support
- [ ] Export results (CSV, JSON, PDF)
- [ ] Scan history and analytics
- [ ] User authentication (JWT)
- [ ] API key management

### Frontend Enhancements
- [ ] Real-time WebSocket updates
- [ ] Advanced filtering options
- [ ] Data visualization (charts)
- [ ] Export functionality
- [ ] Multiple domain scans
- [ ] Scan scheduling
- [ ] Dark/light theme toggle
- [ ] Responsive mobile optimization

### Performance Enhancements
- [ ] Redis caching for results
- [ ] CDN for subdomain resolution
- [ ] Worker processes for scaling
- [ ] Load balancing
- [ ] DNS resolution caching
- [ ] Smart retry logic

---

## 🎓 Learning Outcomes

This project demonstrates mastery of:

✅ **Full-Stack Development**: End-to-end application architecture

✅ **Modern Frameworks**: Next.js 14 (App Router) + FastAPI

✅ **TypeScript**: Type-safe frontend development

✅ **Async Programming**: Python asyncio and JavaScript promises

✅ **API Design**: RESTful endpoints with proper status codes

✅ **State Management**: React hooks and component patterns

✅ **Performance**: Concurrent operations and optimization

✅ **Security**: Input validation, SSRF protection, CORS

✅ **UI/UX**: Modern, responsive, user-friendly interface

✅ **Documentation**: Comprehensive guides and comments

---

## 📞 Support & Contribution

For questions, issues, or contributions:
- Review documentation files
- Check API documentation at `/api/docs`
- Inspect browser console for errors
- Review backend logs for debugging

---

**Built with ❤️ by Bhavya Manvar**

*SurfaceAI - Professional Asset Discovery at Your Fingertips* 🚀
