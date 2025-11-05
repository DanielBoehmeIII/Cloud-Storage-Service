from sqlalchemy import Column, String, Integer, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    files = relationship("File", back_populates="owner")


class File(Base):
    __tablename__ = "files"
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    path = Column(String, nullable=False)  # User's directory path
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    size = Column(Integer, default=0)
    content_type = Column(String, nullable=True)
    checksum = Column(String, nullable=True)  # MD5/SHA256 checksum
    version = Column(Integer, default=1)  # Version number for versioning
    is_latest = Column(Boolean, default=True)  # True for latest version
    storage_backend = Column(String, default="local")  # "local" or "s3"
    storage_path = Column(String, nullable=False)  # Path in storage backend
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = relationship("User", back_populates="files")


class Chunk(Base):
    __tablename__ = "chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False)
    chunk_number = Column(Integer, nullable=False)
    chunk_size = Column(Integer, nullable=False)
    checksum = Column(String, nullable=True)
    storage_path = Column(String, nullable=False)
    uploaded = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

