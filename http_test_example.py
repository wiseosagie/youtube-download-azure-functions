#!/usr/bin/env python3
"""
Simple HTTP endpoint for testing the download function via HTTP requests.
Add this to your function_app.py if you want HTTP-based testing.
"""
import azure.functions as func
import json
import logging

# Uncomment and add this to your function_app.py for HTTP testing:

"""
@app.function_name(name="test_download_http")
@app.route(route="test-download", auth_level=func.AuthLevel.ANONYMOUS)
def test_download_http(req: func.HttpRequest) -> func.HttpResponse:
    logging.info('HTTP trigger function processed a request.')
    
    try:
        # Get parameters from query string or JSON body
        video_url = req.params.get('url')
        job_id = req.params.get('job_id', 'http_test_job')
        
        if not video_url:
            try:
                req_body = req.get_json()
                video_url = req_body.get('url')
                job_id = req_body.get('job_id', 'http_test_job')
            except ValueError:
                pass
        
        if not video_url:
            return func.HttpResponse(
                "Please provide a 'url' parameter with the YouTube video URL",
                status_code=400
            )
        
        # Test the download function
        logging.info(f"Testing download for URL: {video_url}")
        result_path = download_youtube_to_mp4(video_url, job_id)
        
        return func.HttpResponse(
            json.dumps({
                "success": True,
                "message": "Download completed successfully",
                "job_id": job_id,
                "file_path": result_path
            }),
            status_code=200,
            mimetype="application/json"
        )
        
    except Exception as e:
        logging.error(f"HTTP test failed: {e}")
        return func.HttpResponse(
            json.dumps({
                "success": False,
                "error": str(e)
            }),
            status_code=500,
            mimetype="application/json"
        )
"""

print("""
To add HTTP testing to your function app:

1. Copy the function above and add it to your function_app.py
2. Restart the Azure Functions host
3. Test with:
   curl "http://localhost:7071/api/test-download?url=https://www.youtube.com/watch?v=dv13gl0a-FA"

Or use a tool like Postman to send POST requests to:
   http://localhost:7071/api/test-download
   
With JSON body:
   {
     "url": "https://www.youtube.com/watch?v=dv13gl0a-FA",
     "job_id": "test_123"
   }
""")