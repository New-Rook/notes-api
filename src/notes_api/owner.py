import os
import uuid
from typing import Annotated

from fastapi import Depends


def get_owner_id() -> uuid.UUID:
    # Temporary: every request acts as the user in DEV_OWNER_ID.
    # Week 3 replaces this with the signed-in user's id from their token.
    return uuid.UUID(os.environ["DEV_OWNER_ID"])


OwnerId = Annotated[uuid.UUID, Depends(get_owner_id)]
