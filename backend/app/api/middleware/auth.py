"""JWT authentication middleware."""

# TODO: implement JWT verification using python-jose
# Middleware should:
# 1. Extract Bearer token from Authorization header
# 2. Verify signature with SECRET_KEY from settings
# 3. Attach decoded payload to request.state.user
# 4. Raise HTTP 401 on invalid/missing token (except /health and /docs)
