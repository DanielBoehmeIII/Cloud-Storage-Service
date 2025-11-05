# S3 Clone - Simplified Cloud Storage Service

A simplified version of AWS S3 for internal cloud storage with REST API, chunked uploads, metadata storage, and CLI client.

## Features

- **REST API** for file operations (upload, download, list, delete)
- **Chunked uploads** for large files (split into 5MB chunks)
- **PostgreSQL** metadata storage
- **Directory structure** per user
- **Optional versioning** support
- **CLI client** for easy file operations

## Architecture

```
s3clone/
 ├── api/main.py          # FastAPI application
 ├── storage/             # Storage backends
 │   ├── backend.py       # Abstract base class
 │   ├── local.py         # Local filesystem storage
 │   └── s3.py            # S3 storage (placeholder)
 ├── db/models.py         # SQLAlchemy models
 ├── cli/client.py        # CLI client
 ├── utils/               # Utilities
 │   ├── chunker.py       # File chunking
 │   └── checksum.py      # Checksum calculation
 └── tests/               # Test files
```

## Setup

### Prerequisites

- Python 3.8+
- Docker and Docker Compose (for PostgreSQL)

### Installation

1. Navigate to the `s3clone` directory:
```bash
cd s3clone
```

2. Start PostgreSQL with Docker Compose:
```bash
docker-compose up -d
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the API server (from the `s3clone` directory):
```bash
uvicorn api.main:app --reload
```

The API will be available at `http://localhost:8000`.

## Usage

### REST API

#### Upload a file:
```bash
curl -X POST -F 'file=@myfile.txt' http://localhost:8000/upload
```

#### List files:
```bash
curl http://localhost:8000/files
```

#### Download a file:
```bash
curl -O http://localhost:8000/download/myfile.txt
```

#### Delete a file:
```bash
curl -X DELETE http://localhost:8000/delete/myfile.txt
```

### CLI Client

#### Upload:
```bash
python cli/client.py upload myfile.txt
```

#### List files:
```bash
python cli/client.py list
```

#### Download:
```bash
python cli/client.py download myfile.txt
```

#### Delete:
```bash
python cli/client.py delete myfile.txt
```

### Advanced Features

#### Versioning:
```bash
# Upload with versioning enabled
curl -X POST -F 'file=@myfile.txt' -F 'versioning=true' http://localhost:8000/upload

# Download specific version
curl http://localhost:8000/download/myfile.txt?version=2
```

#### Custom path:
```bash
curl -X POST -F 'file=@myfile.txt' -F 'path=documents/myfile.txt' http://localhost:8000/upload
```

#### Multiple users:
```bash
curl -X POST -F 'file=@myfile.txt' -F 'username=user1' http://localhost:8000/upload
```

## Configuration

Environment variables:

- `DATABASE_URL`: PostgreSQL connection string (default: `postgresql://postgres:postgres@localhost:5432/s3clone`)
- `STORAGE_BACKEND`: Storage backend type (default: `local`)
- `API_URL`: API base URL for CLI client (default: `http://localhost:8000`)

## Testing

Run tests:
```bash
pytest tests/test_upload.py -v
```

## Tech Stack

- **FastAPI**: Modern web framework for building APIs
- **SQLAlchemy**: ORM for database operations
- **PostgreSQL**: Metadata storage
- **Uvicorn**: ASGI server

## License

MIT

