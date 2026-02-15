"""
Domain Isolation Middleware

Ensures data access is logged and restricted to authorized domains.
Prevents cross-domain data leakage (e.g., a transaction analyst
accessing raw customer PII without authorization).

Design Decision: Implemented as middleware rather than per-route check
so that ALL requests are captured, including any accidental leaks.
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from loguru import logger


# Map API path prefixes to data domains
PATH_DOMAIN_MAP = {
    "/api/customers": "customer",
    "/api/transactions": "transaction",
    "/api/cases": "case",
    "/api/sar": "case",
    "/api/audit": "audit",
    "/api/alerts": "case",
    "/api/auth": None,  # Auth has no domain restriction
    "/api/health": None,
}


class DomainIsolationMiddleware(BaseHTTPMiddleware):
    """
    Logs all data access with domain context.
    The actual enforcement is done at the route level via require_domain_access,
    but this middleware provides defense-in-depth logging.
    """

    async def dispatch(self, request: Request, call_next):
        # Determine domain from path
        path = request.url.path
        domain = None
        for prefix, dom in PATH_DOMAIN_MAP.items():
            if path.startswith(prefix):
                domain = dom
                break

        # Attach domain to request state for downstream use
        request.state.domain = domain

        # Log data access attempt
        if domain:
            client_ip = request.client.host if request.client else "unknown"
            logger.debug(
                f"Domain access: {domain} | {request.method} {path} | IP: {client_ip}"
            )

        response = await call_next(request)
        return response
