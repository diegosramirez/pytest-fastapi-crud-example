from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
from app.models import Item
from app.schemas.pagination import PaginationParams, PaginationResponse
from app.schemas.item_schemas import ItemCreateSchema, ItemUpdateSchema
from app.core.pagination import PaginationUtil


class ItemRepository:
    """Repository class for Item database operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_paginated_items(self, params: PaginationParams) -> PaginationResponse[Item]:
        """
        Get paginated list of items with optional search filtering.

        Args:
            params: Pagination parameters including search term

        Returns:
            PaginationResponse containing items and metadata
        """
        return PaginationUtil.paginate(
            db=self.db,
            model=Item,
            params=params,
            search_column="name",
            order_by_column="id"
        )

    def create_item(self, item_data: ItemCreateSchema) -> Item:
        """
        Create a new item.

        Args:
            item_data: Item creation data

        Returns:
            Created item instance
        """
        new_item = Item(
            name=item_data.name,
            description=item_data.description
        )
        self.db.add(new_item)
        self.db.commit()
        self.db.refresh(new_item)
        return new_item

    def get_item_by_id(self, item_id: int) -> Optional[Item]:
        """
        Get an item by its ID.

        Args:
            item_id: Item ID

        Returns:
            Item instance or None if not found
        """
        return self.db.query(Item).filter(Item.id == item_id).first()

    def update_item(self, item_id: int, item_data: ItemUpdateSchema) -> Optional[Item]:
        """
        Update an existing item.

        Args:
            item_id: Item ID
            item_data: Updated item data

        Returns:
            Updated item instance or None if not found
        """
        item = self.get_item_by_id(item_id)
        if not item:
            return None

        update_data = item_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(item, field, value)

        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_item(self, item_id: int) -> bool:
        """
        Delete an item by ID.

        Args:
            item_id: Item ID

        Returns:
            True if deleted, False if not found
        """
        item = self.get_item_by_id(item_id)
        if not item:
            return False

        self.db.delete(item)
        self.db.commit()
        return True

    def get_total_item_count(self) -> int:
        """
        Get total count of all items.

        Returns:
            Total number of items
        """
        return self.db.query(func.count(Item.id)).scalar()