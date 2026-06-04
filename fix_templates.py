#!/usr/bin/env python
"""Fix url_for calls in templates"""
import os
import re
from pathlib import Path

template_dir = Path("app/templates")
frontend_routes = [
    'dashboard', 'list_secrets', 'create_secret', 'view_secret', 'edit_secret',
    'manage_shares', 'create_share', 'share_analytics', 'revoke_share', 'access_share',
    'delete_secret', 'login', 'register', 'logout', 'profile', 'change_password',
    'delete_account', 'index'
]

for template_file in template_dir.glob("*.html"):
    content = template_file.read_text()
    original = content
    
    # Replace url_for('route_name' with url_for('frontend.route_name'
    for route in frontend_routes:
        pattern = f"url_for('{route}'"
        replacement = f"url_for('frontend.{route}'"
        content = content.replace(pattern, replacement)
    
    if content != original:
        template_file.write_text(content)
        print(f"✅ Fixed: {template_file.name}")
    else:
        print(f"⏭️  No changes: {template_file.name}")

print("\nDone!")
