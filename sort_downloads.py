#!/usr/bin/env python3
"""Sort downloads folder by file type into categorized subfolders.

Works on any Windows user's laptop - automatically detects the current user's
Downloads folder and configures itself accordingly.
"""

import os
import shutil
import yaml
from pathlib import Path
import sys
from datetime import datetime


def get_current_user_downloads_dir():
    """Get the current user's Downloads directory, device-agnostic."""
    # Method 1: Use environment variable %USERPROFILE%
    home_drive = os.environ.get("USERPROFILE", "")
    if home_drive:
        username = os.environ.get("USERNAME", "Vspol")
        downloads_path = os.path.join(home_drive, "Users", username, "Downloads")
        if os.path.exists(downloads_path):
            return downloads_path
    
    # Method 2: Use os.path expanduser (cross-platform)
    home = os.path.expanduser("~/Downloads")
    if os.path.exists(home):
        return home
    
    # Method 3: Default fallback
    return os.path.join(os.path.expanduser("~"), "Downloads")


def load_config(config_path="config.yaml"):
    """Load configuration from YAML file.
    
    Automatically detects the current user's Downloads directory.
    """
    # Start with defaults, but override downloads_dir to be device-agnostic
    default_config = {
        "downloads_dir": None,  # Will be set dynamically
        "inactive_window": {
            "start_time": "22:00",
            "end_time": "06:00"
        },
        "categories": {
            "Images": {
                "extensions": [".jpg", ".jpeg", ".png", ".gif", ".webp"],
                "description": "Image files"
            },
            "Videos": {
                "extensions": [".mp4", ".mov", ".avi", ".mkv", ".wmv"],
                "description": "Video files"
            },
            "PDFs": {
                "extensions": [".pdf"],
                "description": "PDF documents"
            },
            "Music": {
                "extensions": [".mp3", ".wav", ".flac", ".m4a"],
                "description": "Audio files"
            },
            "Archives": {
                "extensions": [".zip", ".rar", ".7z", ".tar", ".gz"],
                "description": "Compressed archives"
            },
            "Installers": {
                "extensions": [".exe", ".msi", ".msixbundle"],
                "description": "Installer packages"
            },
            "School": {
                "keywords": ["school", "rubric", "project", "econ", "math", "english", "science", "physics", "biology", "chemistry", "history"],
                "description": "School-related files"
            },
            "Docs": {
                "extensions": [".txt", ".doc", ".docx", ".html"],
                "description": "Document files"
            }
        }
    }
    
    # If config exists, load it and merge
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            user_config = yaml.safe_load(f)
        # Merge user config with defaults
        for key, value in default_config.items():
            if key in user_config:
                # Don't override downloads_dir if user set it explicitly, 
                # but if it's None, use the detected path
                if key == "downloads_dir":
                    if value is None:
                        default_config[key] = get_current_user_downloads_dir()
                else:
                    default_config[key].update(user_config[key])
    
    # Ensure downloads_dir is set
    if default_config["downloads_dir"] is None:
        default_config["downloads_dir"] = get_current_user_downloads_dir()
    
    return default_config


def get_file_category(file_name, categories):
    """Determine the category for a file based on extension and keywords."""
    lower_name = file_name.lower()
    
    # Check keywords first (for School category)
    for cat_name, cat_config in categories.items():
        if "keywords" in cat_config:
            for keyword in cat_config["keywords"]:
                if keyword.lower() in lower_name:
                    return cat_name
    
    # Check extensions
    ext = os.path.splitext(file_name)[1].lower()
    for cat_name, cat_config in categories.items():
        if "extensions" in cat_config:
            if ext in cat_config["extensions"]:
                return cat_name
    
    return None


def sort_downloads(downloads_dir, categories):
    """Sort files in the downloads directory into categorized folders."""
    moved_files = []
    
    if not os.path.exists(downloads_dir):
        print(f"Downloads directory not found: {downloads_dir}")
        return moved_files
    
    # Get all items in the downloads directory
    items = os.listdir(downloads_dir)
    
    for item in items:
        item_path = os.path.join(downloads_dir, item)
        
        # Skip directories (they're already categories)
        if os.path.isdir(item_path):
            continue
        
        # Determine category
        category = get_file_category(item, categories)
        
        if category is None:
            # print(f"No category for: {item}")
            continue
        
        # Create destination folder if needed
        category_dir = os.path.join(downloads_dir, category)
        if not os.path.exists(category_dir):
            os.makedirs(category_dir, exist_ok=True)
        
        # Move file if not already in destination
        dest_path = os.path.join(category_dir, item)
        if os.path.exists(dest_path):
            # print(f"Skipping (already exists): {item}")
            pass
        else:
            try:
                shutil.move(item_path, dest_path)
                moved_files.append((item, category))
                # print(f"Moved: {item} -> {category}/")
            except Exception as e:
                print(f"Error moving {item}: {e}")
    
    return moved_files


def check_inactive_time(inactive_config):
    """Check if current time is within the inactive window."""
    now = datetime.now()
    current_time = now.strftime("%H:%M")
    
    start = inactive_config["start_time"]
    end = inactive_config["end_time"]
    
    # Handle overnight window (e.g., 22:00 to 06:00)
    if start > end:
        # Window crosses midnight: active if current_time >= start OR current_time < end
        return current_time >= start or current_time < end
    else:
        # Normal window: active if start <= current_time <= end
        return start <= current_time <= end


def main():
    """Main entry point."""
    print("=" * 50)
    print("Download Sorter")
    print("=" * 50)
    
    # Load configuration (auto-detects user's Downloads dir)
    config = load_config()
    downloads_dir = config["downloads_dir"]
    categories = config["categories"]
    
    # Check if we should run (inactive time check)
    if not check_inactive_time(config["inactive_window"]):
        current_time = __import__("datetime").datetime.now().strftime("%H:%M")
        print(f"Current time: {current_time}")
        print(f"Outside inactive window ({config['inactive_window']['start_time']} - {config['inactive_window']['end_time']}).")
        print("Exiting. The script will run automatically during your next inactive period.")
        return
    
    print(f"Scanning: {downloads_dir}")
    print(f"Inactive window active. Sorting files...")
    
    # Sort files
    moved = sort_downloads(downloads_dir, categories)
    
    print("-" * 50)
    print(f"Done! Moved {len(moved)} files.")
    
    if moved:
        for file_name, category in moved:
            print(f"  {file_name} -> {category}/")
    
    print("=" * 50)


if __name__ == "__main__":
    main()