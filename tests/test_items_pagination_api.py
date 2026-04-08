import pytest
import time
from sqlalchemy import text
from app.models import Item
from app.schemas.item_schemas import ItemCreateSchema
from app.services.item_service import ItemService


@pytest.fixture
def item_service(db_session):
    """Create an ItemService instance for testing."""
    return ItemService(db_session)


@pytest.fixture
def sample_items(db_session):
    """Create sample items for testing pagination and search."""
    items_data = [
        {"name": "Apple iPhone", "description": "Latest smartphone"},
        {"name": "Samsung Galaxy", "description": "Android phone"},
        {"name": "Apple MacBook", "description": "Laptop computer"},
        {"name": "Dell Laptop", "description": "Business laptop"},
        {"name": "Apple iPad", "description": "Tablet device"},
        {"name": "Microsoft Surface", "description": "2-in-1 device"},
        {"name": "Sony Headphones", "description": "Noise canceling"},
        {"name": "Apple Watch", "description": "Smart watch"},
        {"name": "Nintendo Switch", "description": "Gaming console"},
        {"name": "Tesla Model S", "description": "Electric car"},
    ]

    created_items = []
    for item_data in items_data:
        item = Item(**item_data)
        db_session.add(item)
        created_items.append(item)

    db_session.commit()

    # Refresh to get IDs
    for item in created_items:
        db_session.refresh(item)

    return created_items


def test_get_items_default_pagination(test_client, sample_items):
    """Test GET /items with default pagination parameters."""
    response = test_client.get("/api/items")

    assert response.status_code == 200
    data = response.json()

    # Check response structure
    assert "items" in data
    assert "total_count" in data
    assert "page" in data
    assert "page_size" in data
    assert "total_pages" in data
    assert "search_applied" in data

    # Check default values
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert data["total_count"] == 10
    assert data["total_pages"] == 1
    assert data["search_applied"] is False

    # Check items structure
    assert len(data["items"]) == 10
    for item in data["items"]:
        assert "id" in item
        assert "name" in item
        assert "description" in item
        assert "created_at" in item
        assert "updated_at" in item


def test_get_items_custom_page_size(test_client, sample_items):
    """Test GET /items with custom page size."""
    response = test_client.get("/api/items?page_size=5")

    assert response.status_code == 200
    data = response.json()

    assert data["page"] == 1
    assert data["page_size"] == 5
    assert data["total_count"] == 10
    assert data["total_pages"] == 2
    assert len(data["items"]) == 5


def test_get_items_second_page(test_client, sample_items):
    """Test GET /items with page navigation."""
    # First page
    response = test_client.get("/api/items?page=1&page_size=5")
    assert response.status_code == 200
    page1_data = response.json()

    # Second page
    response = test_client.get("/api/items?page=2&page_size=5")
    assert response.status_code == 200
    page2_data = response.json()

    assert page1_data["page"] == 1
    assert page2_data["page"] == 2
    assert len(page1_data["items"]) == 5
    assert len(page2_data["items"]) == 5

    # Ensure items are different (no duplication)
    page1_ids = [item["id"] for item in page1_data["items"]]
    page2_ids = [item["id"] for item in page2_data["items"]]
    assert set(page1_ids).isdisjoint(set(page2_ids))


def test_get_items_search_functionality(test_client, sample_items):
    """Test GET /items with search parameter."""
    response = test_client.get("/api/items?search=Apple")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is True
    assert data["total_count"] == 4  # Apple iPhone, MacBook, iPad, Watch

    # Check that all returned items contain "Apple" in name
    for item in data["items"]:
        assert "apple" in item["name"].lower()


def test_get_items_search_case_insensitive(test_client, sample_items):
    """Test GET /items search is case-insensitive."""
    # Test lowercase
    response = test_client.get("/api/items?search=apple")
    assert response.status_code == 200
    lower_data = response.json()

    # Test uppercase
    response = test_client.get("/api/items?search=APPLE")
    assert response.status_code == 200
    upper_data = response.json()

    # Test mixed case
    response = test_client.get("/api/items?search=ApPlE")
    assert response.status_code == 200
    mixed_data = response.json()

    # All should return same results
    assert lower_data["total_count"] == upper_data["total_count"]
    assert upper_data["total_count"] == mixed_data["total_count"]
    assert lower_data["total_count"] == 4


def test_get_items_search_partial_match(test_client, sample_items):
    """Test GET /items search supports partial matching."""
    response = test_client.get("/api/items?search=Lap")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is True
    assert data["total_count"] == 2  # Dell Laptop, Apple MacBook (contains "laptop")

    for item in data["items"]:
        name_lower = item["name"].lower()
        description_lower = item.get("description", "").lower()
        assert "lap" in name_lower or "lap" in description_lower


def test_get_items_search_no_results(test_client, sample_items):
    """Test GET /items search with no matching results."""
    response = test_client.get("/api/items?search=NonExistentItem")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is True
    assert data["total_count"] == 0
    assert data["total_pages"] == 0
    assert len(data["items"]) == 0


def test_get_items_search_with_pagination(test_client, sample_items):
    """Test GET /items combining search and pagination."""
    response = test_client.get("/api/items?search=Apple&page=1&page_size=2")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is True
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert data["total_count"] == 4
    assert data["total_pages"] == 2
    assert len(data["items"]) == 2


def test_get_items_empty_search_parameter(test_client, sample_items):
    """Test GET /items with empty search parameter."""
    response = test_client.get("/api/items?search=")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is False
    assert data["total_count"] == 10  # All items


def test_get_items_whitespace_search_parameter(test_client, sample_items):
    """Test GET /items with whitespace-only search parameter."""
    response = test_client.get("/api/items?search=   ")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is False
    assert data["total_count"] == 10  # All items


def test_get_items_invalid_page_number(test_client, sample_items):
    """Test GET /items with invalid page number."""
    response = test_client.get("/api/items?page=0")

    assert response.status_code == 400
    error_data = response.json()

    assert "detail" in error_data
    assert isinstance(error_data["detail"], list)
    assert any("page" in error.get("field", "") for error in error_data["detail"])


def test_get_items_invalid_page_size(test_client, sample_items):
    """Test GET /items with invalid page size."""
    # Test page_size too small
    response = test_client.get("/api/items?page_size=0")
    assert response.status_code == 400

    # Test page_size too large
    response = test_client.get("/api/items?page_size=101")
    assert response.status_code == 400
    error_data = response.json()

    assert "detail" in error_data
    assert isinstance(error_data["detail"], list)
    assert any("page_size" in error.get("field", "") for error in error_data["detail"])


def test_get_items_multiple_validation_errors(test_client, sample_items):
    """Test GET /items with multiple invalid parameters."""
    response = test_client.get("/api/items?page=0&page_size=101")

    assert response.status_code == 400
    error_data = response.json()

    assert "detail" in error_data
    assert isinstance(error_data["detail"], list)
    assert len(error_data["detail"]) == 2

    fields = [error.get("field", "") for error in error_data["detail"]]
    assert "page" in fields
    assert "page_size" in fields


def test_get_items_page_beyond_available_data(test_client, sample_items):
    """Test GET /items with page number beyond available data."""
    response = test_client.get("/api/items?page=10&page_size=5")

    assert response.status_code == 200
    data = response.json()

    assert data["page"] == 10
    assert data["page_size"] == 5
    assert data["total_count"] == 10
    assert data["total_pages"] == 2
    assert len(data["items"]) == 0  # Empty results with correct metadata


def test_get_items_empty_database(test_client):
    """Test GET /items with empty database."""
    response = test_client.get("/api/items")

    assert response.status_code == 200
    data = response.json()

    assert data["total_count"] == 0
    assert data["total_pages"] == 0
    assert len(data["items"]) == 0
    assert data["search_applied"] is False


def test_get_items_consistent_ordering(test_client, sample_items):
    """Test GET /items maintains consistent ordering by id."""
    # Get first page multiple times
    responses = []
    for _ in range(3):
        response = test_client.get("/api/items?page=1&page_size=5")
        assert response.status_code == 200
        responses.append(response.json())

    # Check that ordering is consistent across requests
    for i in range(1, len(responses)):
        current_ids = [item["id"] for item in responses[i]["items"]]
        previous_ids = [item["id"] for item in responses[i-1]["items"]]
        assert current_ids == previous_ids


def test_get_items_response_time_performance(test_client, sample_items):
    """Test GET /items responds within 200ms for standard page sizes."""
    start_time = time.time()
    response = test_client.get("/api/items?page_size=50")
    end_time = time.time()

    response_time_ms = (end_time - start_time) * 1000

    assert response.status_code == 200
    assert response_time_ms < 200  # Should respond within 200ms


def test_get_items_large_page_size_within_limits(test_client, sample_items):
    """Test GET /items with maximum allowed page size."""
    response = test_client.get("/api/items?page_size=100")

    assert response.status_code == 200
    data = response.json()

    assert data["page_size"] == 100
    assert len(data["items"]) == 10  # Only 10 items available


def test_get_items_search_special_characters(test_client, db_session):
    """Test GET /items search with special characters."""
    # Create item with special characters
    special_item = Item(name="Test-Item_2023", description="Item with special chars")
    db_session.add(special_item)
    db_session.commit()

    response = test_client.get("/api/items?search=Test-Item")

    assert response.status_code == 200
    data = response.json()

    assert data["search_applied"] is True
    assert data["total_count"] == 1
    assert len(data["items"]) == 1
    assert "Test-Item_2023" in data["items"][0]["name"]


def test_get_items_pagination_metadata_accuracy(test_client, sample_items):
    """Test GET /items pagination metadata is accurate."""
    # Test with known data set
    response = test_client.get("/api/items?page=2&page_size=3")

    assert response.status_code == 200
    data = response.json()

    # With 10 total items and page_size=3:
    # total_pages should be 4 (3+3+3+1)
    assert data["total_count"] == 10
    assert data["page"] == 2
    assert data["page_size"] == 3
    assert data["total_pages"] == 4
    assert len(data["items"]) == 3


def test_get_items_search_result_count_messaging(test_client, sample_items):
    """Test GET /items search provides accurate result count context."""
    response = test_client.get("/api/items?search=Apple")

    assert response.status_code == 200
    data = response.json()

    # Verify the response provides clear context about filtered results
    assert data["search_applied"] is True
    assert data["total_count"] == 4  # Filtered count

    # Compare with unfiltered results
    response_all = test_client.get("/api/items")
    all_data = response_all.json()

    assert all_data["total_count"] == 10  # Total unfiltered count
    assert data["total_count"] < all_data["total_count"]  # Filtered is less


def test_get_items_boundary_conditions(test_client, sample_items):
    """Test GET /items boundary conditions for pagination."""
    # Test minimum valid values
    response = test_client.get("/api/items?page=1&page_size=1")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 1
    assert len(data["items"]) == 1

    # Test maximum valid page_size
    response = test_client.get("/api/items?page=1&page_size=100")
    assert response.status_code == 200
    data = response.json()
    assert data["page_size"] == 100
    assert len(data["items"]) == 10  # All available items


def test_get_items_concurrent_data_changes_consistency(test_client, db_session, sample_items):
    """Test GET /items pagination consistency during concurrent data changes."""
    # Get first page
    response1 = test_client.get("/api/items?page=1&page_size=5")
    assert response1.status_code == 200
    page1_before = response1.json()

    # Simulate concurrent data change (add new item)
    new_item = Item(name="New Concurrent Item", description="Added during pagination")
    db_session.add(new_item)
    db_session.commit()

    # Get first page again
    response2 = test_client.get("/api/items?page=1&page_size=5")
    assert response2.status_code == 200
    page1_after = response2.json()

    # Check that pagination maintains consistency with id-based ordering
    # The first page should remain stable due to id ordering
    assert page1_after["page"] == page1_before["page"]
    assert page1_after["page_size"] == page1_before["page_size"]

    # Total count should increase
    assert page1_after["total_count"] == page1_before["total_count"] + 1