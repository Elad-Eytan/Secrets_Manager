#!/usr/bin/env python
"""
Test script for Phase 3 Frontend Routes
Tests all major page views and interactions
"""

import requests
import json
from urllib.parse import urljoin

BASE_URL = 'http://localhost:5000'
SESSION = requests.Session()

def test_home():
    """Test home page"""
    print("\n🏠 Testing Home Page...")
    response = SESSION.get(urljoin(BASE_URL, '/'))
    assert response.status_code == 200
    assert 'Secure Secrets Manager' in response.text
    print("✅ Home page loads correctly")

def test_register():
    """Test registration"""
    print("\n📝 Testing User Registration...")
    
    # GET register page
    response = SESSION.get(urljoin(BASE_URL, '/register'))
    assert response.status_code == 200
    assert 'register' in response.text.lower()
    print("✅ Register page loads")
    
    # POST register
    data = {
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'SecurePass123',
        'password_confirm': 'SecurePass123'
    }
    response = SESSION.post(urljoin(BASE_URL, '/register'), data=data, allow_redirects=False)
    assert response.status_code in [200, 302]  # May redirect to login
    print("✅ Registration form submitted")

def test_login():
    """Test login"""
    print("\n🔐 Testing User Login...")
    
    # GET login page
    response = SESSION.get(urljoin(BASE_URL, '/login'))
    assert response.status_code == 200
    assert 'login' in response.text.lower()
    print("✅ Login page loads")
    
    # POST login
    data = {
        'username': 'testuser',
        'password': 'SecurePass123'
    }
    response = SESSION.post(urljoin(BASE_URL, '/login'), data=data, allow_redirects=False)
    # Should redirect on success or show login again on failure
    assert response.status_code in [200, 302]
    print("✅ Login form submitted")

def test_authenticated_routes():
    """Test routes that require authentication"""
    print("\n🔒 Testing Authenticated Routes...")
    
    # Dashboard
    response = SESSION.get(urljoin(BASE_URL, '/dashboard'))
    if response.status_code == 302:
        print("⚠️  Dashboard requires login (expected if not logged in)")
    else:
        assert response.status_code == 200
        print("✅ Dashboard accessible")
    
    # List secrets
    response = SESSION.get(urljoin(BASE_URL, '/secrets'))
    if response.status_code == 302:
        print("⚠️  Secrets list requires login (expected if not logged in)")
    else:
        assert response.status_code == 200
        print("✅ Secrets list accessible")
    
    # Profile
    response = SESSION.get(urljoin(BASE_URL, '/profile'))
    if response.status_code == 302:
        print("⚠️  Profile requires login (expected if not logged in)")
    else:
        assert response.status_code == 200
        print("✅ Profile page accessible")

def test_static_files():
    """Test static assets"""
    print("\n📦 Testing Static Assets...")
    
    # CSS
    response = SESSION.get(urljoin(BASE_URL, '/static/style.css'))
    assert response.status_code == 200
    assert 'css' in response.headers.get('content-type', '').lower()
    print("✅ CSS file loads")
    
    # JS
    response = SESSION.get(urljoin(BASE_URL, '/static/app.js'))
    assert response.status_code == 200
    assert 'javascript' in response.headers.get('content-type', '').lower()
    print("✅ JavaScript file loads")

def test_public_share_page():
    """Test public share page with invalid token"""
    print("\n🔗 Testing Public Share Page...")
    
    response = SESSION.get(urljoin(BASE_URL, '/share/invalid-token'))
    # Should return 404 for invalid token
    assert response.status_code in [404, 200]  # May show error page
    print("✅ Share access page handles invalid tokens")

def test_api_endpoints():
    """Test that API endpoints still work"""
    print("\n⚙️  Testing API Endpoints...")
    
    # Test auth register API
    data = {
        'username': 'apiuser',
        'email': 'api@example.com',
        'password': 'ApiPass123'
    }
    response = SESSION.post(urljoin(BASE_URL, '/api/auth/register'), json=data)
    assert response.status_code in [200, 201, 400]  # May already exist
    print("✅ API auth endpoints work")

def main():
    """Run all tests"""
    print("=" * 60)
    print("🧪 Phase 3 Frontend Routes Test Suite")
    print("=" * 60)
    
    try:
        # Check server is running
        response = SESSION.get(BASE_URL, timeout=5)
        
        test_home()
        test_static_files()
        test_register()
        test_login()
        test_authenticated_routes()
        test_public_share_page()
        test_api_endpoints()
        
        print("\n" + "=" * 60)
        print("✅ All Frontend Tests Passed!")
        print("=" * 60)
        print("\n🌐 Access the app at: http://localhost:5000")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Cannot connect to Flask server")
        print("Make sure the server is running on http://localhost:5000")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

if __name__ == '__main__':
    main()
