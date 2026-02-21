from pydantic import BaseModel


class AuthenticatedIdentity(BaseModel):
    subject: str
    token: str
    claims: dict

