import uuid
from typing import Annotated

from fastapi import Depends

from notes_api.auth import CurrentUser


async def get_owner_id(user: CurrentUser) -> uuid.UUID:
    return user.id


OwnerId = Annotated[uuid.UUID, Depends(get_owner_id)]
