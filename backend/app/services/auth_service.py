from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, status

from app.config import settings
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


class AuthService:
    async def authenticate(self, db, email: str, password: str) -> dict:
        user = await self.get_user_by_email(db, email)
        if not user or not verify_password(password, user["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        if not user.get("is_active", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is deactivated",
            )
        return user

    async def register(self, db, user_data) -> dict:
        existing = await self.get_user_by_email(db, user_data.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )

        user = {
            "email": user_data.email,
            "hashed_password": hash_password(user_data.password),
            "is_active": True,
            "roles": user_data.roles or ["user"],
        }
        result = await db.users.insert_one(user)
        user["id"] = str(result.inserted_id)
        return user

    async def refresh_token(self, db, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )

        user_id = payload.get("sub")
        user = await self.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

        access_token = create_access_token(data={"sub": str(user["id"]), "roles": user.get("roles", [])})
        new_refresh_token = create_refresh_token(data={"sub": str(user["id"])})

        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
        }

    async def change_password(self, db, user_id: UUID, current_password: str, new_password: str):
        user = await self.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        if not verify_password(current_password, user["hashed_password"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"hashed_password": hash_password(new_password)}},
        )

    async def get_user_by_id(self, db, user_id: UUID) -> Optional[dict]:
        from bson import ObjectId
        user = await db.users.find_one({"_id": ObjectId(str(user_id))})
        return user

    async def get_user_by_email(self, db, email: str) -> Optional[dict]:
        user = await db.users.find_one({"email": email})
        return user

    async def list_users(self, db, skip: int = 0, limit: int = 100) -> List[dict]:
        cursor = db.users.find().skip(skip).limit(limit)
        users = await cursor.to_list(length=limit)
        return users

    async def update_user(self, db, user_id: UUID, update_data) -> dict:
        from bson import ObjectId
        update_dict = {k: v for k, v in update_data.dict(exclude_unset=True).items() if v is not None}
        if not update_dict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update",
            )
        result = await db.users.update_one(
            {"_id": ObjectId(str(user_id))},
            {"$set": update_dict},
        )
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return await self.get_user_by_id(db, user_id)

    async def deactivate_user(self, db, user_id: UUID):
        from bson import ObjectId
        result = await db.users.update_one(
            {"_id": ObjectId(str(user_id))},
            {"$set": {"is_active": False}},
        )
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
