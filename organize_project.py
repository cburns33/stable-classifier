"""
Organize Stable Classifier Project Structure
Reorganizes files into logical subfolders.

Usage:
    python organize_project.py
"""

import os
import shutil
from pathlib import Path

def create_folder_structure():
    """Create the organized folder structure."""
    folders = [
        "core",
        "interfaces/web",
        "interfaces/desktop", 
        "interfaces/cli",
        "tools",
        "setup",
        "launchers",
        "docs",
        "data/input",
        "data/results",
        "config"
    ]
    
    for folder in folders:
        Path(folder).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created folder: {folder}")

def move_files():
    """Move files to their appropriate folders."""
    
    # File mapping: destination -> source files
    file_moves = {
        "core/": [
            "classifier.py",
            "sourcer.py", 
            "config.py",
            "utils.py"
        ],
        "interfaces/web/": [
            "web_interface.py",
            "simple_web_interface.py"
        ],
        "interfaces/desktop/": [
            "gui_interface.py"
        ],
        "interfaces/cli/": [
            "interactive_classifier.py"
        ],
        "tools/": [
            "analyze_results.py",
            "data_manager.py",
            "cost_manager.py", 
            "cost_tracker.py"
        ],
        "setup/": [
            "setup_wizard.py",
            "requirements.txt",
            "requirements_web.txt"
        ],
        "launchers/": [
            "Start Web Interface.bat",
            "Start Simple Web Interface.bat",
            "Start Desktop GUI.bat",
            "Start Interactive CLI.bat",
            "Create Desktop Shortcuts - Fixed.ps1"
        ],
        "docs/": [
            "README.md",
            "PROJECT_OVERVIEW.md",
            "USER_INTERFACE_OPTIONS.md",
            "FOLDER_ORGANIZATION.md"
        ],
        "data/input/": [
            "addresses.csv",
            "top50_san_antonio.csv"
        ],
        "data/results/": [
            "results.csv",
            "sourced_addresses.csv", 
            "las_vegas_results.csv",
            "san_antonio_results.csv"
        ],
        "config/": [
            ".env"
        ]
    }
    
    for destination, files in file_moves.items():
        for file in files:
            if os.path.exists(file):
                try:
                    shutil.move(file, destination + file)
                    print(f"✅ Moved {file} to {destination}")
                except Exception as e:
                    print(f"❌ Failed to move {file}: {e}")
            else:
                print(f"⚠️ File not found: {file}")

def remove_unnecessary_files():
    """Remove redundant and unnecessary files."""
    files_to_remove = [
        "Create Desktop Shortcuts.ps1",  # Broken version
        "fix_pandas_install.py",         # No longer needed
        "PANDAS_FIX.md",                 # No longer needed
    ]
    
    folders_to_remove = [
        "__pycache__",                   # Python cache
    ]
    
    for file in files_to_remove:
        if os.path.exists(file):
            try:
                os.remove(file)
                print(f"🗑️ Removed: {file}")
            except Exception as e:
                print(f"❌ Failed to remove {file}: {e}")
    
    for folder in folders_to_remove:
        if os.path.exists(folder):
            try:
                shutil.rmtree(folder)
                print(f"🗑️ Removed folder: {folder}")
            except Exception as e:
                print(f"❌ Failed to remove {folder}: {e}")

def update_launchers():
    """Update launcher batch files to work with new structure."""
    launcher_updates = {
        "launchers/Start Web Interface.bat": "cd /d \"%~dp0\\..\" && streamlit run interfaces/web/web_interface.py",
        "launchers/Start Simple Web Interface.bat": "cd /d \"%~dp0\\..\" && python interfaces/web/simple_web_interface.py",
        "launchers/Start Desktop GUI.bat": "cd /d \"%~dp0\\..\" && python interfaces/desktop/gui_interface.py",
        "launchers/Start Interactive CLI.bat": "cd /d \"%~dp0\\..\" && python interfaces/cli/interactive_classifier.py"
    }
    
    for launcher, new_command in launcher_updates.items():
        if os.path.exists(launcher):
            try:
                with open(launcher, 'w') as f:
                    f.write(f"@echo off\n")
                    f.write(f"echo Starting Strip Center Classifier...\n")
                    f.write(f"echo.\n")
                    f.write(f"cd /d \"%~dp0\\..\"\n")
                    f.write(f"{new_command}\n")
                    f.write(f"pause\n")
                print(f"✅ Updated: {launcher}")
            except Exception as e:
                print(f"❌ Failed to update {launcher}: {e}")

def main():
    """Main organization function."""
    print("🗂️ Organizing Stable Classifier Project Structure")
    print("=" * 50)
    
    # Step 1: Create folder structure
    print("\n📁 Creating folder structure...")
    create_folder_structure()
    
    # Step 2: Move files
    print("\n📦 Moving files to appropriate folders...")
    move_files()
    
    # Step 3: Remove unnecessary files
    print("\n🗑️ Removing unnecessary files...")
    remove_unnecessary_files()
    
    # Step 4: Update launchers
    print("\n🔧 Updating launcher scripts...")
    update_launchers()
    
    print("\n✅ Project organization complete!")
    print("\n📋 New Structure:")
    print("├── core/           # Core classification system")
    print("├── interfaces/    # User interfaces")
    print("├── tools/          # Analysis and management tools")
    print("├── setup/          # Setup and configuration")
    print("├── launchers/      # Easy launch files")
    print("├── docs/           # Documentation")
    print("├── data/           # Input and result files")
    print("└── config/         # Configuration files")

if __name__ == "__main__":
    main()
