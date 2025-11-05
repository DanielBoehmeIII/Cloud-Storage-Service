from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import List, Optional
import os
from io import BytesIO
import uuid

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.models import Base, User, File as FileModel, Chunk
from storage import LocalStorage, StorageBackendType
from utils.chunker import chunk_file, should_chunk_file, get_file_size
from utils.checksum import calculate_file_checksum

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/s3clone")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

# Storage backend
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")
storage = LocalStorage(base_path="storage")

app = FastAPI(title="S3 Clone API", version="1.0.0")


def get_db():
    """Dependency for database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_or_create_user(db: Session, username: str = "default") -> User:
    """Get or create a user."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        user = User(username=username)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


@app.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    path: Optional[str] = None,
    username: str = "default",
    versioning: bool = False,
    db: Session = Depends(get_db)
):
    """Upload a file. Supports chunked uploads for large files."""
    try:
        # Get or create user
        user = get_or_create_user(db, username)
        
        # Determine file path
        file_path = path or file.filename
        if not file_path:
            raise HTTPException(status_code=400, detail="Filename or path required")
        
        # Read file content
        file_content = await file.read()
        file_obj = BytesIO(file_content)
        file_size = get_file_size(file_obj)
        
        # Calculate checksum
        checksum = calculate_file_checksum(file_obj)
        
        # Check if file exists and handle versioning
        existing_file = db.query(FileModel).filter(
            FileModel.path == file_path,
            FileModel.user_id == user.id,
            FileModel.is_latest == True
        ).first()
        
        version = 1
        if existing_file:
            if versioning:
                # Get next version number
                max_version = db.query(FileModel).filter(
                    FileModel.path == file_path,
                    FileModel.user_id == user.id
                ).order_by(FileModel.version.desc()).first()
                version = (max_version.version if max_version else 0) + 1
                # Mark old version as not latest
                existing_file.is_latest = False
            else:
                # Delete old file
                storage.delete(existing_file.storage_path)
                db.delete(existing_file)
        
        # Generate storage path
        storage_path = f"{user.id}/{file_path}/{uuid.uuid4()}"
        
        # Determine if file should be chunked (threshold: 10MB)
        CHUNK_THRESHOLD = 10 * 1024 * 1024  # 10MB
        
        if file_size > CHUNK_THRESHOLD:
            # Chunked upload
            chunks = []
            for chunk_num, chunk_data in chunk_file(file_obj, chunk_size=5 * 1024 * 1024):
                chunk_storage_path = f"{storage_path}_chunk_{chunk_num}"
                storage.upload_chunk(chunk_data, chunk_storage_path)
                
                chunk = Chunk(
                    chunk_number=chunk_num,
                    chunk_size=len(chunk_data),
                    storage_path=chunk_storage_path,
                    uploaded=True
                )
                chunks.append(chunk)
            
            # Create file record
            file_record = FileModel(
                filename=file.filename,
                path=file_path,
                user_id=user.id,
                size=file_size,
                content_type=file.content_type,
                checksum=checksum,
                version=version,
                is_latest=True,
                storage_backend=STORAGE_BACKEND,
                storage_path=storage_path
            )
            db.add(file_record)
            db.flush()
            
            # Associate chunks with file
            for chunk in chunks:
                chunk.file_id = file_record.id
                db.add(chunk)
        else:
            # Regular upload
            storage.upload(file_obj, storage_path)
            
            file_record = FileModel(
                filename=file.filename,
                path=file_path,
                user_id=user.id,
                size=file_size,
                content_type=file.content_type,
                checksum=checksum,
                version=version,
                is_latest=True,
                storage_backend=STORAGE_BACKEND,
                storage_path=storage_path
            )
            db.add(file_record)
        
        db.commit()
        db.refresh(file_record)
        
        return {
            "id": file_record.id,
            "filename": file_record.filename,
            "path": file_record.path,
            "size": file_record.size,
            "version": file_record.version,
            "checksum": file_record.checksum,
            "uploaded_at": file_record.created_at.isoformat()
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/files")
async def list_files(
    username: str = "default",
    path: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all files for a user, optionally filtered by path."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return []
    
    query = db.query(FileModel).filter(
        FileModel.user_id == user.id,
        FileModel.is_latest == True
    )
    
    if path:
        query = query.filter(FileModel.path.like(f"{path}%"))
    
    files = query.all()
    
    return [
        {
            "id": f.id,
            "filename": f.filename,
            "path": f.path,
            "size": f.size,
            "version": f.version,
            "content_type": f.content_type,
            "created_at": f.created_at.isoformat(),
            "updated_at": f.updated_at.isoformat()
        }
        for f in files
    ]


@app.get("/download/{file_path:path}")
async def download_file(
    file_path: str,
    username: str = "default",
    version: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Download a file by path."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    query = db.query(FileModel).filter(
        FileModel.path == file_path,
        FileModel.user_id == user.id
    )
    
    if version:
        query = query.filter(FileModel.version == version)
    else:
        query = query.filter(FileModel.is_latest == True)
    
    file_record = query.first()
    
    if not file_record:
        raise HTTPException(status_code=404, detail="File not found")
    
    try:
        # Check if file is chunked
        chunks = db.query(Chunk).filter(Chunk.file_id == file_record.id).order_by(Chunk.chunk_number).all()
        
        if chunks:
            # Reassemble chunks
            file_data = BytesIO()
            for chunk in chunks:
                chunk_data = storage.download_chunk(chunk.storage_path)
                file_data.write(chunk_data)
            file_data.seek(0)
            return StreamingResponse(
                file_data,
                media_type=file_record.content_type or "application/octet-stream",
                headers={"Content-Disposition": f'attachment; filename="{file_record.filename}"'}
            )
        else:
            # Regular file
            file_obj = storage.download(file_record.storage_path)
            return StreamingResponse(
                file_obj,
                media_type=file_record.content_type or "application/octet-stream",
                headers={"Content-Disposition": f'attachment; filename="{file_record.filename}"'}
            )
    
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found in storage")


@app.delete("/delete/{file_path:path}")
async def delete_file(
    file_path: str,
    username: str = "default",
    version: Optional[int] = None,
    delete_all_versions: bool = False,
    db: Session = Depends(get_db)
):
    """Delete a file by path."""
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    query = db.query(FileModel).filter(
        FileModel.path == file_path,
        FileModel.user_id == user.id
    )
    
    if delete_all_versions:
        files = query.all()
    elif version:
        files = query.filter(FileModel.version == version).all()
    else:
        files = query.filter(FileModel.is_latest == True).all()
    
    if not files:
        raise HTTPException(status_code=404, detail="File not found")
    
    deleted_count = 0
    for file_record in files:
        try:
            # Delete chunks if any
            chunks = db.query(Chunk).filter(Chunk.file_id == file_record.id).all()
            for chunk in chunks:
                storage.delete(chunk.storage_path)
                db.delete(chunk)
            
            # Delete file from storage
            storage.delete(file_record.storage_path)
            db.delete(file_record)
            deleted_count += 1
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")
    
    db.commit()
    
    return {"message": f"Deleted {deleted_count} file(s)"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "S3 Clone API", "version": "1.0.0"}

