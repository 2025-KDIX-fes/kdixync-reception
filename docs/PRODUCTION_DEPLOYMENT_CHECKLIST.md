# Production Deployment Checklist

## Pre-Deployment Validation

### Code Quality
- [ ] All tests passing: `npm test`
- [ ] Performance tests validated: `npm run test:performance`
- [ ] Load tests completed: `npm run test:load`
- [ ] Code reviewed and approved
- [ ] Security review completed
- [ ] Documentation updated

### Environment Validation
- [ ] Production environment validated: `npm run validate:prod`
- [ ] All required secrets configured
- [ ] Wrangler CLI authenticated
- [ ] Supabase production project ready
- [ ] Database schema deployed

## Deployment Process

### 1. Final Pre-Deployment Checks
```bash
# Validate environment
npm run validate:prod

# Run all tests
npm test
npm run test:performance

# Check current production status (if already deployed)
npm run health:check
```

### 2. Deploy to Production
```bash
# Deploy to production environment
npm run deploy:prod

# Verify deployment
wrangler deployments list --env production
```

### 3. Post-Deployment Verification
```bash
# Run comprehensive health checks
npm run health:check

# Test key endpoints manually
curl -H "X-API-Key: test-key" https://kdix-fes-backend-api-prod.workers.dev/api/v1/health
curl https://kdix-fes-backend-api-prod.workers.dev/api/v1/metrics
```

## Production Configuration Checklist

### Cloudflare Workers
- [ ] Production worker deployed successfully
- [ ] Custom domain configured (if applicable)
- [ ] Rate limiting enabled (100 req/min per IP)
- [ ] CORS configured for production domains
- [ ] Environment variables set correctly

### Supabase Database
- [ ] Production database schema deployed
- [ ] Row Level Security (RLS) enabled on all tables
- [ ] Indexes created for performance
- [ ] Realtime features enabled
- [ ] Backup configuration verified

### Security Configuration
- [ ] API keys generated and secured
- [ ] Service role key properly configured
- [ ] HTTPS enforced
- [ ] Security headers configured
- [ ] Input validation enabled

### Monitoring and Alerting
- [ ] Sentry configured and receiving data
- [ ] Cloudflare Analytics enabled
- [ ] Health check monitoring active
- [ ] Alert thresholds configured
- [ ] Notification channels tested

## Monitoring Setup Checklist

### Sentry Configuration
- [ ] Sentry DSN configured
- [ ] Error tracking active
- [ ] Performance monitoring enabled
- [ ] Alert rules configured
- [ ] Team notifications set up

### Cloudflare Analytics
- [ ] Analytics dashboard accessible
- [ ] Custom metrics configured
- [ ] Alert rules set up
- [ ] Performance thresholds defined

### Health Monitoring
- [ ] API health checks responding
- [ ] Database connectivity verified
- [ ] Game systems health checks active
- [ ] External monitoring configured

## Performance Validation

### Load Testing
- [ ] 1000 concurrent users tested
- [ ] Response time < 200ms (95th percentile)
- [ ] Throughput > 1000 req/sec
- [ ] Error rate < 1%
- [ ] Memory usage within limits

### Database Performance
- [ ] Query performance optimized
- [ ] Index usage verified
- [ ] Connection pooling configured
- [ ] Slow query monitoring active

## Security Validation

### API Security
- [ ] Authentication working correctly
- [ ] Authorization rules enforced
- [ ] Rate limiting functional
- [ ] Input validation active
- [ ] Error messages sanitized

### Database Security
- [ ] RLS policies active
- [ ] Service role permissions correct
- [ ] Connection encryption verified
- [ ] Backup encryption enabled

## Business Logic Validation

### Core Functionality
- [ ] Group registration working
- [ ] Game score recording functional
- [ ] Queue management operational
- [ ] Venue capacity management active
- [ ] Action tracking working

### Integration Testing
- [ ] NFC card integration tested
- [ ] Realtime updates functional
- [ ] API key authentication working
- [ ] Error handling validated

## Rollback Preparation

### Rollback Plan
- [ ] Previous version identified
- [ ] Rollback procedure documented
- [ ] Database rollback plan ready
- [ ] Communication plan prepared

### Emergency Contacts
- [ ] Development team contacts updated
- [ ] Cloudflare support information ready
- [ ] Supabase support information ready
- [ ] Escalation procedures documented

## Documentation Updates

### Technical Documentation
- [ ] API documentation updated
- [ ] Deployment guide current
- [ ] Monitoring runbooks updated
- [ ] Troubleshooting guides current

### Operational Documentation
- [ ] Client configuration guides updated
- [ ] Staff training materials current
- [ ] Emergency procedures documented
- [ ] Contact information updated

## Final Sign-off

### Technical Sign-off
- [ ] Development team approval
- [ ] Security team approval
- [ ] Performance validation complete
- [ ] Monitoring validation complete

### Business Sign-off
- [ ] Product owner approval
- [ ] Operations team approval
- [ ] Event management approval
- [ ] Go-live authorization received

## Post-Deployment Tasks

### Immediate (0-2 hours)
- [ ] Monitor error rates and performance
- [ ] Verify all integrations working
- [ ] Check monitoring alerts
- [ ] Validate business functionality

### Short-term (2-24 hours)
- [ ] Review performance metrics
- [ ] Analyze usage patterns
- [ ] Check for any issues or errors
- [ ] Gather initial feedback

### Medium-term (1-7 days)
- [ ] Performance trend analysis
- [ ] Capacity planning review
- [ ] Security monitoring review
- [ ] Documentation updates based on learnings

---

## Quick Commands Reference

```bash
# Pre-deployment validation
npm run validate:prod

# Deploy to production
npm run deploy:prod

# Health checks
npm run health:check
npm run health:check:json

# View logs
wrangler tail --env production

# Check deployments
wrangler deployments list --env production

# Rollback if needed
wrangler rollback --env production
```

## Emergency Procedures

### If Deployment Fails
1. Check error messages in deployment logs
2. Verify all secrets are configured
3. Check Wrangler authentication
4. Validate wrangler.toml configuration
5. Contact development team if issues persist

### If Health Checks Fail
1. Check Cloudflare Workers status
2. Verify Supabase connectivity
3. Check environment variables
4. Review recent changes
5. Consider rollback if critical

### If Performance Issues Occur
1. Check Cloudflare Analytics
2. Review Sentry performance data
3. Check database performance
4. Verify rate limiting settings
5. Scale resources if needed