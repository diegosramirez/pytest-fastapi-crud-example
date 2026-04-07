from typing import List
from fastapi import APIRouter, status

from .models import TagCreateRequest, TagResponse
from .storage import create_tag, get_all_tags


router = APIRouter()


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=TagResponse,
    summary="Create a new tag",
    description="Create a new tag with sequential ID assignment. Names are automatically trimmed and validated."
)
def create_new_tag(tag_request: TagCreateRequest) -> TagResponse:
    """
    Create a new tag with the provided name.

    The name is automatically trimmed of leading/trailing whitespace and validated
    to ensure it contains only ASCII alphanumeric characters, spaces, and hyphens.
    """
    # Create tag - name is already validated and trimmed by Pydantic
    tag = create_tag(tag_request.name)
    return tag


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=List[TagResponse],
    summary="Get all tags",
    description="Retrieve all stored tags. Returns empty array if no tags exist."
)
def get_tags() -> List[TagResponse]:
    """
    Get all stored tags.

    Returns an array of tag objects, or an empty array if no tags exist.
    """
    return get_all_tags()