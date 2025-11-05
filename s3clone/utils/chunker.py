from typing import BinaryIO, Iterator, Tuple
import os


def chunk_file(file_obj: BinaryIO, chunk_size: int = 5 * 1024 * 1024) -> Iterator[Tuple[int, bytes]]:
    """
    Split a file into chunks.
    
    Args:
        file_obj: File-like object to chunk
        chunk_size: Size of each chunk in bytes (default: 5MB)
    
    Yields:
        Tuple of (chunk_number, chunk_data)
    """
    file_obj.seek(0)
    chunk_number = 0
    
    while True:
        chunk_data = file_obj.read(chunk_size)
        if not chunk_data:
            break
        yield chunk_number, chunk_data
        chunk_number += 1


def get_file_size(file_obj: BinaryIO) -> int:
    """Get file size by seeking to end."""
    current_pos = file_obj.tell()
    file_obj.seek(0, os.SEEK_END)
    size = file_obj.tell()
    file_obj.seek(current_pos)
    return size


def should_chunk_file(file_obj: BinaryIO, threshold: int = 10 * 1024 * 1024) -> bool:
    """Determine if a file should be chunked based on size threshold."""
    size = get_file_size(file_obj)
    return size > threshold

