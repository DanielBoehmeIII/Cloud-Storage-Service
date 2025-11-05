import pytest
import requests
import os
import tempfile
from pathlib import Path


BASE_URL = os.getenv("API_URL", "http://localhost:8000")


def test_upload_file():
    """Test file upload."""
    # Create a temporary file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
        f.write("Test file content")
        temp_file = f.name
    
    try:
        with open(temp_file, 'rb') as file:
            files = {"file": (Path(temp_file).name, file, "text/plain")}
            data = {"username": "testuser"}
            response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
        
        assert response.status_code == 200
        result = response.json()
        assert "id" in result
        assert "filename" in result
        assert "size" in result
        assert result["size"] > 0
    finally:
        os.unlink(temp_file)


def test_list_files():
    """Test listing files."""
    response = requests.get(f"{BASE_URL}/files", params={"username": "testuser"})
    assert response.status_code == 200
    files = response.json()
    assert isinstance(files, list)


def test_download_file():
    """Test file download."""
    # First upload a file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
        f.write("Test download content")
        temp_file = f.name
    
    try:
        # Upload
        with open(temp_file, 'rb') as file:
            files = {"file": (Path(temp_file).name, file, "text/plain")}
            data = {"username": "testuser"}
            upload_response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
        
        assert upload_response.status_code == 200
        uploaded_file = upload_response.json()
        file_path = uploaded_file["path"]
        
        # Download
        download_response = requests.get(
            f"{BASE_URL}/download/{file_path}",
            params={"username": "testuser"}
        )
        
        assert download_response.status_code == 200
        assert download_response.content == b"Test download content"
    finally:
        os.unlink(temp_file)


def test_delete_file():
    """Test file deletion."""
    # First upload a file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
        f.write("Test delete content")
        temp_file = f.name
    
    try:
        # Upload
        with open(temp_file, 'rb') as file:
            files = {"file": (Path(temp_file).name, file, "text/plain")}
            data = {"username": "testuser"}
            upload_response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
        
        assert upload_response.status_code == 200
        uploaded_file = upload_response.json()
        file_path = uploaded_file["path"]
        
        # Delete
        delete_response = requests.delete(
            f"{BASE_URL}/delete/{file_path}",
            params={"username": "testuser"}
        )
        
        assert delete_response.status_code == 200
        
        # Verify deletion
        download_response = requests.get(
            f"{BASE_URL}/download/{file_path}",
            params={"username": "testuser"}
        )
        assert download_response.status_code == 404
    finally:
        os.unlink(temp_file)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

