from typing import List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.repositories.item_repository import ItemRepository
from app.schemas.pagination import PaginationParams, PaginationResponse
from app.schemas.item_schemas import ItemCreateSchema, ItemUpdateSchema, ItemResponse
from app.core.pagination import PaginationUtil


class ItemService:
    """Service class for Item business logic."""

    def __init__(self, db: Session):
        self.repository = ItemRepository(db)

    def get_items(self, params: PaginationParams) -> PaginationResponse[ItemResponse]:
        """
        Get paginated list of items with optional search.

        Args:
            params: Pagination parameters

        Returns:
            PaginationResponse with ItemResponse objects

        Raises:
            HTTPException: If pagination parameters are invalid
        """
        try:
            # Validate pagination parameters
            PaginationUtil.validate_pagination_params(params)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=e.args[0]  # List of error dictionaries
            )

        # Get paginated items from repository
        paginated_result = self.repository.get_paginated_items(params)

        # Convert to response DTOs
        items_response = [
            ItemResponse.model_validate(item) for item in paginated_result.items
        ]

        return PaginationResponse(
            items=items_response,
            total_count=paginated_result.total_count,
            page=paginated_result.page,
            page_size=paginated_result.page_size,
            total_pages=paginated_result.total_pages,
            search_applied=paginated_result.search_applied
        )

    def create_item(self, item_data: ItemCreateSchema) -> ItemResponse:
        """
        Create a new item.

        Args:
            item_data: Item creation data

        Returns:
            Created item response
        """
        created_item = self.repository.create_item(item_data)
        return ItemResponse.model_validate(created_item)

    def get_item_by_id(self, item_id: int) -> ItemResponse:
        """
        Get an item by its ID.

        Args:
            item_id: Item ID

        Returns:
            Item response

        Raises:
            HTTPException: If item not found
        """
        item = self.repository.get_item_by_id(item_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No Item with this id: `{item_id}` found"
            )
        return ItemResponse.model_validate(item)

    def update_item(self, item_id: int, item_data: ItemUpdateSchema) -> ItemResponse:
        """
        Update an existing item.

        Args:
            item_id: Item ID
            item_data: Updated item data

        Returns:
            Updated item response

        Raises:
            HTTPException: If item not found
        """
        updated_item = self.repository.update_item(item_id, item_data)
        if not updated_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No Item with this id: `{item_id}` found"
            )
        return ItemResponse.model_validate(updated_item)

    def delete_item(self, item_id: int) -> dict:
        """
        Delete an item by ID.

        Args:
            item_id: Item ID

        Returns:
            Success message

        Raises:
            HTTPException: If item not found
        """
        deleted = self.repository.delete_item(item_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No Item with this id: `{item_id}` found"
            )
        return {"message": "Item deleted successfully"}