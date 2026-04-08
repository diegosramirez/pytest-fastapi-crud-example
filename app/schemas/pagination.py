from typing import List, Optional, Generic, TypeVar
from pydantic import BaseModel, Field, field_validator, computed_field

T = TypeVar('T')


class PaginationParams(BaseModel):
    """Query parameters for pagination and search."""

    page: int = Field(default=1, ge=1, description="Page number (minimum: 1)")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page (range: 1-100)")
    search: Optional[str] = Field(default=None, description="Search term for name filtering")

    @field_validator('search', mode='before')
    @classmethod
    def validate_search(cls, v):
        """Clean and validate search parameter."""
        if v is not None:
            v = v.strip()
            if v == "":
                return None
        return v


class PaginationResponse(BaseModel, Generic[T]):
    """Generic paginated response structure."""

    items: List[T]
    total_count: int = Field(description="Total number of items matching search criteria")
    page: int = Field(description="Current page number")
    page_size: int = Field(description="Items per page")
    search_applied: bool = Field(description="Whether search filter was applied")

    @computed_field
    @property
    def total_pages(self) -> int:
        """Calculate total pages based on total_count and page_size."""
        if self.total_count == 0:
            return 0
        return (self.total_count + self.page_size - 1) // self.page_size

    class Config:
        from_attributes = True


class PaginationMetadata(BaseModel):
    """Pagination metadata for database queries."""

    offset: int
    limit: int
    search_term: Optional[str]

    @classmethod
    def from_params(cls, params: PaginationParams) -> 'PaginationMetadata':
        """Create metadata from pagination parameters."""
        offset = (params.page - 1) * params.page_size
        return cls(
            offset=offset,
            limit=params.page_size,
            search_term=params.search
        )