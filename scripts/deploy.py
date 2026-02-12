#!/usr/bin/env python3
"""
FTP Deployment Script for Zamki Website
Syncs local public_html folder to remote FTP server
"""

import os
import json
import ftplib
import argparse
import sys
from concurrent.futures import ThreadPoolExecutor

# Config
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRETS_FILE = os.path.join(BASE_DIR, 'secrets.json')
LOCAL_ROOT = os.path.join(BASE_DIR, 'public_html')

def load_secrets():
    if not os.path.exists(SECRETS_FILE):
        print(f"Error: {SECRETS_FILE} not found.")
        print("Please create it with: { 'ftp_host': '...', 'ftp_user': '...', 'ftp_pass': '...' }")
        sys.exit(1)
    
    with open(SECRETS_FILE, 'r') as f:
        return json.load(f)

def connect_ftp(secrets):
    ftp = ftplib.FTP(secrets['ftp_host'])
    ftp.login(secrets['ftp_user'], secrets['ftp_pass'])
    return ftp

def upload_file(ftp, local_path, remote_path):
    try:
        with open(local_path, 'rb') as f:
            ftp.storbinary(f'STOR {remote_path}', f)
        print(f"✓ Uploaded: {remote_path}")
        return True
    except Exception as e:
        print(f"✗ Error uploading {remote_path}: {e}")
        return False

def ensure_remote_dir(ftp, remote_dir):
    """Recursively create remote directories"""
    parts = [p for p in remote_dir.split('/') if p]
    current = ""
    
    # If path starts with /, keep it absolute if server supports it, 
    # but usually FTP commands are relative or simplified.
    # Assuming remote_path in secrets is the root we work from.
    pass 
    # Simplified: Just try CWD, if fail MKD
    
    try:
        ftp.cwd(remote_dir)
        ftp.cwd('..') # Go back if successful
    except:
        # Check if parent exists, if not recurse... (simplified for now)
        pass

def deploy(secrets, dry_run=False):
    ftp = connect_ftp(secrets)
    remote_root = secrets.get('remote_path', '/public_html')
    
    print(f"Connected to {secrets['ftp_host']} as {secrets['ftp_user']}")
    print(f"Deploying from: {LOCAL_ROOT}")
    print(f"To remote: {remote_root}")
    print("-" * 40)

    try:
        ftp.cwd(remote_root)
    except Exception as e:
        print(f"Error: Could not change to remote directory {remote_root}. Check secrets.json.")
        print(e)
        return

    # Helper to walk and upload
    for root, dirs, files in os.walk(LOCAL_ROOT):
        # Create relative path from LOCAL_ROOT
        rel_path = os.path.relpath(root, LOCAL_ROOT)
        if rel_path == '.':
            rel_path = ''
            
        # Target remote directory
        target_dir = os.path.join(remote_root, rel_path).replace('\\', '/')
        
        # Ensure remote dir exists (naive approach: just try MKD)
        # For deep structures this might fail if parent doesn't exist, 
        # but public_html usually has flat or shallow structure for this project.
        if rel_path:
            try:
                ftp.mkd(target_dir)
            except:
                pass # Exists or error

        for file in files:
            local_file = os.path.join(root, file)
            remote_file = os.path.join(target_dir, file).replace('\\', '/')
            
            # TODO: Smart sync (check size/time) - for now overwrite all or specific
            if dry_run:
                print(f"[DRY RUN] Would upload: {file} -> {remote_file}")
            else:
                print(f"Uploading {file}...")
                with open(local_file, 'rb') as f:
                    ftp.storbinary(f'STOR {remote_file}', f)

    ftp.quit()
    print("-" * 40)
    print("Deployment complete!")

if __name__ == '__main__':
    secrets = load_secrets()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--dry-run':
        deploy(secrets, dry_run=True)
    else:
        deploy(secrets)
