# SurfaceAI API Documentation

## Base URL

```
http://localhost:8000/api
```

## Authentication

Currently, no authentication is required (development mode).

---

## Endpoints

### 1. Start a New Scan

Start a subdomain enumeration scan for a target domain.

**Endpoint:** `POST /scan/start`

**Request Body:**
```json
{
  "domain": "example.com"
}
```

**Parameters:**
- `domain` (string, required): Target domain without protocol
  - Min length: 3 characters
  - Max length: 253 characters
  - Must be valid domain format
  - Cannot be localhost or private IP

**Success Response (201):**
```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Scan started successfully",
  "target": "example.com"
}
```

**Error Responses:**

400 Bad Request:
```json
{
  "detail": "Invalid domain format"
}
```

500 Internal Server Error:
```json
{
  "detail": "Wordlist file not found"
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/scan/start \
  -H "Content-Type: application/json" \
  -d '{"domain": "example.com"}'
```

---

### 2. Get Scan Progress

Get real-time progress updates for an active scan.

**Endpoint:** `GET /scan/progress/{scan_id}`

**Path Parameters:**
- `scan_id` (string, required): UUID of the scan

**Success Response (200):**
```json
{
  "scan_id": "550e8400-e29b-41d4-a716-446655440000",
  "target": "example.com",
  "total_tested": 20000,
  "completed_tasks": 15000,
  "live_found": 25,
  "progress": 75.0,
  "status": "running",
  "elapsed_time": 45.23,
  "error_message": null
}
```

**Response Fields:**
- `scan_id`: Unique scan identifier
- `target`: Target domain being scanned
- `total_tested`: Total number of subdomains to test
- `completed_tasks`: Number of subdomains tested so far
- `live_found`: Number of live subdomains discovered
- `progress`: Completion percentage (0-100)
- `status`: Current scan status (pending, running, completed, failed)
- `elapsed_time`: Time elapsed since scan start (seconds)
- `error_message`: Error description if status is "failed"

**Status Values:**
- `pending`: Scan queued but not started
- `running`: Scan in progress
- `completed`: Scan finished successfully
- `failed`: Scan encountered an error

**Error Responses:**

404 Not Found:
```json
{
  "detail": "Scan not found"
}
```

**Example:**
```bash
curl http://localhost:8000/api/scan/progress/550e8400-e29b-41d4-a716-446655440000
```

---

### 3. Get Scan Results

Retrieve complete results of a finished scan.

**Endpoint:** `GET /scan/results/{scan_id}`

**Path Parameters:**
- `scan_id` (string, required): UUID of the scan

**Success Response (200):**
```json
{
  "target": "example.com",
  "total_tested": 20000,
  "live_found": 32,
  "progress": 100.0,
  "elapsed_time": 58.67,
  "results": [
    {
      "subdomain": "api.example.com",
      "status": 200,
      "url": "https://api.example.com"
    },
    {
      "subdomain": "blog.example.com",
      "status": 200,
      "url": "https://blog.example.com"
    },
    {
      "subdomain": "admin.example.com",
      "status": 403,
      "url": "https://admin.example.com"
    }
  ]
}
```

**Result Object Fields:**
- `subdomain`: Full subdomain (e.g., "api.example.com")
- `status`: HTTP status code (200, 301, 302, 403, etc.)
- `url`: Full URL that responded

**Error Responses:**

404 Not Found:
```json
{
  "detail": "Scan not found"
}
```

400 Bad Request:
```json
{
  "detail": "Scan is not completed yet. Current status: running"
}
```

**Example:**
```bash
curl http://localhost:8000/api/scan/results/550e8400-e29b-41d4-a716-446655440000
```

---

### 4. Delete Scan

Remove a scan from the tracking system.

**Endpoint:** `DELETE /scan/{scan_id}`

**Path Parameters:**
- `scan_id` (string, required): UUID of the scan

**Success Response (200):**
```json
{
  "message": "Scan deleted successfully",
  "scan_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Error Responses:**

404 Not Found:
```json
{
  "detail": "Scan not found"
}
```

**Example:**
```bash
curl -X DELETE http://localhost:8000/api/scan/550e8400-e29b-41d4-a716-446655440000
```

---

## Status Codes

Valid status codes returned in subdomain results:

- **200-204**: Successful responses (OK, Created, etc.)
- **301-303, 307-308**: Redirects
- **401**: Unauthorized
- **403**: Forbidden (resource exists but access denied)

Other status codes are filtered out as they indicate non-live subdomains.

---

## Rate Limiting

Currently, no rate limiting is enforced in development mode.

For production deployment, consider implementing:
- Per-IP rate limiting
- Concurrent scan limits per user
- Request throttling

---

## Error Handling

All errors follow this format:

```json
{
  "detail": "Error message description"
}
```

Common HTTP status codes:
- `400`: Invalid request (validation errors)
- `404`: Resource not found
- `500`: Internal server error

---

## WebSocket Support

WebSocket support for real-time progress streaming is not currently implemented but can be added for better performance than polling.

---

## OpenAPI Documentation

Interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

---

## Example Workflow

```javascript
// 1. Start a scan
const startResponse = await fetch('http://localhost:8000/api/scan/start', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ domain: 'example.com' })
});
const { scan_id } = await startResponse.json();

// 2. Poll for progress every second
const interval = setInterval(async () => {
  const progress = await fetch(`http://localhost:8000/api/scan/progress/${scan_id}`);
  const data = await progress.json();
  
  console.log(`Progress: ${data.progress}%`);
  
  if (data.status === 'completed') {
    clearInterval(interval);
    
    // 3. Get final results
    const results = await fetch(`http://localhost:8000/api/scan/results/${scan_id}`);
    const finalData = await results.json();
    
    console.log(`Found ${finalData.live_found} subdomains`);
  }
}, 1000);
```

---

## Security Considerations

### Blocked Targets

The following are automatically blocked:
- `localhost`
- `127.0.0.1`
- `0.0.0.0`
- Private IP ranges (10.x.x.x, 172.16-31.x.x, 192.168.x.x)
- Link-local addresses (169.254.x.x)

### Input Validation

All domain inputs are:
- Sanitized (protocol removed, path stripped)
- Validated against regex patterns
- Length-checked (3-253 characters)
- Format-verified (valid DNS names only)

---

## Performance Notes

- **Concurrent Requests**: 100 simultaneous HTTP requests
- **Timeout**: 2 seconds per request
- **Expected Speed**: 300-400 subdomains/second
- **Target Time**: <60 seconds for 20,000 subdomains

---

**For more details, visit the interactive documentation at `/api/docs`**
