import os
import sys
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

load_dotenv()
SECRET_KEY = os.environ["SECRET_KEY"]

bearer = HTTPBearer()


def create_token(customer_id: int) -> str:
    """Create a signed demo token for one customer. It expires after 7 days."""
    expires = datetime.now(timezone.utc) + timedelta(days=7)
    return jwt.encode({"sub": str(customer_id), "exp": expires}, SECRET_KEY, algorithm="HS256")


def get_customer_id(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> int:
    """Read the customer's ID from the token, and reject fake or expired tokens."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return int(payload["sub"])


if __name__ == "__main__":
    print(create_token(int(sys.argv[1])))
