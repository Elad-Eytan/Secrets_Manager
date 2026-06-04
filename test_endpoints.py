"""
Test the Flask application endpoints
"""
import json
import requests
from base64 import b64encode

BASE_URL = "http://127.0.0.1:5000/api"

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'


def print_section(title):
    """Print a section header"""
    print(f"\n{Colors.BLUE}{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}{Colors.ENDC}\n")


def print_success(msg):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {msg}{Colors.ENDC}")


def print_error(msg):
    """Print error message"""
    print(f"{Colors.RED}✗ {msg}{Colors.ENDC}")


def print_info(msg):
    """Print info message"""
    print(f"{Colors.YELLOW}ℹ {msg}{Colors.ENDC}")


# Session cookies for maintaining login
session = requests.Session()


def test_home():
    """Test home endpoint"""
    print_section("Testing Home Endpoint")
    
    response = requests.get("http://127.0.0.1:5000/")
    if response.status_code == 200:
        print_success("Home endpoint accessible")
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' in content_type:
            print(f"Response: {json.dumps(response.json(), indent=2)}")
        else:
            print(f"Response: HTML page ({len(response.text)} bytes)")
    else:
        print_error(f"Home endpoint failed with status {response.status_code}")


def test_registration():
    """Test user registration"""
    print_section("Testing User Registration")
    
    user_data = {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "SecurePassword123"
    }
    
    response = session.post(f"{BASE_URL}/auth/register", json=user_data)
    
    if response.status_code == 201:
        print_success("User registration successful")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return True
    else:
        print_error(f"Registration failed with status {response.status_code}")
        print(f"Response: {response.text}")
        return False


def test_login():
    """Test user login"""
    print_section("Testing User Login")
    
    login_data = {
        "username": "testuser",
        "password": "SecurePassword123"
    }
    
    response = session.post(f"{BASE_URL}/auth/login", json=login_data)
    
    if response.status_code == 200:
        print_success("User login successful")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return True
    else:
        print_error(f"Login failed with status {response.status_code}")
        print(f"Response: {response.text}")
        return False


def test_create_secret():
    """Test creating a secret"""
    print_section("Testing Create Secret")
    
    secret_data = {
        "name": "My API Key",
        "value": "sk-prod-1234567890abcdef",
        "description": "Production API key for external service",
        "tags": "api,production,external",
        "type": "api_key"
    }
    
    response = session.post(f"{BASE_URL}/secrets", json=secret_data)
    
    if response.status_code == 201:
        print_success("Secret created successfully")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        return data.get('secret', {}).get('id')
    else:
        print_error(f"Create secret failed with status {response.status_code}")
        print(f"Response: {response.text}")
        return None


def test_list_secrets():
    """Test listing secrets"""
    print_section("Testing List Secrets")
    
    response = session.get(f"{BASE_URL}/secrets")
    
    if response.status_code == 200:
        print_success("Secrets listed successfully")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print_error(f"List secrets failed with status {response.status_code}")
        print(f"Response: {response.text}")


def test_get_secret(secret_id):
    """Test retrieving a secret"""
    print_section("Testing Get Secret")
    
    response = session.get(f"{BASE_URL}/secrets/{secret_id}")
    
    if response.status_code == 200:
        print_success("Secret retrieved successfully")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
    else:
        print_error(f"Get secret failed with status {response.status_code}")
        print(f"Response: {response.text}")


def test_update_secret(secret_id):
    """Test updating secret metadata"""
    print_section("Testing Update Secret")
    
    update_data = {
        "name": "My Updated API Key",
        "description": "Updated production API key",
        "tags": "api,production,external,updated"
    }
    
    response = session.put(f"{BASE_URL}/secrets/{secret_id}", json=update_data)
    
    if response.status_code == 200:
        print_success("Secret updated successfully")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print_error(f"Update secret failed with status {response.status_code}")
        print(f"Response: {response.text}")


def test_create_share(secret_id):
    """Test creating a share link"""
    print_section("Testing Create Share Link")
    
    share_data = {
        "expiry_minutes": 60,
        "access_limit": 3,
        "description": "Share with team lead for review"
    }
    
    response = session.post(f"{BASE_URL}/secrets/{secret_id}/share", json=share_data)
    
    if response.status_code == 201:
        print_success("Share link created successfully")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        return data.get('shared_secret', {}).get('token')
    else:
        print_error(f"Create share link failed with status {response.status_code}")
        print(f"Response: {response.text}")
        return None


def test_access_shared(token):
    """Test accessing a shared secret"""
    print_section("Testing Access Shared Secret")
    
    # Create a new session without authentication for this test
    public_session = requests.Session()
    
    response = public_session.get(f"{BASE_URL}/share/{token}")
    
    if response.status_code == 200:
        print_success("Shared secret accessed successfully")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print_error(f"Access shared secret failed with status {response.status_code}")
        print(f"Response: {response.text}")


def test_list_shares(secret_id):
    """Test listing shares for a secret"""
    print_section("Testing List Shares")
    
    response = session.get(f"{BASE_URL}/secrets/{secret_id}/shares")
    
    if response.status_code == 200:
        print_success("Shares listed successfully")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print_error(f"List shares failed with status {response.status_code}")
        print(f"Response: {response.text}")


def test_delete_secret(secret_id):
    """Test deleting a secret"""
    print_section("Testing Delete Secret")
    
    response = session.delete(f"{BASE_URL}/secrets/{secret_id}")
    
    if response.status_code == 200:
        print_success("Secret deleted successfully")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print_error(f"Delete secret failed with status {response.status_code}")
        print(f"Response: {response.text}")


def run_all_tests():
    """Run all tests in sequence"""
    print(f"\n{Colors.YELLOW}")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║  Secure Secrets Manager - API Endpoint Tests               ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}")
    
    # Test home
    test_home()
    
    # Test authentication
    if test_registration():
        if test_login():
            # Test secret management
            secret_id = test_create_secret()
            if secret_id:
                test_list_secrets()
                test_get_secret(secret_id)
                test_update_secret(secret_id)
                
                # Test sharing
                token = test_create_share(secret_id)
                if token:
                    test_list_shares(secret_id)
                    test_access_shared(token)
                
                # Test deletion
                test_delete_secret(secret_id)
    
    print_section("All Tests Completed")


if __name__ == '__main__':
    print_info("Make sure Flask server is running on http://127.0.0.1:5000")
    print_info("Press Ctrl+C to interrupt")
    
    try:
        run_all_tests()
    except requests.exceptions.ConnectionError:
        print_error("Could not connect to Flask server. Make sure it's running on http://127.0.0.1:5000")
    except KeyboardInterrupt:
        print_info("Tests interrupted by user")
