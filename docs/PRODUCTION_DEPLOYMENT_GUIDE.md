# Production Deployment Guide

## Overview

This guide covers the complete production deployment process for the KDIX Fes Backend API, including Cloudflare Workers deployment, Supabase configuration, and monitoring setup.

## Prerequisites

- Cloudflare account with Workers plan
- Supabase project (production instance)
- Sentry account (optional, for error monitoring)
- Node.js 18+ and npm installed
- Wrangler CLI configured with Cloudflare credentials

## 1. Pre-deployment Checklist

### Code Preparation
- [ ] All tests passing: `npm test`
- [ ] Performance tests validated: `npm run test:performance`
- [ ] Code reviewed and approved
- [ ] Version tagged in git

### Environment Setup
- [ ] Production Supabase project created
- [ ] Production database schema deployed
- [ ] API keys generated and documented
- [ ] Sentry project configured (optional)

## 2. Supabase Production Setup

### 2.1 Create Production Project
1. Go to [Supabase Dashboard](https://supabase.com/dashboard)
2. Create new project for production
3. Note down the project URL and keys
4. Configure database settings for production load

### 2.2 Deploy Database Schema
```bash
# Connect to your production Supabase project
psql "postgresql://postgres:[PASSWORD]@db.[PROJECT_REF].supabase.co:5432/postgres"

# Run the production setup script
\i database/production-setup.sql
```

### 2.3 Configure Row Level Security
The production setup script automatically enables RLS and creates necessary policies. Verify:
```sql
-- Check RLS is enabled
SELECT schemaname, tablename, rowsecurity 
FROM pg_tables 
WHERE schemaname = 'public' AND rowsecurity = true;

-- Check policies exist
SELECT schemaname, tablename, policyname 
FROM pg_policies 
WHERE schemaname = 'public';
```

## 3. Cloudflare Workers Deployment

### 3.1 Configure Production Secrets
Run the interactive setup script:
```bash
npm run setup:prod-secrets
```

Or set secrets manually:
```bash
# Required secrets
wrangler secret put SUPABASE_URL --env production
wrangler secret put SUPABASE_ANON_KEY --env production
wrangler secret put SUPABASE_SERVICE_ROLE_KEY --env production
wrangler secret put API_KEY_ENCRYPTION_SECRET --env production

# Optional secrets
wrangler secret put SENTRY_DSN --env production
wrangler secret put CORS_ORIGIN --env production
wrangler secret put LOG_LEVEL --env production
```

### 3.2 Deploy to Production
```bash
# Deploy to production environment
npm run deploy:prod

# Verify deployment
npm run health:prod
```

### 3.3 Configure Custom Domain (Optional)
1. In Cloudflare Dashboard, go to Workers & Pages
2. Select your production worker
3. Go to Settings > Triggers
4. Add custom domain: `api.kdixync.example.com`
5. Update DNS records as instructed

## 4. Production Configuration

### 4.1 Rate Limiting
Production is configured with rate limiting:
- 100 requests per minute per IP
- Configured in `wrangler.toml`
- Monitored via Cloudflare Analytics

### 4.2 CORS Configuration
```javascript
// Production CORS settings
const corsOrigins = [
  'https://kdixync.example.com',
  'https://dashboard.kdixync.example.com',
  'https://staff.kdixync.example.com'
];
```

### 4.3 API Key Management
Production API keys are managed in the database:
```sql
-- Generate production API keys
INSERT INTO api_keys (key_id, key_hash, name, client_type, description)
VALUES 
  ('kdxf_prod_game_01', SHA256('actual-secret-key'), 'Game Client 01', 'GAME_CLIENT', 'CodeHunter-01 production'),
  ('kdxf_prod_entrance', SHA256('actual-secret-key'), 'Entrance Reception', 'ENTRANCE_RECEPTION', 'Building entrance production');
```

## 5. Monitoring and Alerting Setup

### 5.1 Sentry Configuration
If using Sentry, configure:
```bash
# Set Sentry DSN
wrangler secret put SENTRY_DSN --env production

# Configure Sentry project settings
# - Error rate alerts (>5% error rate)
# - Performance alerts (>500ms response time)
# - Custom alerts for business logic errors
```

### 5.2 Cloudflare Analytics
Monitor via Cloudflare Dashboard:
- Request volume and patterns
- Error rates and status codes
- Response times and performance
- Geographic distribution

### 5.3 Health Check Monitoring
Set up external monitoring for:
```bash
# Health check endpoint
curl https://kdix-fes-backend-api-prod.workers.dev/api/v1/health

# Game systems health
curl https://kdix-fes-backend-api-prod.workers.dev/api/v1/health/games

# Metrics endpoint (for Prometheus/Grafana)
curl https://kdix-fes-backend-api-prod.workers.dev/api/v1/metrics
```

### 5.4 Database Monitoring
Monitor Supabase production metrics:
- Connection pool usage
- Query performance
- Storage usage
- Realtime connections

## 6. Security Checklist

### 6.1 API Security
- [ ] All API keys use secure generation and hashing
- [ ] Rate limiting configured and tested
- [ ] CORS properly configured for production domains
- [ ] Input validation on all endpoints
- [ ] SQL injection protection verified

### 6.2 Database Security
- [ ] Row Level Security (RLS) enabled on all tables
- [ ] Service role key properly secured
- [ ] Database backups configured
- [ ] Connection encryption verified

### 6.3 Infrastructure Security
- [ ] Cloudflare security features enabled
- [ ] DDoS protection active
- [ ] SSL/TLS certificates valid
- [ ] Security headers configured

## 7. Performance Optimization

### 7.1 Database Optimization
```sql
-- Check query performance
SELECT query, calls, total_time, mean_time 
FROM pg_stat_statements 
ORDER BY total_time DESC 
LIMIT 10;

-- Analyze table statistics
ANALYZE;

-- Check index usage
SELECT schemaname, tablename, indexname, idx_scan, idx_tup_read, idx_tup_fetch
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;
```

### 7.2 Workers Optimization
- Edge caching for static data
- Connection pooling for database
- Batch operations where possible
- Async processing for non-critical operations

## 8. Backup and Recovery

### 8.1 Database Backups
Supabase provides automatic backups:
- Point-in-time recovery available
- Daily automated backups
- Manual backup before major changes

### 8.2 Configuration Backups
- Export Cloudflare Workers configuration
- Document all environment variables
- Version control all deployment scripts

## 9. Rollback Procedures

### 9.1 Quick Rollback
```bash
# Rollback to previous version
wrangler rollback --env production

# Or deploy specific version
git checkout <previous-tag>
npm run deploy:prod
```

### 9.2 Database Rollback
```sql
-- If needed, restore from backup
-- Contact Supabase support for point-in-time recovery
```

## 10. Post-Deployment Verification

### 10.1 Functional Testing
```bash
# Run production health checks
curl -f https://kdix-fes-backend-api-prod.workers.dev/api/v1/health

# Test key endpoints
curl -H "X-API-Key: kdxf_prod_test" https://kdix-fes-backend-api-prod.workers.dev/api/v1/groups

# Verify database connectivity
curl https://kdix-fes-backend-api-prod.workers.dev/api/v1/health/games
```

### 10.2 Performance Testing
```bash
# Run load test against production
npm run test:load -- --target https://kdix-fes-backend-api-prod.workers.dev
```

### 10.3 Monitoring Verification
- [ ] Sentry receiving error reports
- [ ] Cloudflare Analytics showing traffic
- [ ] Database metrics updating
- [ ] Health checks passing

## 11. Maintenance Procedures

### 11.1 Regular Maintenance
- Weekly performance review
- Monthly security updates
- Quarterly capacity planning
- Database maintenance windows

### 11.2 Scaling Considerations
- Monitor request patterns
- Database connection limits
- Workers execution time limits
- Storage growth trends

## 12. Troubleshooting

### 12.1 Common Issues
- **High error rates**: Check Sentry for error patterns
- **Slow responses**: Review database query performance
- **Connection issues**: Verify Supabase connectivity
- **Rate limiting**: Adjust limits or investigate traffic patterns

### 12.2 Emergency Contacts
- Cloudflare Support: [Support Portal]
- Supabase Support: [Support Portal]
- Development Team: [Contact Information]

## 13. Documentation Updates

After successful deployment:
- [ ] Update API documentation
- [ ] Update client configuration guides
- [ ] Document any production-specific configurations
- [ ] Update monitoring runbooks

---

## Quick Reference Commands

```bash
# Deploy to production
npm run deploy:prod

# Check production health
npm run health:prod

# View production logs
wrangler tail --env production

# Update production secrets
npm run setup:prod-secrets

# Rollback deployment
wrangler rollback --env production
```