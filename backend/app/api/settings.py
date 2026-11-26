# backend/app/api/settings.py
"""User settings endpoints.
Provides GET and POST for per‑user key/value settings using the dedicated `UserSettings` table.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import Dict, Any

from backend.app.core.security import get_current_user_optional
from backend.app.database import get_db
from backend.app.models.user import User
from backend.app.models.user_settings import UserSettings
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert, update

router = APIRouter()

class SettingsUpdate(BaseModel):
    settings: Dict[str, Any] = Field(..., description="Key/value pairs to store for the user")

class SettingsResponse(BaseModel):
    settings: Dict[str, Any]

@router.get("/", response_model=SettingsResponse)
async def get_settings(user: User = Depends(get_current_user_optional)):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    async with get_db() as db:  # using the same session dependency for simplicity
        result = await db.execute(select(UserSettings).where(UserSettings.user_id == user.id))
        us = result.scalars().first()
        stored = us.settings if us else {}
    return SettingsResponse(settings=stored)

@router.post("/", response_model=SettingsResponse)
async def update_settings(
    payload: SettingsUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user_optional),
):
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    # Upsert UserSettings row for this user
    result = await db.execute(select(UserSettings).where(UserSettings.user_id == user.id))
    us = result.scalars().first()
    if us:
        stmt = (
            update(UserSettings)
            .where(UserSettings.user_id == user.id)
            .values(settings=payload.settings)
        )
    else:
        stmt = insert(UserSettings).values(user_id=user.id, settings=payload.settings)
    await db.execute(stmt)
    await db.commit()
    return SettingsResponse(settings=payload.settings)
