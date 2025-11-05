import hashlib
from typing import BinaryIO


def calculate_md5(data: bytes) -> str:
    """Calculate MD5 checksum of data."""
    return hashlib.md5(data).hexdigest()


def calculate_sha256(data: bytes) -> str:
    """Calculate SHA256 checksum of data."""
    return hashlib.sha256(data).hexdigest()


def calculate_file_checksum(file_obj: BinaryIO, algorithm: str = "md5") -> str:
    """Calculate checksum of a file-like object."""
    file_obj.seek(0)
    if algorithm == "md5":
        hash_obj = hashlib.md5()
    elif algorithm == "sha256":
        hash_obj = hashlib.sha256()
    else:
        raise ValueError(f"Unsupported algorithm: {algorithm}")
    
    for chunk in iter(lambda: file_obj.read(4096), b""):
        hash_obj.update(chunk)
    
    file_obj.seek(0)
    return hash_obj.hexdigest()

