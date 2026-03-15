"""Demo data for log-lens — realistic sample log files."""

from __future__ import annotations


def _build_json_logs() -> str:
    """Generate sample JSON application logs."""
    lines = []
    _a = lines.append

    # Normal startup
    _a('{"timestamp":"2024-06-15T08:00:00.000Z","level":"INFO","message":"Application starting","service":"api","version":"2.4.1"}')
    _a('{"timestamp":"2024-06-15T08:00:01.200Z","level":"INFO","message":"Connected to PostgreSQL database","service":"api","host":"db-primary.internal"}')
    _a('{"timestamp":"2024-06-15T08:00:01.500Z","level":"INFO","message":"Redis cache connected","service":"api","host":"cache.internal:6379"}')
    _a('{"timestamp":"2024-06-15T08:00:02.000Z","level":"INFO","message":"HTTP server listening on port 8080","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:00:02.100Z","level":"DEBUG","message":"Health check endpoint registered at /health","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:00:02.200Z","level":"INFO","message":"Worker pool initialized with 8 threads","service":"api"}')

    # Normal traffic
    _a('{"timestamp":"2024-06-15T08:05:00.100Z","level":"INFO","message":"GET /api/users 200 12ms","service":"api","request_id":"req-001"}')
    _a('{"timestamp":"2024-06-15T08:05:01.200Z","level":"INFO","message":"GET /api/products 200 8ms","service":"api","request_id":"req-002"}')
    _a('{"timestamp":"2024-06-15T08:05:02.300Z","level":"INFO","message":"POST /api/orders 201 45ms","service":"api","request_id":"req-003"}')
    _a('{"timestamp":"2024-06-15T08:05:03.400Z","level":"DEBUG","message":"Cache hit for product catalog","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:05:04.500Z","level":"INFO","message":"GET /api/users/profile 200 15ms","service":"api","request_id":"req-004"}')
    _a('{"timestamp":"2024-06-15T08:10:00.000Z","level":"INFO","message":"GET /api/products 200 9ms","service":"api","request_id":"req-005"}')
    _a('{"timestamp":"2024-06-15T08:10:01.100Z","level":"INFO","message":"GET /api/orders 200 22ms","service":"api","request_id":"req-006"}')
    _a('{"timestamp":"2024-06-15T08:10:02.200Z","level":"INFO","message":"POST /api/payments 201 120ms","service":"api","request_id":"req-007"}')
    _a('{"timestamp":"2024-06-15T08:10:03.300Z","level":"WARN","message":"Slow query detected: SELECT * FROM orders WHERE status=pending took 850ms","service":"api","query_time_ms":850}')
    _a('{"timestamp":"2024-06-15T08:15:00.000Z","level":"INFO","message":"GET /api/users 200 11ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:15:01.000Z","level":"INFO","message":"PUT /api/users/settings 200 30ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:15:02.000Z","level":"INFO","message":"GET /health 200 1ms","service":"api"}')

    # First errors
    _a('{"timestamp":"2024-06-15T08:20:00.000Z","level":"WARN","message":"Connection pool near capacity: 48/50 connections","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:20:01.000Z","level":"ERROR","message":"Database connection timeout after 5000ms","service":"api","error_code":"DB_TIMEOUT","retry":1}')
    _a('{"timestamp":"2024-06-15T08:20:02.000Z","level":"ERROR","message":"Database connection timeout after 5000ms","service":"api","error_code":"DB_TIMEOUT","retry":2}')
    _a('{"timestamp":"2024-06-15T08:20:03.000Z","level":"WARN","message":"Retrying database connection attempt 3/5","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:20:05.000Z","level":"INFO","message":"Database connection restored","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:25:00.000Z","level":"INFO","message":"GET /api/products 200 10ms","service":"api"}')

    # More traffic with occasional errors
    _a('{"timestamp":"2024-06-15T08:30:00.000Z","level":"INFO","message":"POST /api/orders 201 55ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:30:01.000Z","level":"ERROR","message":"Payment gateway returned 503: Service temporarily unavailable","service":"api","gateway":"stripe"}')
    _a('{"timestamp":"2024-06-15T08:30:02.000Z","level":"WARN","message":"Circuit breaker opened for payment-service","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:30:03.000Z","level":"INFO","message":"GET /api/users 200 12ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:35:00.000Z","level":"INFO","message":"GET /api/products 200 8ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:35:01.000Z","level":"ERROR","message":"Failed to send email notification: SMTP connection refused","service":"api","error_code":"SMTP_ERR"}')
    _a('{"timestamp":"2024-06-15T08:35:02.000Z","level":"INFO","message":"DELETE /api/sessions/expired 200 5ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:40:00.000Z","level":"INFO","message":"GET /api/orders 200 18ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:40:01.000Z","level":"DEBUG","message":"Cache miss for user preferences, loading from DB","service":"api"}')
    _a('{"timestamp":"2024-06-15T08:40:02.000Z","level":"INFO","message":"GET /health 200 1ms","service":"api"}')

    # Error spike (simulates an incident)
    _a('{"timestamp":"2024-06-15T09:00:00.000Z","level":"ERROR","message":"OutOfMemoryError: Java heap space","service":"api","heap_used":"1948MB","heap_max":"2048MB"}')
    _a('{"timestamp":"2024-06-15T09:00:01.000Z","level":"ERROR","message":"OutOfMemoryError: Java heap space","service":"api","heap_used":"2010MB","heap_max":"2048MB"}')
    _a('{"timestamp":"2024-06-15T09:00:02.000Z","level":"FATAL","message":"Application crash: OutOfMemoryError — triggering restart","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:00:10.000Z","level":"INFO","message":"Application starting","service":"api","version":"2.4.1"}')
    _a('{"timestamp":"2024-06-15T09:00:12.000Z","level":"INFO","message":"Connected to PostgreSQL database","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:00:13.000Z","level":"INFO","message":"HTTP server listening on port 8080","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:05:00.000Z","level":"INFO","message":"Normal operations resumed after restart","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:05:01.000Z","level":"INFO","message":"GET /api/users 200 14ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:10:00.000Z","level":"INFO","message":"GET /api/products 200 9ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:15:00.000Z","level":"WARN","message":"Deprecated API endpoint /v1/users called","service":"api","deprecated_since":"2024-01-01"}')
    _a('{"timestamp":"2024-06-15T09:15:01.000Z","level":"INFO","message":"GET /api/orders 200 20ms","service":"api"}')
    _a('{"timestamp":"2024-06-15T09:20:00.000Z","level":"INFO","message":"System metrics: CPU=42% MEM=65% DISK=38%","service":"api"}')

    return "\n".join(lines)


def _build_apache_logs() -> str:
    """Generate sample Apache/Nginx access logs."""
    lines = []
    _a = lines.append

    # Normal traffic
    _a('192.168.1.10 - - [15/Jun/2024:08:00:01 +0000] "GET /index.html HTTP/1.1" 200 3421 "-" "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" 0.002')
    _a('192.168.1.11 - - [15/Jun/2024:08:00:02 +0000] "GET /api/users HTTP/1.1" 200 1245 "https://app.example.com" "Mozilla/5.0" 0.015')
    _a('192.168.1.12 - - [15/Jun/2024:08:00:03 +0000] "POST /api/login HTTP/1.1" 200 89 "-" "curl/8.0" 0.042')
    _a('192.168.1.13 - - [15/Jun/2024:08:00:04 +0000] "GET /static/app.js HTTP/1.1" 304 0 "-" "Mozilla/5.0" 0.001')
    _a('192.168.1.14 - - [15/Jun/2024:08:00:05 +0000] "GET /api/products HTTP/1.1" 200 8932 "-" "Mozilla/5.0" 0.028')
    _a('192.168.1.15 - - [15/Jun/2024:08:00:10 +0000] "GET /api/products/42 HTTP/1.1" 200 512 "-" "Mozilla/5.0" 0.008')
    _a('192.168.1.16 - - [15/Jun/2024:08:00:15 +0000] "POST /api/orders HTTP/1.1" 201 234 "-" "Mozilla/5.0" 0.120')
    _a('192.168.1.17 - - [15/Jun/2024:08:00:20 +0000] "GET /api/users/profile HTTP/1.1" 200 678 "-" "Mozilla/5.0" 0.012')
    _a('10.0.0.1 - - [15/Jun/2024:08:01:00 +0000] "GET /health HTTP/1.1" 200 15 "-" "kube-probe/1.28" 0.001')
    _a('192.168.1.18 - - [15/Jun/2024:08:01:01 +0000] "GET /api/dashboard HTTP/1.1" 200 4521 "-" "Mozilla/5.0" 0.045')

    # Some 4xx errors
    _a('192.168.1.20 - - [15/Jun/2024:08:02:00 +0000] "GET /api/users/999 HTTP/1.1" 404 89 "-" "Mozilla/5.0" 0.005')
    _a('192.168.1.21 - - [15/Jun/2024:08:02:01 +0000] "POST /api/admin HTTP/1.1" 403 56 "-" "curl/8.0" 0.003')
    _a('192.168.1.22 - - [15/Jun/2024:08:02:02 +0000] "DELETE /api/products/1 HTTP/1.1" 401 45 "-" "Postman/10.0" 0.002')
    _a('192.168.1.10 - - [15/Jun/2024:08:02:03 +0000] "GET /api/products HTTP/1.1" 200 8900 "-" "Mozilla/5.0" 0.025')
    _a('192.168.1.11 - - [15/Jun/2024:08:02:04 +0000] "GET /api/users HTTP/1.1" 200 1200 "-" "Mozilla/5.0" 0.018')

    # Slow responses
    _a('192.168.1.30 - - [15/Jun/2024:08:03:00 +0000] "GET /api/reports/export HTTP/1.1" 200 524288 "-" "Mozilla/5.0" 2.500')
    _a('192.168.1.31 - - [15/Jun/2024:08:03:01 +0000] "POST /api/search HTTP/1.1" 200 12456 "-" "Mozilla/5.0" 1.200')
    _a('192.168.1.32 - - [15/Jun/2024:08:03:02 +0000] "GET /api/analytics HTTP/1.1" 200 45600 "-" "Mozilla/5.0" 3.100')

    # 5xx server errors
    _a('192.168.1.40 - - [15/Jun/2024:08:04:00 +0000] "POST /api/payments HTTP/1.1" 500 120 "-" "Mozilla/5.0" 5.000')
    _a('192.168.1.41 - - [15/Jun/2024:08:04:01 +0000] "POST /api/payments HTTP/1.1" 503 80 "-" "Mozilla/5.0" 10.000')
    _a('192.168.1.42 - - [15/Jun/2024:08:04:02 +0000] "GET /api/orders HTTP/1.1" 502 90 "-" "Mozilla/5.0" 30.000')
    _a('192.168.1.43 - - [15/Jun/2024:08:04:03 +0000] "GET /api/products HTTP/1.1" 200 8800 "-" "Mozilla/5.0" 0.030')
    _a('192.168.1.44 - - [15/Jun/2024:08:04:04 +0000] "GET /api/users HTTP/1.1" 200 1150 "-" "Mozilla/5.0" 0.020')

    # More normal
    _a('10.0.0.1 - - [15/Jun/2024:08:05:00 +0000] "GET /health HTTP/1.1" 200 15 "-" "kube-probe/1.28" 0.001')
    _a('192.168.1.50 - - [15/Jun/2024:08:05:01 +0000] "GET /api/products HTTP/1.1" 200 8850 "-" "Mozilla/5.0" 0.022')
    _a('192.168.1.51 - - [15/Jun/2024:08:05:02 +0000] "POST /api/orders HTTP/1.1" 201 220 "-" "Mozilla/5.0" 0.095')
    _a('192.168.1.52 - - [15/Jun/2024:08:05:03 +0000] "GET /api/users/me HTTP/1.1" 200 450 "-" "Mozilla/5.0" 0.010')
    _a('192.168.1.53 - - [15/Jun/2024:08:05:04 +0000] "GET /api/notifications HTTP/1.1" 200 234 "-" "Mozilla/5.0" 0.008')

    return "\n".join(lines)


def _build_syslog_logs() -> str:
    """Generate sample syslog messages."""
    lines = []
    _a = lines.append

    _a('Jun 15 08:00:00 web-prod-01 nginx[1234]: INFO Server started on port 443')
    _a('Jun 15 08:00:01 web-prod-01 systemd[1]: Started nginx.service - A high performance web server')
    _a('Jun 15 08:00:02 db-prod-01 postgres[5678]: INFO database system is ready to accept connections')
    _a('Jun 15 08:01:00 web-prod-01 sshd[9012]: INFO Accepted publickey for deploy from 10.0.1.50 port 52341')
    _a('Jun 15 08:05:00 app-prod-01 myapp[3456]: INFO Processing batch job batch-20240615-001')
    _a('Jun 15 08:05:30 app-prod-01 myapp[3456]: INFO Batch job completed: 1500 records processed in 30s')
    _a('Jun 15 08:10:00 db-prod-01 postgres[5678]: WARN checkpoints are occurring too frequently (every 30s)')
    _a('Jun 15 08:15:00 web-prod-01 nginx[1234]: WARN upstream timed out (110: Connection timed out) while reading response header')
    _a('Jun 15 08:20:00 app-prod-01 myapp[3456]: ERROR Failed to connect to Redis at cache.internal:6379 - Connection refused')
    _a('Jun 15 08:20:01 app-prod-01 myapp[3456]: WARN Fallback to database for session storage')
    _a('Jun 15 08:25:00 app-prod-01 myapp[3456]: INFO Redis connection restored')
    _a('Jun 15 08:30:00 web-prod-01 kernel: INFO TCP: out of memory -- consider tuning tcp_mem')
    _a('Jun 15 08:30:01 web-prod-01 oom-killer[0]: ERROR Out of memory: Kill process 3456 (myapp) score 850')
    _a('Jun 15 08:30:02 web-prod-01 systemd[1]: INFO myapp.service: Main process exited, code=killed, status=9/KILL')
    _a('Jun 15 08:30:05 web-prod-01 systemd[1]: INFO myapp.service: Scheduled restart job')
    _a('Jun 15 08:30:10 app-prod-01 myapp[7890]: INFO Application starting after restart')
    _a('Jun 15 08:35:00 db-prod-01 postgres[5678]: INFO automatic vacuum of table "mydb.public.orders": removed 12345 row versions')
    _a('Jun 15 08:40:00 app-prod-01 crond[100]: INFO Job backup-daily completed successfully')
    _a('Jun 15 08:45:00 web-prod-01 nginx[1234]: ERROR connect() failed (111: Connection refused) while connecting to upstream')
    _a('Jun 15 08:50:00 app-prod-01 myapp[7890]: INFO Health check passed: CPU=35% MEM=62% DISK=45%')

    return "\n".join(lines)


def _build_common_logs() -> str:
    """Generate sample common text format logs."""
    lines = []
    _a = lines.append

    _a('2024-06-15 08:00:00.000 INFO [main] Application initialized successfully')
    _a('2024-06-15 08:00:01.000 INFO [main] Loading configuration from /etc/app/config.yaml')
    _a('2024-06-15 08:00:02.000 DEBUG [db] Establishing connection pool: min=5 max=50')
    _a('2024-06-15 08:00:03.000 INFO [http] Server listening on 0.0.0.0:8080')
    _a('2024-06-15 08:05:00.000 INFO [handler] Processing request: GET /api/users user_id=42')
    _a('2024-06-15 08:05:01.000 DEBUG [cache] Cache hit for key: user:42:profile')
    _a('2024-06-15 08:10:00.000 INFO [handler] Processing request: POST /api/orders order_id=1001')
    _a('2024-06-15 08:10:01.000 WARN [db] Slow query detected: 1250ms for SELECT * FROM orders JOIN products')
    _a('2024-06-15 08:15:00.000 INFO [scheduler] Running scheduled task: cleanup-expired-sessions')
    _a('2024-06-15 08:15:05.000 INFO [scheduler] Cleaned 342 expired sessions')
    _a('2024-06-15 08:20:00.000 ERROR [handler] Request failed: POST /api/payments - PaymentGatewayException: timeout after 30000ms')
    _a('2024-06-15 08:20:01.000 ERROR [handler] Request failed: POST /api/payments - PaymentGatewayException: timeout after 30000ms')
    _a('2024-06-15 08:20:02.000 WARN [circuit-breaker] Circuit opened for payment-service after 3 consecutive failures')
    _a('2024-06-15 08:25:00.000 INFO [handler] Processing request: GET /api/products page=1 limit=20')
    _a('2024-06-15 08:30:00.000 ERROR [db] Connection lost to primary database at db-primary.internal:5432')
    _a('2024-06-15 08:30:01.000 WARN [db] Failing over to read replica db-replica.internal:5432')
    _a('2024-06-15 08:30:05.000 INFO [db] Connected to read replica successfully')
    _a('2024-06-15 08:35:00.000 INFO [db] Primary database connection restored')
    _a('2024-06-15 08:40:00.000 INFO [metrics] System health: cpu=55% memory=72% disk=41% goroutines=156')
    _a('2024-06-15 08:45:00.000 FATAL [main] Unrecoverable error: disk space exhausted on /var/log partition')

    return "\n".join(lines)


# Demo registry
DEMOS: dict[str, tuple[str, str]] = {
    "json": ("app-logs.json", _build_json_logs()),
    "apache": ("access.log", _build_apache_logs()),
    "syslog": ("syslog.log", _build_syslog_logs()),
    "common": ("application.log", _build_common_logs()),
}
