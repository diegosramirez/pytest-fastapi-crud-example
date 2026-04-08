from typing import List, TypeVar, Type
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from app.schemas.pagination import PaginationParams, PaginationResponse, PaginationMetadata

T = TypeVar('T')


class PaginationUtil:
    """Utility class for handling pagination logic."""

    @staticmethod
    def paginate(
        db: Session,
        model: Type[T],
        params: PaginationParams,
        search_column: str = None,
        order_by_column: str = "id"
    ) -> PaginationResponse[T]:
        """
        Paginate a SQLAlchemy model with optional search filtering.

        Args:
            db: Database session
            model: SQLAlchemy model class
            params: Pagination parameters
            search_column: Column name for search filtering (optional)
            order_by_column: Column name for ordering (default: "id")

        Returns:
            PaginationResponse with items and metadata
        """
        metadata = PaginationMetadata.from_params(params)

        # Build base query with consistent ordering
        query = db.query(model).order_by(getattr(model, order_by_column))

        # Apply search filter if provided and search column exists
        search_applied = False
        if metadata.search_term and search_column and hasattr(model, search_column):
            search_filter = getattr(model, search_column).ilike(f"%{metadata.search_term}%")
            query = query.filter(search_filter)
            search_applied = True

        # Get total count for pagination metadata
        total_count = query.count()

        # Apply pagination
        items = query.offset(metadata.offset).limit(metadata.limit).all()

        return PaginationResponse(
            items=items,
            total_count=total_count,
            page=params.page,
            page_size=params.page_size,
            total_pages=0,  # Will be calculated by validator
            search_applied=search_applied
        )

    @staticmethod
    def validate_pagination_params(params: PaginationParams) -> None:
        """
        Validate pagination parameters and raise appropriate errors.

        Args:
            params: Pagination parameters to validate

        Raises:
            ValueError: If parameters are invalid
        """
        errors = []

        if params.page < 1:
            errors.append({"field": "page", "message": "must be >= 1"})

        if params.page_size < 1 or params.page_size > 100:
            errors.append({"field": "page_size", "message": "must be between 1 and 100"})

        if errors:
            raise ValueError(errors)