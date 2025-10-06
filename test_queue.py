#!/usr/bin/env python3
"""
Test script to send messages to the Azure Storage Queue for testing the download_worker function.
"""
import json
import os
from azure.storage.queue import QueueClient

def send_test_message():
    """Send a test message to the download-requests queue."""
    
    # Connection string from local.settings.json or environment variable
    conn_str = os.environ.get("serenitstorage_STORAGE") or "YOUR_AZURE_STORAGE_CONNECTION_STRING_HERE"
    
    # Create queue client
    queue_client = QueueClient.from_connection_string(conn_str, "download-requests")
    
    # Create the queue if it doesn't exist
    try:
        queue_client.create_queue()
        print("✅ Queue 'download-requests' created or already exists")
    except Exception as e:
        print(f"⚠️  Queue creation result: {e}")
    
    # Test message payload
    test_payload = {
        "user_id": "test_user_123",
        "job_id": "test_job_456",
        "video_url": "https://www.youtube.com/watch?v=dv13gl0a-FA",  # Short test video
        "container": "translate"
    }
    
    # Send message to queue
    message = json.dumps(test_payload)
    queue_client.send_message(message)
    
    print(f"✅ Test message sent to queue:")
    print(f"   User ID: {test_payload['user_id']}")
    print(f"   Job ID: {test_payload['job_id']}")
    print(f"   Video URL: {test_payload['video_url']}")
    print(f"\n🔄 The download_worker function should process this message automatically.")

def check_queue_status():
    """Check the current queue status."""
    conn_str = os.environ.get("serenitstorage_STORAGE") or "YOUR_AZURE_STORAGE_CONNECTION_STRING_HERE"
    
    queue_client = QueueClient.from_connection_string(conn_str, "download-requests")
    
    try:
        props = queue_client.get_queue_properties()
        print(f"📊 Queue Status:")
        print(f"   Messages in queue: {props.approximate_message_count}")
    except Exception as e:
        print(f"❌ Error checking queue: {e}")

if __name__ == "__main__":
    print("🧪 Azure Functions Queue Tester")
    print("================================")
    
    choice = input("\nChoose an option:\n1. Send test message\n2. Check queue status\n3. Both\nEnter (1-3): ").strip()
    
    if choice in ["1", "3"]:
        send_test_message()
    
    if choice in ["2", "3"]:
        print()
        check_queue_status()