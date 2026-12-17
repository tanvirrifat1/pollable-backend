# 🚀 Uvicorn WebSocket Server Setup for Votely

Uvicorn is a modern, fast ASGI server that provides excellent WebSocket support. This guide covers setup and usage.

## 📦 Installation

### Option 1: Direct Installation
```bash
pip install uvicorn[standard]
```

### Option 2: From requirements.txt
```bash
pip install -r requirements.txt  # Already includes uvicorn
```

### Verify Installation
```bash
uvicorn --version
# Output: uvicorn, version 0.27.0
```

## 🎯 Basic Usage

### Quick Start - Development
```bash
# Simple startup (with auto-reload)
uvicorn votely_backend.asgi:application --reload

# Run on custom host/port
uvicorn votely_backend.asgi:application --host 0.0.0.0 --port 8500 --reload
```

### Production-Grade Startup
```bash
# With multiple workers and optimization
uvicorn votely_backend.asgi:application \
    --host 0.0.0.0 \
    --port 8500 \
    --workers 4 \
    --loop uvloop \
    --http httptools \
    --log-level info
```

## 📋 Common Commands

### Development Environment
```bash
# With auto-reload and debug logging
uvicorn votely_backend.asgi:application \
    --reload \
    --log-level debug \
    --access-log
```

### Production Environment
```bash
# Without reload, multiple workers, optimization
uvicorn votely_backend.asgi:application \
    --host 0.0.0.0 \
    --port 8500 \
    --workers 4 \
    --loop uvloop \
    --http httptools \
    --log-level info \
    --access-log \
    --limit-concurrency 1000 \
    --limit-max-requests 10000
```

### Using the Provided Script
```bash
# Make script executable
chmod +x run_uvicorn.sh

# Run server
./run_uvicorn.sh
```

## 🔧 Configuration Options

### Common Parameters

```bash
uvicorn votely_backend.asgi:application \
    # Server binding
    --host 0.0.0.0              # Listen on all interfaces
    --port 8500                 # Port number
    
    # Workers (for production)
    --workers 4                 # Number of worker processes
    --worker-class uvicorn.workers.UvicornWorker
    
    # Performance
    --loop uvloop              # Use uvloop for better performance
    --http httptools           # Use httptools parser
    --lifespan on              # Enable lifespan events
    
    # Development
    --reload                   # Auto-reload on code changes
    --reload-dirs src,social   # Watch specific directories
    
    # Logging
    --log-level info           # debug, info, warning, error, critical
    --access-log              # Enable access logs
    --use-colors              # Colorized output
    
    # Connection limits
    --limit-concurrency 1000   # Max connections
    --limit-max-requests 10000 # Restart after N requests
    
    # SSL/TLS
    --ssl-keyfile key.pem
    --ssl-certfile cert.pem
    --ssl-version 17           # TLS version
    --ssl-cert-reqs 2
```

## 📊 Performance Optimization

### Install Performance Dependencies
```bash
pip install uvloop httptools
```

### For Best Performance
```bash
uvicorn votely_backend.asgi:application \
    --loop uvloop \
    --http httptools \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker
```

### Benchmark (Development)
```bash
# Simple test
ab -n 1000 -c 100 http://localhost:8500/

# WebSocket test
wscat -c ws://localhost:8500/ws/notifications/?token=your_token
```

## 🌐 WebSocket Testing

### Test with wscat
```bash
# Install wscat
npm install -g wscat

# Connect to WebSocket
wscat -c "ws://localhost:8500/ws/notifications/?token=YOUR_JWT_TOKEN"

# Once connected, send test message
{"action": "get_unread"}
```

### Test with Python
```python
import asyncio
import websockets
import json

async def test_websocket():
    token = "your_jwt_token_here"
    uri = f"ws://localhost:8500/ws/notifications/?token={token}"
    
    async with websockets.connect(uri) as websocket:
        # Send action
        await websocket.send(json.dumps({"action": "get_unread"}))
        
        # Receive response
        response = await websocket.recv()
        print("Response:", json.loads(response))

# Run
asyncio.run(test_websocket())
```

### Test with JavaScript
```javascript
const token = 'your_jwt_token';
const ws = new WebSocket(
  `ws://localhost:8500/ws/notifications/?token=${token}`
);

ws.onopen = () => {
  console.log('Connected');
  ws.send(JSON.stringify({ action: 'get_unread' }));
};

ws.onmessage = (event) => {
  console.log('Message:', JSON.parse(event.data));
};

ws.onerror = (error) => {
  console.error('Error:', error);
};
```

## 🔒 Docker Setup (Optional)

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

# Expose port
EXPOSE 8500

# Run Uvicorn
CMD ["uvicorn", "votely_backend.asgi:application", \
     "--host", "0.0.0.0", \
     "--port", "8500", \
     "--workers", "4", \
     "--loop", "uvloop", \
     "--http", "httptools"]
```

### Docker Compose
```yaml
version: '3.8'

services:
  web:
    build: .
    command: >
      uvicorn votely_backend.asgi:application
      --host 0.0.0.0
      --port 8500
      --workers 4
      --loop uvloop
      --http httptools
    ports:
      - "8500:8500"
    environment:
      - DEBUG=False
      - DATABASE_URL=postgresql://user:password@db:5432/votely
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    restart: always

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=votely
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: always

  redis:
    image: redis:7-alpine
    restart: always

volumes:
  postgres_data:
```

## 🛠️ Systemd Service (Production)

### Create Service File
```ini
# /etc/systemd/system/votely-uvicorn.service
[Unit]
Description=Votely Uvicorn ASGI Server
After=network.target redis.service postgresql.service

[Service]
Type=notify
User=www-data
WorkingDirectory=/var/www/votely
Environment=DJANGO_SETTINGS_MODULE=votely_backend.settings
Environment=PYTHONUNBUFFERED=1

ExecStart=/var/www/votely/venv/bin/uvicorn \
    votely_backend.asgi:application \
    --host 127.0.0.1 \
    --port 8500 \
    --workers 4 \
    --loop uvloop \
    --http httptools \
    --access-log

Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### Enable Service
```bash
sudo systemctl daemon-reload
sudo systemctl enable votely-uvicorn
sudo systemctl start votely-uvicorn
sudo systemctl status votely-uvicorn
```

## 🔍 Monitoring

### Check Server Status
```bash
# View logs
journalctl -u votely-uvicorn -f

# Check if running
systemctl is-active votely-uvicorn

# View resource usage
top -p $(pgrep -f 'uvicorn')
```

### Performance Monitoring
```bash
# Install monitoring tools
pip install prometheus-client uvicorn-prometheus

# Access metrics
curl http://localhost:8500/metrics
```

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Find process using port 8500
lsof -i :8500

# Kill process
kill -9 <PID>

# Or use different port
uvicorn votely_backend.asgi:application --port 8501
```

### Redis Connection Error
```bash
# Check Redis
redis-cli ping

# Start Redis if needed
redis-server

# Check connection in code
python manage.py shell
>>> from channels_redis.core import ChannelLayer
>>> # Should connect successfully
```

### WebSocket Connection Issues
```bash
# Check ASGI configuration
# Verify votely_backend/asgi.py imports

# Check WebSocket endpoint
# Ensure ws://localhost:8500/ws/{service}/ is correct

# View full logs
uvicorn votely_backend.asgi:application --log-level debug
```

### Memory Leak Issues
```bash
# Monitor memory usage
watch -n 1 'ps aux | grep uvicorn'

# Use limit-max-requests to restart workers
uvicorn votely_backend.asgi:application \
    --workers 4 \
    --limit-max-requests 10000
```

## 📈 Comparison: Uvicorn vs Daphne

| Feature | Uvicorn | Daphne |
|---------|---------|--------|
| ASGI Support | ✅ Full | ✅ Full |
| WebSocket | ✅ Excellent | ✅ Good |
| Performance | ✅ Faster | ✓ Good |
| HTTP/2 | ✅ Yes | ✗ No |
| Production Ready | ✅ Yes | ✅ Yes |
| Workers | ✅ Multiple | ✓ Limited |
| Community | ✅ Large | ✓ Medium |

## 🎯 Recommended Setups

### Development
```bash
./run_uvicorn.sh
# Or
uvicorn votely_backend.asgi:application --reload
```

### Staging
```bash
uvicorn votely_backend.asgi:application \
    --host 0.0.0.0 \
    --port 8500 \
    --workers 2 \
    --loop uvloop \
    --http httptools \
    --log-level info
```

### Production
```bash
uvicorn votely_backend.asgi:application \
    --host 127.0.0.1 \
    --port 8500 \
    --workers 4 \
    --loop uvloop \
    --http httptools \
    --access-log \
    --limit-concurrency 500 \
    --limit-max-requests 10000
# Behind Nginx reverse proxy
```

## 📖 Additional Resources

- **Uvicorn Documentation**: https://www.uvicorn.org/
- **ASGI Specification**: https://asgi.readthedocs.io/
- **Channels Documentation**: https://channels.readthedocs.io/
- **WebSocket Protocol**: https://tools.ietf.org/html/rfc6455

## ✅ Checklist

- [ ] Uvicorn installed
- [ ] Redis running
- [ ] Django migrations applied
- [ ] Environment variables configured
- [ ] Server starts without errors
- [ ] API accessible at http://localhost:8500
- [ ] WebSocket connection test passed
- [ ] Swagger docs available at /

---

**Last Updated**: March 8, 2026  
**Uvicorn Version**: 0.27.0+  
**Status**: ✅ Ready to Use
