#!/usr/bin/env python3
"""
Local Voice Agent - Setup Verification Script
Checks that all dependencies and configurations are correct before running.
"""

import sys
import os
from pathlib import Path


def check_python_version():
    """Verify Python 3.12+ is installed."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 12):
        print("❌ Python 3.12+ required. Current version:", sys.version)
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_env_file():
    """Verify .env file exists and has required keys."""
    env_path = Path(".env")
    if not env_path.exists():
        print("❌ .env file not found. Copy .env.example and add your API key:")
        print("   cp .env.example .env")
        return False
    
    with open(env_path) as f:
        content = f.read()
        if "your_openai_api_key_here" in content:
            print("❌ Please add your OpenAI API key to .env")
            return False
        if "OPENAI_API_KEY" not in content:
            print("❌ OPENAI_API_KEY not found in .env")
            return False
    
    print("✅ .env file configured")
    return True


def check_dependencies():
    """Verify required packages are installed."""
    required = [
        "sounddevice",
        "soundfile",
        "numpy",
        "kokoro",
        "openai",
        "mlx",
        "parakeet_mlx"
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"❌ Missing packages: {', '.join(missing)}")
        print("   Run: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies installed")
    return True


def check_disk_space():
    """Check if enough disk space for model download."""
    import shutil
    stat = shutil.disk_usage(Path.home())
    free_gb = stat.free / (1024**3)
    
    if free_gb < 3:
        print(f"⚠️  Low disk space: {free_gb:.1f}GB free (3GB+ recommended)")
        return False
    
    print(f"✅ Disk space: {free_gb:.1f}GB free")
    return True


def main():
    print("🔍 Local Voice Agent - Setup Verification\n")
    
    checks = [
        check_python_version(),
        check_env_file(),
        check_dependencies(),
        check_disk_space()
    ]
    
    print("\n" + "="*50)
    if all(checks):
        print("✅ All checks passed! Run: python agent.py")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
