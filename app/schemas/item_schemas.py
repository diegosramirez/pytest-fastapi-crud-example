from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ItemBaseSchema(BaseModel):
    """Base schema for Item model."""

    id: Optional[int] = None
    name: str = Field(..., description="The name of the item", min_length=1, max_length=255)
    description: Optional[str] = Field(None, description="Optional description of the item", max_length=500)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        orm_mode = True
        populate_by_name = True
        arbitrary_types_allowed = True


class ItemCreateSchema(BaseModel):
    """Schema for creating a new item."""

    name: str = Field(..., description="The name of the item", min_length=1, max_length=255)
    description: Optional[str] = Field(None, description="Optional description of the item", max_length=500)


class ItemUpdateSchema(BaseModel):
    """Schema for updating an item."""

    name: Optional[str] = Field(None, description="The name of the item", min_length=1, max_length=255)
    description: Optional[str] = Field(None, description="Optional description of the item", max_length=500)


class ItemResponse(BaseModel):
    """Schema for item API responses."""

    id: int
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True