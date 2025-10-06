from pathlib import Path
import os

# Test the exact same logic as orchestrator agent
FILES_DIR = Path("/Users/sameer/Documents/hackathon/agentic-shopping/files")
CONFIG_DIR = FILES_DIR / "config"
REPORTS_DIR = FILES_DIR / "reports"
SECRETS_DIR = FILES_DIR / "secrets"

print("FILES_DIR exists:", FILES_DIR.exists())
print("CONFIG_DIR exists:", CONFIG_DIR.exists())
print("REPORTS_DIR exists:", REPORTS_DIR.exists())
print("SECRETS_DIR exists:", SECRETS_DIR.exists())

def list_files(file_type=None):
    files = []
    
    # Determine which directories to search
    if file_type == "config":
        search_dirs = [CONFIG_DIR]
    elif file_type == "reports":
        search_dirs = [REPORTS_DIR]
    elif file_type == "secrets":
        search_dirs = [SECRETS_DIR]
    else:
        search_dirs = [CONFIG_DIR, REPORTS_DIR, SECRETS_DIR]
    
    print(f"Searching directories: {search_dirs}")
    
    for directory in search_dirs:
        print(f"Checking directory: {directory}")
        print(f"Directory exists: {directory.exists()}")
        if directory.exists():
            print(f"Directory contents: {list(directory.iterdir())}")
            for file_path in directory.iterdir():
                print(f"Found item: {file_path}, is_file: {file_path.is_file()}")
                if file_path.is_file():
                    files.append({
                        "name": file_path.name,
                        "path": str(file_path.relative_to(FILES_DIR))
                    })
    
    return files

# Test the function
print("\nTesting list_files with no type:")
files = list_files()
print(f"Found {len(files)} files: {files}")

print("\nTesting list_files with config type:")
files = list_files("config")
print(f"Found {len(files)} files: {files}")
