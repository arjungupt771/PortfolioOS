from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.user import User


async def get_or_create_default_user(db: AsyncSession) -> User:
    """Return the primary PortfolioOS owner account, creating it on first run."""
    stmt = select(User).limit(1)
    user = (await db.execute(stmt)).scalar_one_or_none()
    if user:
        return user

    user = User(email="owner@portfolioos.local", name="Portfolio Owner")
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user
