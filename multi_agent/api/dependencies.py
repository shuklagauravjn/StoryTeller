from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from multi_agent.auth.models import AuthenticatedIdentity


bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_identity(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthenticatedIdentity:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required.")
    claims = await request.app.state.authenticator.validate_access_token(credentials.credentials)
    return AuthenticatedIdentity(subject=claims["sub"], token=credentials.credentials, claims=claims)

