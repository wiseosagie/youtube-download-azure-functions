#!/usr/bin/env python3
"""
Manual testing scripts for Azure Functions - covers all testing scenarios
"""
import requests
import json
import time
import os
from azure.storage.queue import QueueClient

# Color codes for nice output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_success(msg):
    print(f"{Colors.GREEN}✅ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}❌ {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.BLUE}ℹ️  {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠️  {msg}{Colors.END}")

def print_header(msg):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{Colors.END}")

def test_local_health_endpoint():
    """Test the health check endpoint running locally"""
    print_header("Testing Local Health Endpoint")
    
    try:
        response = requests.get("http://localhost:7072/api/health", timeout=10)
        if response.status_code == 200:
            print_success("Health endpoint is working!")
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Health check failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Could not connect to local function host")
        print_info("Make sure to run: func host start --port 7072")
        return False
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return False

def test_local_download_endpoint():
    """Test the download endpoint running locally"""
    print_header("Testing Local Download Endpoint")
    
    # Using a very short test video
    test_payload = {
        "video_url": "https://www.youtube.com/watch?v=dv13gl0a-FA",  # 11 seconds
        "user_id": "test_user_123", 
        "job_id": "local_test_" + str(int(time.time())),
        "container": "translate"
    }
    
    try:
        print_info(f"Testing download with job_id: {test_payload['job_id']}")
        response = requests.post(
            "http://localhost:7072/api/download",
            json=test_payload,
            timeout=60  # YouTube downloads can take time
        )
        
        if response.status_code == 200:
            print_success("Download request succeeded!")
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Download failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error("Could not connect to local function host")
        print_info("Make sure to run: func host start --port 7072")
        return False
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return False

def test_azure_health_endpoint(function_url):
    """Test the health endpoint on deployed Azure function"""
    print_header("Testing Azure Health Endpoint")
    
    try:
        response = requests.get(f"{function_url}/api/health", timeout=10)
        if response.status_code == 200:
            print_success("Azure health endpoint is working!")
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Azure health check failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
    except Exception as e:
        print_error(f"Error testing Azure endpoint: {e}")
        return False

def test_azure_download_endpoint(function_url, function_key=None):
    """Test the download endpoint on deployed Azure function"""
    print_header("Testing Azure Download Endpoint")
    
    test_payload = {
        "video_url": "https://www.youtube.com/watch?v=dv13gl0a-FA",
        "user_id": "azure_test_user", 
        "job_id": "azure_test_" + str(int(time.time())),
        "container": "translate"
    }
    
    headers = {"Content-Type": "application/json"}
    if function_key:
        headers["x-functions-key"] = function_key
    
    try:
        print_info(f"Testing Azure download with job_id: {test_payload['job_id']}")
        response = requests.post(
            f"{function_url}/api/download",
            json=test_payload,
            headers=headers,
            timeout=90
        )
        
        if response.status_code == 200:
            print_success("Azure download request succeeded!")
            data = response.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Azure download failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print_error(f"Error testing Azure download: {e}")
        return False

def test_queue_functionality():
    """Test the queue trigger functionality"""
    print_header("Testing Queue Functionality")
    
    # Get connection string from environment variable or local.settings.json
    conn_str = os.environ.get("serenitstorage_STORAGE") or "YOUR_AZURE_STORAGE_CONNECTION_STRING_HERE"
    
    try:
        queue_client = QueueClient.from_connection_string(conn_str, "download-requests")
        
        # Check queue exists
        props = queue_client.get_queue_properties()
        print_info(f"Queue has {props.approximate_message_count} messages")
        
        # Send test message
        test_message = {
            "user_id": "queue_test_user",
            "job_id": "queue_test_" + str(int(time.time())),
            "video_url": "https://www.youtube.com/watch?v=dv13gl0a-FA",
            "container": "translate"
        }
        
        queue_client.send_message(json.dumps(test_message))
        print_success(f"Test message sent to queue: {test_message['job_id']}")
        print_info("Check your function logs to see if the message was processed")
        return True
        
    except Exception as e:
        print_error(f"Queue test failed: {e}")
        return False

def run_comprehensive_tests():
    """Run all tests in sequence"""
    print_header("Comprehensive Azure Functions Testing")
    
    results = {}
    
    # Test 1: Local health check
    results['local_health'] = test_local_health_endpoint()
    
    # Test 2: Local download (only if health passed)
    if results['local_health']:
        results['local_download'] = test_local_download_endpoint()
    else:
        print_warning("Skipping local download test - health check failed")
        results['local_download'] = False
    
    # Test 3: Queue functionality
    results['queue'] = test_queue_functionality()
    
    # Test 4: Azure endpoints (when ready)
    azure_url = "https://youtube-download-esedc2c2epb4f6f7.eastus2-01.azurewebsites.net"
    print_info(f"To test Azure endpoints, use: {azure_url}")
    results['azure_health'] = test_azure_health_endpoint(azure_url)
    
    # Summary
    print_header("Test Results Summary")
    for test_name, passed in results.items():
        status = "PASSED" if passed else "FAILED"
        color = Colors.GREEN if passed else Colors.RED
        print(f"{color}{test_name.replace('_', ' ').title()}: {status}{Colors.END}")
    
    total_passed = sum(results.values())
    total_tests = len(results)
    print(f"\n{Colors.BOLD}Overall: {total_passed}/{total_tests} tests passed{Colors.END}")
    
    return results

if __name__ == "__main__":
    print("🧪 Azure Functions Manual Testing Suite")
    print("========================================")
    
    print("\nAvailable test functions:")
    print("1. test_local_health_endpoint() - Test local health check")
    print("2. test_local_download_endpoint() - Test local download")
    print("3. test_queue_functionality() - Test Azure queue")
    print("4. test_azure_health_endpoint(url) - Test deployed health check")
    print("5. test_azure_download_endpoint(url, key) - Test deployed download")
    print("6. run_comprehensive_tests() - Run all tests")
    
    # Interactive mode
    while True:
        print("\nChoose a test:")
        print("1. Local health check")
        print("2. Local download test")
        print("3. Queue test")
        print("4. Azure health check")  
        print("5. Run all tests")
        print("6. Exit")
        
        choice = input("\nEnter choice (1-6): ").strip()
        
        if choice == "1":
            test_local_health_endpoint()
        elif choice == "2":
            test_local_download_endpoint()
        elif choice == "3":
            test_queue_functionality()
        elif choice == "4":
            url = input("Enter Azure function URL: ").strip()
            if url:
                test_azure_health_endpoint(url)
        elif choice == "5":
            run_comprehensive_tests()
        elif choice == "6":
            print("Goodbye! 👋")
            break
        else:
            print("Invalid choice, please try again.")