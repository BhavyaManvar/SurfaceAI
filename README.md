# SurfaceAI

![Version](https://img.shields.io/badge/version-1.0.0-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

SurfaceAI is a polished, full-stack asset discovery platform built for high-speed subdomain enumeration. This project pairs a modern Next.js frontend with an asynchronous FastAPI backend to deliver real-time scan progress, scalable enumeration, and production-ready architecture.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Installation](#installation)
- [Usage](#usage)
- [API](#api)
- [Project Structure](#project-structure)
- [Security](#security)
- [Production](#production)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Overview

SurfaceAI enables fast, reliable subdomain enumeration using a 20,000-entry wordlist. It is designed to support both developers and security practitioners by providing:

- Real-time scan progress and results
- Asynchronous concurrency for high throughput
- Secure domain validation and SSRF mitigation
- A clean, responsive dark-themed dashboard

## Key Features

- Live progress tracking with status, speed, and discovered subdomains
- High-capacity enumeration with async concurrent HTTP requests
- Full API-driven scan lifecycle
- Professional Next.js UI with TypeScript and TailwindCSS
- Backend scan engine with FastAPI and async I/O
- Secure input validation and private-address filtering

## Tech Stack

### Backend

- Python 3.9+
- FastAPI
- Uvicorn
- httpx
- Pydantic
- python-dotenv
- aiodns
- sse-starlette

### Frontend

- Next.js 16.1.6
- React 18.2.0
- TypeScript
- TailwindCSS 3.4.19
- framer-motion
- sonner
- lucide-react

## Architecture

SurfaceAI is structured as a two-tier application:

1. Frontend: Next.js App Router renders the dashboard and handles user interactions.
2. Backend: FastAPI exposes REST endpoints, manages scans, and tracks progress asynchronously.

### Scan flow

- User enters a domain in the frontend
- Frontend sends `POST /api/scan/start`
- Backend creates a scan session and returns a `scan_id`
- Frontend polls `GET /api/scan/progress/{scan_id}` every second
- Backend executes the subdomain scan concurrently and stores results
- Frontend displays the final results when complete

## Installation

### Prerequisites

- Python 3.9 or newer
- Node.js 18 or newer
- npm or yarn

### Backend Setup

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
# source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

Backend URL: `http://localhost:8000`
OpenAPI docs: `http://localhost:8000/api/docs`

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Frontend URL: `http://localhost:3000`

## Usage

1. Open `http://localhost:3000`
2. Enter a target domain such as `example.com`
3. Click **Start Scan**
4. Monitor live progress and review discovered subdomains

### Domain guidelines

- Do not include protocol (`http://` or `https://`)
- Do not use localhost or private IP addresses
- Provide a valid domain string

## API

### Base URL

`http://localhost:8000/api`

### Endpoints

| Method | Route | Description |
| --- | --- | --- |
| POST | `/scan/start` | Start a new scan |
| GET | `/scan/progress/{scan_id}` | Retrieve scan progress |
| GET | `/scan/results/{scan_id}` | Retrieve final results |
| DELETE | `/scan/{scan_id}` | Delete scan data |
| GET | `/docs` | OpenAPI documentation |

### Examples

Start a scan:

```bash
curl -X POST http://localhost:8000/api/scan/start \
  -H "Content-Type: application/json" \
  -d '{"domain":"example.com"}'
```

Get progress:

```bash
curl http://localhost:8000/api/scan/progress/<scan_id>
```

Get results:

```bash
curl http://localhost:8000/api/scan/results/<scan_id>
```

## Project Structure

```
Surfaceai/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── routers/
│   │   └── scan.py
│   ├── services/
│   │   └── subdomain_scanner.py
│   ├── utils/
│   │   └── progress_manager.py
│   └── wordlists/
│       └── subdomains-top1million-20000.txt
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── .env.example
│   └── src/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx
│       │   └── globals.css
│       ├── components/
│       │   ├── ScanForm.tsx
│       │   ├── ProgressTracker.tsx
│       │   └── ResultsTable.tsx
│       ├── lib/
│       │   ├── api.ts
│       │   └── validation.ts
│       └── types/
│           └── index.ts
└── README.md
```

## Security

- Input validation on both frontend and backend
- SSRF protection against localhost and private addresses
- CORS configured for safe frontend/backend integration
- Async request timeout handling
- Standardized error responses

## Production

### Backend

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend

```bash
cd frontend
npm run build
npm start
```

## Troubleshooting

- If `8000` is busy, stop the existing service or choose another port
- If `3000` is busy, run `npm run dev -- -p 3001`
- Verify `backend/wordlists/subdomains-top1million-20000.txt` exists
- Confirm backend is reachable at `http://localhost:8000/api`

## License

MIT License
