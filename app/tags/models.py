import re
from pydantic import BaseModel, Field, validator


class TagCreateRequest(BaseModel):
    """Request model for creating a new tag."""
    name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Tag name (1-50 characters, alphanumeric + spaces/hyphens only)"
    )

    @validator('name', pre=True)
    def validate_and_trim_name(cls, v):
        if not isinstance(v, str):
            raise ValueError('Name must be a string')

        # Trim whitespace
        v = v.strip()

        # Check if empty after trimming
        if not v:
            raise ValueError('Name cannot be empty')

        # Check length after trimming
        if len(v) > 50:
            raise ValueError('Name cannot be longer than 50 characters')

        # Validate pattern: ASCII alphanumeric + spaces/hyphens only
        if not re.match(r'^[a-zA-Z0-9\s\-]+$', v):
            raise ValueError('Only letters, numbers, spaces, and hyphens allowed')

        return v


class TagResponse(BaseModel):
    """Response model for tag objects."""
    id: int = Field(..., description="Unique tag ID")
    name: str = Field(..., description="Tag name")

    class Config:
        from_attributes = True