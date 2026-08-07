"""Rate limiting middleware — uses Redis to track request counts per client."""

# TODO: implement sliding window rate limiter
# Store: Redis key "rate:{client_ip}" with INCR + EXPIRE
# Limit: configurable per environment (e.g. 60 req/min in prod)
# Response: HTTP 429 with Retry-After header when exceeded
