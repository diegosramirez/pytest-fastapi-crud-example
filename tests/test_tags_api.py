import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import pytest


@pytest.fixture(autouse=True)
def reset_tag_storage():
    """Reset the tag storage before each test."""
    from app.tags import storage
    storage.tags_storage.clear()
    storage.next_tag_id = 1
    yield
    # Optional cleanup after test
    storage.tags_storage.clear()
    storage.next_tag_id = 1


@pytest.fixture()
def tag_payload():
    """Generate a valid tag payload."""
    return {"name": "Python Development"}


@pytest.fixture()
def tag_payload_with_spaces():
    """Generate a tag payload with leading/trailing spaces."""
    return {"name": "  Frontend Development  "}


@pytest.fixture()
def tag_payload_with_hyphens():
    """Generate a tag payload with hyphens."""
    return {"name": "full-stack-development"}


@pytest.fixture()
def tag_payload_mixed():
    """Generate a tag payload with mixed valid characters."""
    return {"name": "React JS-2024 Development"}


@pytest.fixture()
def long_tag_payload():
    """Generate a tag payload at the 50-character limit."""
    return {"name": "A" * 50}


@pytest.fixture()
def too_long_tag_payload():
    """Generate a tag payload exceeding the 50-character limit."""
    return {"name": "A" * 51}


@pytest.fixture()
def empty_tag_payload():
    """Generate an empty tag payload."""
    return {"name": ""}


@pytest.fixture()
def whitespace_only_tag_payload():
    """Generate a tag payload with only whitespace."""
    return {"name": "   "}


@pytest.fixture()
def invalid_characters_tag_payload():
    """Generate a tag payload with invalid characters."""
    return {"name": "Python@Development!"}


@pytest.fixture()
def special_chars_tag_payload():
    """Generate a tag payload with other invalid special characters."""
    return {"name": "Tag_with_underscore"}


def test_create_tag_success(test_client, tag_payload):
    """Test successful tag creation with valid payload."""
    response = test_client.post("/api/tags/", json=tag_payload)
    response_json = response.json()

    assert response.status_code == 201
    assert "id" in response_json
    assert response_json["id"] == 1
    assert response_json["name"] == "Python Development"


def test_create_tag_with_whitespace_trimming(test_client, tag_payload_with_spaces):
    """Test tag creation with automatic whitespace trimming."""
    response = test_client.post("/api/tags/", json=tag_payload_with_spaces)
    response_json = response.json()

    assert response.status_code == 201
    assert response_json["name"] == "Frontend Development"  # Trimmed


def test_create_tag_with_hyphens(test_client, tag_payload_with_hyphens):
    """Test tag creation with hyphens (valid characters)."""
    response = test_client.post("/api/tags/", json=tag_payload_with_hyphens)
    response_json = response.json()

    assert response.status_code == 201
    assert response_json["name"] == "full-stack-development"


def test_create_tag_mixed_valid_characters(test_client, tag_payload_mixed):
    """Test tag creation with mixed valid characters."""
    response = test_client.post("/api/tags/", json=tag_payload_mixed)
    response_json = response.json()

    assert response.status_code == 201
    assert response_json["name"] == "React JS-2024 Development"


def test_create_tag_at_max_length(test_client, long_tag_payload):
    """Test tag creation at the 50-character boundary."""
    response = test_client.post("/api/tags/", json=long_tag_payload)
    response_json = response.json()

    assert response.status_code == 201
    assert len(response_json["name"]) == 50


def test_create_tag_exceeds_max_length(test_client, too_long_tag_payload):
    """Test validation failure for tags exceeding 50 characters."""
    response = test_client.post("/api/tags/", json=too_long_tag_payload)
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json
    assert any("Name cannot be longer than 50 characters" in str(error) for error in response_json["detail"])


def test_create_tag_empty_name(test_client, empty_tag_payload):
    """Test validation failure for empty tag names."""
    response = test_client.post("/api/tags/", json=empty_tag_payload)
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json


def test_create_tag_whitespace_only(test_client, whitespace_only_tag_payload):
    """Test validation failure for whitespace-only tag names."""
    response = test_client.post("/api/tags/", json=whitespace_only_tag_payload)
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json
    assert any("Name cannot be empty" in str(error) for error in response_json["detail"])


def test_create_tag_invalid_characters(test_client, invalid_characters_tag_payload):
    """Test validation failure for invalid special characters."""
    response = test_client.post("/api/tags/", json=invalid_characters_tag_payload)
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json
    assert any("Only letters, numbers, spaces, and hyphens allowed" in str(error) for error in response_json["detail"])


def test_create_tag_underscore_invalid(test_client, special_chars_tag_payload):
    """Test validation failure for underscore (not allowed)."""
    response = test_client.post("/api/tags/", json=special_chars_tag_payload)
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json
    assert any("Only letters, numbers, spaces, and hyphens allowed" in str(error) for error in response_json["detail"])


def test_create_tag_non_string_name(test_client):
    """Test validation failure for non-string names."""
    response = test_client.post("/api/tags/", json={"name": 123})
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json


def test_create_tag_missing_name_field(test_client):
    """Test validation failure for missing name field."""
    response = test_client.post("/api/tags/", json={})
    response_json = response.json()

    assert response.status_code == 422
    assert "detail" in response_json


def test_create_tag_malformed_json(test_client):
    """Test handling of malformed JSON requests."""
    response = test_client.post(
        "/api/tags/",
        data="invalid json",
        headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422


def test_get_tags_empty_initially(test_client):
    """Test getting tags when no tags exist."""
    response = test_client.get("/api/tags/")
    response_json = response.json()

    assert response.status_code == 200
    assert response_json == []


def test_get_tags_after_creating_one(test_client, tag_payload):
    """Test getting tags after creating one tag."""
    # Create a tag
    create_response = test_client.post("/api/tags/", json=tag_payload)
    assert create_response.status_code == 201
    created_tag = create_response.json()

    # Get all tags
    get_response = test_client.get("/api/tags/")
    response_json = get_response.json()

    assert get_response.status_code == 200
    assert len(response_json) == 1
    assert response_json[0]["id"] == created_tag["id"]
    assert response_json[0]["name"] == created_tag["name"]


def test_get_tags_after_creating_multiple(test_client):
    """Test getting tags after creating multiple tags."""
    tags_to_create = [
        {"name": "Python"},
        {"name": "JavaScript"},
        {"name": "Go-lang"}
    ]

    created_tags = []
    for tag_data in tags_to_create:
        response = test_client.post("/api/tags/", json=tag_data)
        assert response.status_code == 201
        created_tags.append(response.json())

    # Get all tags
    get_response = test_client.get("/api/tags/")
    response_json = get_response.json()

    assert get_response.status_code == 200
    assert len(response_json) == 3

    # Verify all created tags are returned
    returned_ids = {tag["id"] for tag in response_json}
    created_ids = {tag["id"] for tag in created_tags}
    assert returned_ids == created_ids


def test_sequential_id_assignment(test_client):
    """Test that tags get sequential IDs starting from 1."""
    tags_to_create = [
        {"name": "Tag 1"},
        {"name": "Tag 2"},
        {"name": "Tag 3"}
    ]

    expected_ids = [1, 2, 3]
    actual_ids = []

    for tag_data in tags_to_create:
        response = test_client.post("/api/tags/", json=tag_data)
        assert response.status_code == 201
        actual_ids.append(response.json()["id"])

    assert actual_ids == expected_ids


def test_concurrent_tag_creation_thread_safety(test_client):
    """Test thread safety with concurrent tag creation."""
    def create_tag(tag_name):
        response = test_client.post("/api/tags/", json={"name": tag_name})
        if response.status_code == 201:
            return response.json()["id"]
        return None

    # Create tags concurrently
    tag_names = [f"Concurrent Tag {i}" for i in range(10)]

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(create_tag, name) for name in tag_names]
        created_ids = [future.result() for future in as_completed(futures)]

    # Remove None values (failed requests)
    created_ids = [id for id in created_ids if id is not None]

    # Verify no duplicate IDs and sequential assignment
    assert len(created_ids) == 10
    assert len(set(created_ids)) == 10  # No duplicates
    assert min(created_ids) >= 1  # IDs start from 1 or higher


def test_concurrent_id_sequence_integrity(test_client):
    """Test ID sequence integrity during concurrent operations."""
    def create_tag_and_return_id(tag_name):
        response = test_client.post("/api/tags/", json={"name": tag_name})
        if response.status_code == 201:
            return response.json()["id"]
        return None

    # Create multiple tags concurrently
    num_tags = 20
    tag_names = [f"Thread Safety Test {i}" for i in range(num_tags)]

    # Use threading to create tags concurrently
    created_ids = []
    threads = []
    lock = threading.Lock()

    def create_and_collect(name):
        tag_id = create_tag_and_return_id(name)
        if tag_id:
            with lock:
                created_ids.append(tag_id)

    # Start all threads
    for name in tag_names:
        thread = threading.Thread(target=create_and_collect, args=(name,))
        threads.append(thread)
        thread.start()

    # Wait for all threads to complete
    for thread in threads:
        thread.join()

    # Verify results
    assert len(created_ids) == num_tags
    assert len(set(created_ids)) == num_tags  # No duplicate IDs

    # Verify no gaps in sequence (though order may vary due to concurrency)
    sorted_ids = sorted(created_ids)
    expected_ids = list(range(min(sorted_ids), min(sorted_ids) + num_tags))
    assert sorted_ids == expected_ids


def test_response_time_under_target(test_client, tag_payload):
    """Test that API operations complete within 100ms target."""
    # Test POST operation timing
    start_time = time.time()
    create_response = test_client.post("/api/tags/", json=tag_payload)
    create_duration = (time.time() - start_time) * 1000  # Convert to milliseconds

    assert create_response.status_code == 201
    assert create_duration < 100, f"POST operation took {create_duration:.2f}ms, exceeds 100ms target"

    # Test GET operation timing
    start_time = time.time()
    get_response = test_client.get("/api/tags/")
    get_duration = (time.time() - start_time) * 1000  # Convert to milliseconds

    assert get_response.status_code == 200
    assert get_duration < 100, f"GET operation took {get_duration:.2f}ms, exceeds 100ms target"


def test_tag_name_boundary_conditions(test_client):
    """Test boundary conditions for tag name validation."""
    # Test minimum length (1 character)
    response = test_client.post("/api/tags/", json={"name": "A"})
    assert response.status_code == 201

    # Test maximum length (50 characters)
    max_length_name = "A" * 50
    response = test_client.post("/api/tags/", json={"name": max_length_name})
    assert response.status_code == 201

    # Test just over maximum length (51 characters)
    over_max_name = "A" * 51
    response = test_client.post("/api/tags/", json={"name": over_max_name})
    assert response.status_code == 422


def test_tag_validation_error_messages_are_helpful(test_client):
    """Test that validation error messages provide helpful feedback."""
    # Test invalid characters
    response = test_client.post("/api/tags/", json={"name": "Invalid@Tag"})
    response_json = response.json()
    assert response.status_code == 422
    assert any("Only letters, numbers, spaces, and hyphens allowed" in str(error) for error in response_json["detail"])

    # Test too long name
    response = test_client.post("/api/tags/", json={"name": "A" * 51})
    response_json = response.json()
    assert response.status_code == 422
    assert any("Name cannot be longer than 50 characters" in str(error) for error in response_json["detail"])


def test_content_type_headers(test_client, tag_payload):
    """Test that proper Content-Type headers are handled."""
    # Test with correct Content-Type
    response = test_client.post("/api/tags/", json=tag_payload)
    assert response.status_code == 201

    # Test response format is JSON
    assert response.headers.get("content-type", "").startswith("application/json")


def test_edge_case_unicode_characters(test_client):
    """Test handling of unicode characters (should be rejected)."""
    response = test_client.post("/api/tags/", json={"name": "Python 🐍"})
    response_json = response.json()

    assert response.status_code == 422
    assert any("Only letters, numbers, spaces, and hyphens allowed" in str(error) for error in response_json["detail"])


def test_edge_case_leading_trailing_hyphens(test_client):
    """Test tags with leading and trailing hyphens (should be allowed)."""
    response = test_client.post("/api/tags/", json={"name": "-valid-tag-"})
    response_json = response.json()

    assert response.status_code == 201
    assert response_json["name"] == "-valid-tag-"


def test_multiple_spaces_handling(test_client):
    """Test handling of multiple consecutive spaces."""
    response = test_client.post("/api/tags/", json={"name": "Tag   with    spaces"})
    response_json = response.json()

    assert response.status_code == 201
    assert response_json["name"] == "Tag   with    spaces"  # Multiple spaces should be preserved


def test_all_valid_characters(test_client):
    """Test a tag with all valid character types."""
    response = test_client.post("/api/tags/", json={"name": "Test123 ABC-def xyz"})
    response_json = response.json()

    assert response.status_code == 201
    assert response_json["name"] == "Test123 ABC-def xyz"