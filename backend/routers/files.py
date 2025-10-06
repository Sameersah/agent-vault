from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from database import get_db
from models import User
from auth import get_current_user
from agents.orchestrator_agent import OrchestratorAgent
from pydantic import BaseModel
from typing import List, Optional
import os
import shutil
from pathlib import Path
from datetime import datetime

router = APIRouter()

# Initialize orchestrator agent for permission checks
orchestrator_agent = OrchestratorAgent()

class FileResponse(BaseModel):
    name: str
    path: str
    size: int
    type: str
    created_at: str
    modified_at: str

class FileListResponse(BaseModel):
    files: List[FileResponse]
    total: int

# Create files directory if it doesn't exist
FILES_DIR = Path("files")  # Use same path as orchestrator agent for Docker compatibility
FILES_DIR.mkdir(exist_ok=True)

# Create subdirectories for different file types
CONFIG_DIR = FILES_DIR / "config"
REPORTS_DIR = FILES_DIR / "reports"
SECRETS_DIR = FILES_DIR / "secrets"

for directory in [CONFIG_DIR, REPORTS_DIR, SECRETS_DIR]:
    directory.mkdir(exist_ok=True)

@router.get("/list", response_model=FileListResponse)
async def list_files(
    file_type: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List files based on user role and file type"""
    # Check if user has file read permission
    if current_user.role not in ["analyst", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to list files"
        )
    
    # Check orchestrator agent file read permission
    if not orchestrator_agent.check_permission("file_read", db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="File read permission denied for orchestrator agent"
        )
    
    files = []
    
    # Determine which directories to search based on file_type
    if file_type == "config":
        search_dirs = [CONFIG_DIR]
    elif file_type == "reports":
        search_dirs = [REPORTS_DIR]
    elif file_type == "secrets":
        search_dirs = [SECRETS_DIR]
    else:
        # List all files
        search_dirs = [CONFIG_DIR, REPORTS_DIR, SECRETS_DIR]
    
    for directory in search_dirs:
        for file_path in directory.iterdir():
            if file_path.is_file():
                stat = file_path.stat()
                files.append(FileResponse(
                    name=file_path.name,
                    path=str(file_path.relative_to(FILES_DIR)),
                    size=stat.st_size,
                    type=file_path.suffix,
                    created_at=datetime.fromtimestamp(stat.st_ctime).isoformat(),
                    modified_at=datetime.fromtimestamp(stat.st_mtime).isoformat()
                ))
    
    return FileListResponse(files=files, total=len(files))

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    file_type: str = Form(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a file"""
    # Check if user has file write permission
    if current_user.role not in ["analyst", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to upload files"
        )
    
    # Determine upload directory based on file type
    if file_type == "config":
        upload_dir = CONFIG_DIR
    elif file_type == "reports":
        upload_dir = REPORTS_DIR
    elif file_type == "secrets":
        upload_dir = SECRETS_DIR
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Must be 'config', 'reports', or 'secrets'"
        )
    
    # Save file
    file_path = upload_dir / file.filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {
        "message": "File uploaded successfully",
        "filename": file.filename,
        "path": str(file_path.relative_to(FILES_DIR)),
        "size": file_path.stat().st_size
    }

@router.get("/read")
async def read_file(
    path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Read file content as text"""
    # Check if user has file read permission
    if current_user.role not in ["analyst", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to read files"
        )
    
    # Check orchestrator agent file read permission
    if not orchestrator_agent.check_permission("file_read", db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="File read permission denied for orchestrator agent"
        )
    
    full_path = FILES_DIR / path
    if not full_path.exists() or not full_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return {"path": path, "content": content}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error reading file: {str(e)}"
        )

@router.get("/download/{file_path:path}")
async def download_file(
    file_path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download a file"""
    # Check if user has file read permission
    if current_user.role not in ["analyst", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to download files"
        )
    
    # Check orchestrator agent file read permission
    if not orchestrator_agent.check_permission("file_read", db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="File read permission denied for orchestrator agent"
        )
    
    full_path = FILES_DIR / file_path
    if not full_path.exists() or not full_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    from fastapi.responses import FileResponse
    return FileResponse(
        path=str(full_path),
        filename=full_path.name,
        media_type='application/octet-stream'
    )

@router.delete("/delete/{file_path:path}")
async def delete_file(
    file_path: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a file"""
    # Check if user has file delete permission
    if current_user.role not in ["analyst", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to delete files"
        )
    
    # Check orchestrator agent file delete permission
    if not orchestrator_agent.check_permission("file_delete", db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="File delete permission denied for orchestrator agent"
        )
    
    full_path = FILES_DIR / file_path
    if not full_path.exists() or not full_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    full_path.unlink()
    return {"message": "File deleted successfully"}

@router.put("/update/{file_path:path}")
async def update_file(
    file_path: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a file"""
    # Check if user has file write permission
    if current_user.role not in ["analyst", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to update files"
        )
    
    full_path = FILES_DIR / file_path
    if not full_path.exists() or not full_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Update file
    with open(full_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {
        "message": "File updated successfully",
        "filename": file.filename,
        "path": str(full_path.relative_to(FILES_DIR)),
        "size": full_path.stat().st_size
    }