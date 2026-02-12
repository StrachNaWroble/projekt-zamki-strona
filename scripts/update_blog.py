#!/usr/bin/env python3
"""
Automated Blog Post Updater for Zamki Website
Extracts Facebook post ID from URL and updates posts.json
"""

import json
import os
import re
import sys
import argparse
from datetime import datetime

# Configuration
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_FILE = os.path.join(BASE_DIR, 'public_html/data/posts.json')
MAX_POSTS = 10  # Keep only N most recent posts

def extract_post_id(url):
    """
    Extract post ID from various Facebook URL formats:
    - https://www.facebook.com/zamkimojewyprawy/posts/1234567890
    - https://www.facebook.com/photo?fbid=1234567890&set=...
    - https://www.facebook.com/zamkimojewyprawy/posts/pfbid0...
    """
    # Pattern 1: /posts/[ID]
    match = re.search(r'/posts/(\d+)', url)
    if match:
        return match.group(1)
    
    # Pattern 2: /posts/pfbid[ID]
    match = re.search(r'/posts/(pfbid[a-zA-Z0-9]+)', url)
    if match:
        return match.group(1)
    
    # Pattern 3: fbid=ID
    match = re.search(r'fbid=(\d+)', url)
    if match:
        return match.group(1)
    
    # Pattern 4: Full URL as ID (some embeds use this)
    if 'facebook.com' in url:
        return url
    
    return None

def generate_embed_code(url, post_id):
    """
    Generate Facebook iframe embed code
    """
    # Clean URL for embed
    clean_url = url.replace('&', '%26')
    
    # For posts with pfbid or numeric ID
    if 'pfbid' in str(post_id) or str(post_id).isdigit():
        embed_url = f"https://www.facebook.com/plugins/post.php?href={clean_url}&show_text=true&width=700"
        embed_code = f'<iframe src="{embed_url}" width="700" height="533" style="border:none;overflow:hidden;background-color:white;" scrolling="no" frameborder="0" allowfullscreen="true" allow="autoplay; clipboard-write; encrypted-media; picture-in-picture; web-share"></iframe>'
    else:
        # For photos or other formats, use fb-post div
        embed_code = f'<div class="fb-post" data-href="{url}" data-width="700" data-show-text="true"><blockquote cite="{url}" class="fb-xfbml-parse-ignore">Post link: <a href="{url}">{url}</a></blockquote></div>'
    
    return embed_code

def load_posts():
    """Load existing posts from JSON file"""
    if not os.path.exists(POSTS_FILE):
        print(f"Warning: {POSTS_FILE} not found. Creating new file.")
        return []
    
    try:
        with open(POSTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in {POSTS_FILE}")
        return []

def save_posts(posts):
    """Save posts to JSON file"""
    os.makedirs(os.path.dirname(POSTS_FILE), exist_ok=True)
    with open(POSTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(posts, f, ensure_ascii=False, indent=4)

def post_exists(posts, embed_code):
    """Check if post already exists (prevent duplicates)"""
    for post in posts:
        if post.get('content') == embed_code:
            return True
    return False

def add_post(url):
    """Main function to add a new post"""
    # Extract post ID
    post_id = extract_post_id(url)
    if not post_id:
        print(f"Error: Could not extract post ID from URL: {url}")
        print("Supported formats:")
        print("  - https://www.facebook.com/zamkimojewyprawy/posts/123456")
        print("  - https://www.facebook.com/photo?fbid=123456&set=...")
        print("  - https://www.facebook.com/zamkimojewyprawy/posts/pfbid...")
        return False
    
    print(f"Extracted post ID: {post_id}")
    
    # Generate embed code
    embed_code = generate_embed_code(url, post_id)
    print(f"Generated embed code ({len(embed_code)} chars)")
    
    # Load existing posts
    posts = load_posts()
    print(f"Loaded {len(posts)} existing posts")
    
    # Check for duplicates
    if post_exists(posts, embed_code):
        print("Warning: This post already exists in posts.json")
        return False
    
    # Create new post entry
    new_post = {
        "type": "embed",
        "content": embed_code
    }
    
    # Prepend new post (newest first)
    posts.insert(0, new_post)
    
    # Limit to MAX_POSTS
    if len(posts) > MAX_POSTS:
        removed = len(posts) - MAX_POSTS
        posts = posts[:MAX_POSTS]
        print(f"Removed {removed} oldest post(s) to maintain limit of {MAX_POSTS}")
    
    # Save updated posts
    save_posts(posts)
    print(f"✓ Successfully added new post!")
    print(f"✓ Total posts: {len(posts)}")
    print(f"✓ Updated: {POSTS_FILE}")
    
    return True

def list_posts():
    """List all current posts"""
    posts = load_posts()
    print(f"\n=== Current Blog Posts ({len(posts)}) ===")
    for i, post in enumerate(posts, 1):
        content_preview = post.get('content', '')[:100] + '...'
        print(f"{i}. {content_preview}")
    print()

def main():
    parser = argparse.ArgumentParser(
        description='Update blog posts from Facebook URLs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Add a new post
  python3 update_blog.py --url "https://www.facebook.com/zamkimojewyprawy/posts/123456"
  
  # List current posts
  python3 update_blog.py --list
        """
    )
    
    parser.add_argument('--url', '-u', help='Facebook post URL to add')
    parser.add_argument('--list', '-l', action='store_true', help='List current posts')
    parser.add_argument('--max-posts', type=int, default=MAX_POSTS, 
                       help=f'Maximum number of posts to keep (default: {MAX_POSTS})')
    
    args = parser.parse_args()
    
    if args.list:
        list_posts()
    elif args.url:
        # Pass max_posts as parameter if different from default
        if args.max_posts != MAX_POSTS:
            print(f"Note: Custom max posts limit not yet implemented in add_post()")
        add_post(args.url)
    else:
        parser.print_help()
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
