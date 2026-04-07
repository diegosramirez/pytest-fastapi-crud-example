import threading
from typing import Dict, List, Any
from .models import TagResponse


# Thread-safe in-memory storage
tags_storage: Dict[int, Dict[str, Any]] = {}
next_tag_id: int = 1
storage_lock = threading.Lock()


def create_tag(name: str) -> TagResponse:
    """
    Create a new tag with thread-safe ID generation.

    Args:
        name: The tag name (already validated and trimmed)

    Returns:
        TagResponse: The created tag with assigned ID
    """
    global next_tag_id

    with storage_lock:
        # Atomic ID assignment
        tag_id = next_tag_id
        next_tag_id += 1

        # Create tag record
        tag_data = {"id": tag_id, "name": name}
        tags_storage[tag_id] = tag_data

        return TagResponse(**tag_data)


def get_all_tags() -> List[TagResponse]:
    """
    Get all stored tags.

    Returns:
        List[TagResponse]: List of all tags, empty list if no tags exist
    """
    with storage_lock:
        # Convert stored data to TagResponse objects
        return [TagResponse(**tag_data) for tag_data in tags_storage.values()]