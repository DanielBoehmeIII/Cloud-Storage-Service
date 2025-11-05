#!/usr/bin/env python3
"""
CLI client for S3 Clone storage service.
"""
import argparse
import requests
import sys
import os
from pathlib import Path
from typing import Optional


BASE_URL = os.getenv("API_URL", "http://localhost:8000")


def upload_file(file_path: str, username: str = "default", path: Optional[str] = None, versioning: bool = False):
    """Upload a file to the storage service."""
    file_path_obj = Path(file_path)
    
    if not file_path_obj.exists():
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        return 1
    
    with open(file_path_obj, "rb") as f:
        files = {"file": (file_path_obj.name, f, "application/octet-stream")}
        data = {
            "username": username,
            "versioning": versioning
        }
        if path:
            data["path"] = path
        
        try:
            response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
            response.raise_for_status()
            result = response.json()
            print(f"✓ Uploaded: {result['filename']}")
            print(f"  Path: {result['path']}")
            print(f"  Size: {result['size']} bytes")
            print(f"  Version: {result['version']}")
            print(f"  Checksum: {result['checksum']}")
            return 0
        except requests.exceptions.RequestException as e:
            print(f"Error uploading file: {e}", file=sys.stderr)
            if hasattr(e, "response") and e.response is not None:
                print(f"Response: {e.response.text}", file=sys.stderr)
            return 1


def download_file(file_path: str, output_path: Optional[str] = None, username: str = "default", version: Optional[int] = None):
    """Download a file from the storage service."""
    params = {"username": username}
    if version:
        params["version"] = version
    
    try:
        response = requests.get(f"{BASE_URL}/download/{file_path}", params=params, stream=True)
        response.raise_for_status()
        
        output = output_path or Path(file_path).name
        
        with open(output, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"✓ Downloaded: {file_path} -> {output}")
        return 0
    except requests.exceptions.RequestException as e:
        print(f"Error downloading file: {e}", file=sys.stderr)
        if hasattr(e, "response") and e.response is not None:
            print(f"Response: {e.response.text}", file=sys.stderr)
        return 1


def list_files(username: str = "default", path: Optional[str] = None):
    """List files in the storage service."""
    params = {"username": username}
    if path:
        params["path"] = path
    
    try:
        response = requests.get(f"{BASE_URL}/files", params=params)
        response.raise_for_status()
        files = response.json()
        
        if not files:
            print("No files found.")
            return 0
        
        print(f"\nFound {len(files)} file(s):\n")
        for f in files:
            print(f"  {f['path']} ({f['size']} bytes)")
            print(f"    Version: {f['version']}, Created: {f['created_at']}")
        
        return 0
    except requests.exceptions.RequestException as e:
        print(f"Error listing files: {e}", file=sys.stderr)
        if hasattr(e, "response") and e.response is not None:
            print(f"Response: {e.response.text}", file=sys.stderr)
        return 1


def delete_file(file_path: str, username: str = "default", version: Optional[int] = None, all_versions: bool = False):
    """Delete a file from the storage service."""
    params = {"username": username}
    if version:
        params["version"] = version
    if all_versions:
        params["delete_all_versions"] = True
    
    try:
        response = requests.delete(f"{BASE_URL}/delete/{file_path}", params=params)
        response.raise_for_status()
        result = response.json()
        print(f"✓ {result['message']}")
        return 0
    except requests.exceptions.RequestException as e:
        print(f"Error deleting file: {e}", file=sys.stderr)
        if hasattr(e, "response") and e.response is not None:
            print(f"Response: {e.response.text}", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(description="S3 Clone CLI Client")
    parser.add_argument("--url", default=BASE_URL, help="API base URL")
    parser.add_argument("--username", default="default", help="Username")
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Upload command
    upload_parser = subparsers.add_parser("upload", help="Upload a file")
    upload_parser.add_argument("file", help="File to upload")
    upload_parser.add_argument("--path", help="Storage path (default: filename)")
    upload_parser.add_argument("--versioning", action="store_true", help="Enable versioning")
    
    # Download command
    download_parser = subparsers.add_parser("download", help="Download a file")
    download_parser.add_argument("file", help="File path to download")
    download_parser.add_argument("--output", "-o", help="Output file path")
    download_parser.add_argument("--version", type=int, help="Version number to download")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List files")
    list_parser.add_argument("--path", help="Filter by path prefix")
    
    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete a file")
    delete_parser.add_argument("file", help="File path to delete")
    delete_parser.add_argument("--version", type=int, help="Version number to delete")
    delete_parser.add_argument("--all-versions", action="store_true", help="Delete all versions")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # Update BASE_URL if provided
    global BASE_URL
    BASE_URL = args.url
    
    if args.command == "upload":
        return upload_file(args.file, args.username, args.path, args.versioning)
    elif args.command == "download":
        return download_file(args.file, args.output, args.username, args.version)
    elif args.command == "list":
        return list_files(args.username, args.path)
    elif args.command == "delete":
        return delete_file(args.file, args.username, args.version, args.all_versions)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())

