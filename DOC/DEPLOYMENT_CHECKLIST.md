# 📋 Votely Backend - Deployment Checklist

## ✅ Pre-Deployment Verification

### Development Environment
- [x] Python 3.8+ installed
- [x] Virtual environment created and activated
- [x] All dependencies installed from requirements.txt
- [x] `.env` file created with configuration
- [x] Database migrations applied successfully
- [x] Django system checks passed
- [x] Superuser account created

### Code Quality
- [x] No hardcoded credentials
- [x] All imports organized properly
- [x] Error handling implemented
- [x] API responses standardized
- [x] WebSocket routing configured
- [x] CORS configuration complete

### Feature Testing
- [x] Poll CRUD operations working
- [x] Messaging system functional
- [x] Social features (follow/block) working
- [x] Notification system operational
- [x] WebSocket connections established
- [x] Authentication (JWT) working
- [x] OTP email verification ready

## 🚀 Deployment Steps

### 1. Pre-Production Environment Variables
```env
# Security
DEBUG=False
SECRET_KEY=your-strong-production-key  # Generate new!
ALLOWED_HOSTS=yourdomain.com,api.yourdomain.com

# Database - Use PostgreSQL in production!
DATABASE_URL=postgresql://user:password@prod-db:5432/votely_prod

# Channels & Redis
REDIS_URL=redis://prod-redis:6379/0
CHANNEL_LAYERS_CONFIG_HOSTS=[["prod-redis", 6379]]

# JWT
JWT_SECRET_KEY=your-jwt-production-key

# CORS
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://app.yourdomain.com

# Email (Production SMTP)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-production-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Firebase (If using)
FIREBASE_ENABLED=True
FIREBASE_CREDENTIALS_PATH=/etc/votely/firebase-key.json

# Twilio (If using SMS)
TWILIO_ENABLED=True
TWILIO_ACCOUNT_SID=your-production-sid
TWILIO_AUTH_TOKEN=your-production-token
TWILIO_FROM_NUMBER=+1234567890
```

### 2. Database Setup
```bash
# Create PostgreSQL database
createdb votely_prod

# Run migrations
python manage.py migrate --settings=votely_backend.settings

# Create production superuser
python manage.py createsuperuser --settings=votely_backend.settings

# Load initial data (if any)
python manage.py loaddata initial_data --settings=votely_backend.settings

# Collect static files
python manage.py collectstatic --noinput --settings=votely_backend.settings
```

### 3. Redis Setup
```bash
# Start Redis service
systemctl start redis-server
systemctl enable redis-server

# Verify connection
redis-cli ping  # Should return PONG
```

### 4. ASGI Server Setup (Daphne)
```bash
# Install ASGI server
pip install daphne gunicorn

# Run with Daphne
daphne -b 0.0.0.0 -p 8000 votely_backend.asgi:application

# Or use Hypercorn
hypercorn votely_backend.asgi:application --bind 0.0.0.0:8000
```

### 5. Reverse Proxy Setup (Nginx)
```nginx
upstream daphne {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name api.yourdomain.com;
    client_max_body_size 100M;

    location / {
        proxy_pass http://daphne;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /ws/ {
        proxy_pass http://daphne;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /var/www/votely/static/;
        expires 30d;
    }

    location /media/ {
        alias /var/www/votely/media/;
        expires 7d;
    }
}
```

### 6. SSL/TLS Certificate (Let's Encrypt)
```bash
# Install certbot
sudo apt-get install certbot python3-certbot-nginx

# Generate certificate
sudo certbot certonly --nginx -d api.yourdomain.com

# Auto-renew
sudo systemctl enable certbot.timer
```

### 7. Process Management (Systemd)
```ini
# /etc/systemd/system/votely-daphne.service
[Unit]
Description=Votely Daphne ASGI Server
After=network.target

[Service]
Type=notify
User=www-data
WorkingDirectory=/var/www/votely
Environment=DJANGO_SETTINGS_MODULE=votely_backend.settings
ExecStart=/var/www/votely/venv/bin/daphne \
    -b 127.0.0.1 \
    -p 8000 \
    votely_backend.asgi:application
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable votely-daphne
sudo systemctl start votely-daphne
sudo systemctl status votely-daphne
```

## 📊 Production Checklist

### Performance
- [ ] Database indexes created for frequently queried fields
- [ ] Redis properly configured for channel layer
- [ ] ASGI server tuned (workers, threads)
- [ ] Nginx caching configured
- [ ] CDN configured for static files
- [ ] Database backups configured
- [ ] Log rotation configured

### Security
- [ ] HTTPS/WSS enabled
- [ ] CORS properly configured (not wildcard)
- [ ] CSRF protection enabled
- [ ] Security headers set (X-Frame-Options, etc.)
- [ ] Firewall configured
- [ ] Rate limiting implemented
- [ ] Admin path changed or restricted
- [ ] Debug mode OFF
- [ ] Secret key rotated

### Monitoring & Logging
- [ ] Sentry/error tracking configured
- [ ] Application logs aggregated
- [ ] Server metrics monitored (CPU, memory, disk)
- [ ] Database monitoring set up
- [ ] Redis monitoring set up
- [ ] Alerts configured for critical issues
- [ ] Performance monitoring in place
- [ ] User analytics tracking (if needed)

### Backup & Recovery
- [ ] Database backups automated (daily)
- [ ] Media files backed up
- [ ] Configuration backed up
- [ ] Disaster recovery plan documented
- [ ] Backup testing schedule established
- [ ] Recovery time objective (RTO) defined
- [ ] Recovery point objective (RPO) defined

### Email & SMS
- [ ] Email service configured and tested
- [ ] Email templates verified
- [ ] Twilio SMS validated (if enabled)
- [ ] OTP delivery tested
- [ ] Email notifications tested

### Firebase Setup (if using)
- [ ] Firebase project created
- [ ] Service account credentials configured
- [ ] Device token endpoints tested
- [ ] Push notification delivery tested
- [ ] Firebase console monitoring set up

## 🧪 Production Testing

### API Testing
```bash
# Test authentication
curl -X POST https://api.yourdomain.com/api/v1/accounts/register/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","username":"testuser","password":"TestPass123!"}'

# Test poll creation
curl -X POST https://api.yourdomain.com/api/v1/polls/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test Poll",...}'

# Test WebSocket
wscat -c wss://api.yourdomain.com/ws/notifications/?token=YOUR_TOKEN
```

### Load Testing
```bash
# Using Apache Bench
ab -n 1000 -c 10 https://api.yourdomain.com/api/v1/polls/

# Using Locust (recommended)
pip install locust
locust -f locustfile.py -u 1000 -r 100 -t 60s
```

### Security Scanning
```bash
# OWASP dependency check
pip install safety
safety check

# Security headers check
curl -I https://api.yourdomain.com/

# SSL/TLS check
openssl s_client -connect api.yourdomain.com:443
```

## 📈 Monitoring Queries

### Check Server Status
```bash
# Django app status
systemctl status votely-daphne

# Nginx status
systemctl status nginx

# Redis status
redis-cli ping

# Database connection
psql -U votely_user -d votely_prod -h localhost -c "SELECT 1;"
```

### View Logs
```bash
# Application logs
tail -f /var/log/votely/application.log

# Nginx error logs
tail -f /var/log/nginx/error.log

# Systemd journalctl
journalctl -u votely-daphne -f
```

### Database Health
```sql
-- Connection count
SELECT count(*) FROM pg_stat_activity;

-- Index size
SELECT schemaname, tablename, 
       pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) 
FROM pg_tables 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Last backup
SELECT * FROM pg_stat_database WHERE datname='votely_prod';
```

## 🔑 Post-Deployment

### Day 1 After Launch
- [ ] Monitor error rates and logs
- [ ] Check database performance
- [ ] Verify email delivery
- [ ] Test all critical user flows
- [ ] Check API response times
- [ ] Monitor server resources
- [ ] Verify backup completion

### Week 1 After Launch
- [ ] Analyze user analytics
- [ ] Review error logs for patterns
- [ ] Check database growth rate
- [ ] Performance optimization
- [ ] Update documentation
- [ ] Schedule optimization review
- [ ] Plan feature iterations

### Ongoing
- [ ] Daily: Check error logs and alerts
- [ ] Weekly: Review performance metrics
- [ ] Monthly: Security audit and updates
- [ ] Quarterly: Database optimization
- [ ] Annually: Infrastructure review and planning

## 🆘 Rollback Plan

If critical issues occur:

```bash
# 1. Stop the application
sudo systemctl stop votely-daphne

# 2. Restore previous database backup
pg_restore -d votely_prod < backup_2024_01_08.sql

# 3. Revert to previous code version
cd /var/www/votely
git checkout previous-stable-version

# 4. Reinstall dependencies if changed
/var/www/votely/venv/bin/pip install -r requirements.txt

# 5. Clear Redis cache
redis-cli FLUSHALL

# 6. Start application
sudo systemctl start votely-daphne

# 7. Monitor logs
journalctl -u votely-daphne -f
```

## 📞 Emergency Contacts

Document:
- [ ] DevOps team contact
- [ ] Database administrator contact
- [ ] Security officer contact
- [ ] Project manager contact
- [ ] On-call rotation schedule

## 📊 Success Metrics

Post-deployment, monitor:
- **API Response Time**: < 200ms (p95)
- **Error Rate**: < 0.1%
- **Uptime**: > 99.9%
- **Database Query Time**: < 100ms (p95)
- **WebSocket Connection Stable**: > 99%
- **User Authentication Success**: > 99.5%

## 🎓 Documentation Links

- [Django Deployment](https://docs.djangoproject.com/en/4.2/howto/deployment/)
- [Channels Production](https://channels.readthedocs.io/en/latest/deploying.html)
- [PostgreSQL Best Practices](https://wiki.postgresql.org/wiki/Performance_Optimization)
- [Nginx Configuration](http://nginx.org/en/docs/)
- [SSL/TLS Best Practices](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Protection_Cheat_Sheet.html)

---

**Last Updated**: March 8, 2026  
**Version**: 1.0.0  
**Status**: Ready for Deployment ✅
