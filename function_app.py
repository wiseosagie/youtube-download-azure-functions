import azure.functions as func
import base64
import json, os, tempfile, shutil, subprocess, logging, traceback
from azure.storage.blob import BlobServiceClient
from datetime import datetime
import time
import random

app = func.FunctionApp()
logging.basicConfig(level=logging.INFO, force=True)

def send_blocking_alert(error_message: str, video_url: str, job_id: str):
    """Send alert when YouTube blocking is detected"""
    try:
        # Log critical alert
        logging.critical("=" * 80)
        logging.critical("YOUTUBE BLOCKING DETECTED!")
        logging.critical("Error: %s", error_message)
        logging.critical("Video URL: %s", video_url)
        logging.critical("Job ID: %s", job_id)
        logging.critical("Timestamp: %s", datetime.utcnow().isoformat())
        logging.critical("=" * 80)
        
        # Store alert in blob storage for monitoring dashboard
        try:
            bsc = BlobServiceClient.from_connection_string(os.environ["serenitstorage_STORAGE"])
            alert_blob = f"alerts/blocking/{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{job_id}.json"
            alert_data = {
                "type": "youtube_blocking",
                "error": error_message,
                "video_url": video_url,
                "job_id": job_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            bsc.get_blob_client(container="translate", blob=alert_blob).upload_blob(
                json.dumps(alert_data).encode(), 
                overwrite=True
            )
        except Exception as e:
            logging.error("Failed to store alert in blob: %s", e)
            
        # TODO: Add your alerting mechanism here:
        # - Send email via SendGrid
        # - Post to Teams/Slack webhook
        # - Trigger Azure Monitor custom metric
        # - Send SMS via Twilio
        
    except Exception as e:
        logging.error("Failed to send blocking alert: %s", e)

def download_youtube_to_mp4(video_url: str, job_id: str) -> str:
    time.sleep(random.uniform(2, 5))
    try:
        import yt_dlp
    except ImportError:
        logging.error("yt-dlp not installed. Add it to requirements.txt and pip install.")
        raise

    # -----------------------------------------------------------
    # ADDED CODE: Define the path to cookies.txt and configure yt-dlp
    # -----------------------------------------------------------
    # Get the directory of the currently executing script (__file__)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_cookie_path = os.path.join(script_dir, "cookies.txt")
    
    # Define a path in the Writable Temporary Directory
    temp_dir = tempfile.gettempdir()
    writable_cookie_path = os.path.join(temp_dir, "cookies.txt")
    
    ydl_opts_custom = {}
    
    if os.path.exists(source_cookie_path):
        try:
            # 1. Copy the read-only file to the writable temp directory
            shutil.copy2(source_cookie_path, writable_cookie_path)
            
            # 2. Use the new writable path for yt-dlp
            ydl_opts_custom["cookiefile"] = writable_cookie_path
            logging.info("Using copied cookie file: %s", writable_cookie_path)
            
        except Exception as e:
            # Log an error if the copy operation itself fails
            logging.error("Failed to copy cookies.txt to temp directory: %s", e)
            # Proceed without cookies, or re-raise if cookies are mandatory
            
    else:
        logging.warning("Cookie file 'cookies.txt' not found at deployment path: %s", source_cookie_path)
    # -----------------------------------------------------------


    tmp = tempfile.gettempdir()
    outtmpl = os.path.join(tmp, f"{job_id}_%(id)s.%(ext)s")
    ydl_opts = {
        "format": "mp4[height<=1080][ext=mp4]/best[ext=mp4]/best",
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        **ydl_opts_custom, # Merge the cookie option here
    }
    
    logging.info("yt-dlp starting: %s", video_url)
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)
            src = ydl.prepare_filename(info)
    except Exception as e:
        error_msg = str(e).lower()
        
        # Detect YouTube blocking patterns
        blocking_indicators = [
            '429', 'too many requests',
            '403', 'forbidden',
            'blocked', 'captcha',
            'unable to extract', 
            'sign in to confirm',
            'this video is not available'
        ]
        
        if any(indicator in error_msg for indicator in blocking_indicators):
            logging.error("YouTube blocking detected: %s", e)
            send_blocking_alert(str(e), video_url, job_id)
            raise RuntimeError(f"YouTube blocking detected: {str(e)}")
        
        # Re-raise other errors normally
        raise

    final_mp4 = os.path.join(tmp, f"{job_id}_video.mp4")
    if src.lower().endswith(".mp4"):
        if os.path.exists(final_mp4):
            os.remove(final_mp4)
        shutil.move(src, final_mp4)
        logging.info("Download complete: %s", final_mp4)
        return final_mp4

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        logging.error("ffmpeg not found on PATH; cannot remux non-MP4 download.")
        raise RuntimeError("ffmpeg not found")
    subprocess.run([ffmpeg, "-y", "-i", src, "-c", "copy", final_mp4], check=True)
    os.remove(src)
    logging.info("Remuxed to MP4: %s", final_mp4)
    return final_mp4

@app.function_name(name="health_check")
@app.route(route="health", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def health_check(req: func.HttpRequest) -> func.HttpResponse:
    """
    Health check endpoint to verify YouTube access is working.
    Call this periodically from Azure Monitor or external monitoring service.
    
    GET /api/health
    """
    try:
        import yt_dlp

        script_dir = os.path.dirname(os.path.abspath(__file__))
        cookie_file_path = os.path.join(script_dir, "cookies.txt")

        ydl_hc_opts = {'quiet': True, 'no_warnings': True}
        if os.path.exists(cookie_file_path):
             ydl_hc_opts["cookiefile"] = cookie_file_path
             logging.info("Health Check using cookie file.")
        
        # Test with a known, stable YouTube video (Me at the zoo - first YouTube video)
        test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
        
        logging.info("Running health check against YouTube")
        
        with yt_dlp.YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            # Extract info without downloading to test connectivity
            info = ydl.extract_info(test_url, download=False)
            
        logging.info("Health check passed - YouTube access OK")
        
        return func.HttpResponse(
            json.dumps({
                "status": "healthy",
                "service": "youtube_download",
                "timestamp": datetime.utcnow().isoformat(),
                "message": "YouTube access is working normally"
            }),
            status_code=200,
            mimetype="application/json"
        )
        
    except Exception as e:
        error_msg = str(e).lower()
        
        # Check if it's a blocking issue
        is_blocked = any(indicator in error_msg for indicator in [
            '429', '403', 'blocked', 'captcha', 'forbidden'
        ])
        
        if is_blocked:
            logging.error("Health check FAILED - YouTube blocking detected: %s", e)
            send_blocking_alert(str(e), test_url, "health_check")
        else:
            logging.error("Health check FAILED - Other error: %s", e)
        
        return func.HttpResponse(
            json.dumps({
                "status": "unhealthy",
                "service": "youtube_download",
                "timestamp": datetime.utcnow().isoformat(),
                "error": str(e),
                "is_blocking": is_blocked,
                "message": "YouTube blocking detected" if is_blocked else "Service error"
            }),
            status_code=503,
            mimetype="application/json"
        )


@app.function_name(name="download_video")
@app.route(route="download", methods=["POST"], auth_level=func.AuthLevel.FUNCTION)
def download_video_http(req: func.HttpRequest) -> func.HttpResponse:
    """
    HTTP endpoint to download a video.
    
    POST /api/download
    Body: {
        "video_url": "https://youtube.com/watch?v=...",
        "user_id": "user123",
        "job_id": "job456",
        "container": "translate"  // optional, defaults to "translate"
    }
    """
    try:
        # Parse request body
        req_body = req.get_json()
        video_url = req_body.get("video_url")
        user_id = req_body.get("user_id")
        job_id = req_body.get("job_id")
        container = req_body.get("container", "translate")
        
        # Validate required parameters
        if not video_url or not user_id or not job_id:
            return func.HttpResponse(
                json.dumps({
                    "error": "Missing required parameters",
                    "required": ["video_url", "user_id", "job_id"]
                }),
                status_code=400,
                mimetype="application/json"
            )
        
        logging.info("HTTP download request: job=%s user=%s url=%s", job_id, user_id, video_url)
        
        # Download the video
        mp4_path = download_youtube_to_mp4(video_url, job_id)
        
        # Upload to blob storage
        bsc = BlobServiceClient.from_connection_string(os.environ["serenitstorage_STORAGE"])
        blob_path = f"users/{user_id}/original/{job_id}/video.mp4"
        
        with open(mp4_path, "rb") as f:
            bsc.get_blob_client(container=container, blob=blob_path).upload_blob(f, overwrite=True)
        logging.info("Uploaded: %s/%s", container, blob_path)
        
        # Create completion marker
        marker = f"users/{user_id}/process/{job_id}/download_worker.json"
        bsc.get_blob_client(container=container, blob=marker).upload_blob(
            json.dumps({"ok": True, "blob_path": blob_path}).encode(), 
            overwrite=True
        )
        
        # Clean up temp file
        if os.path.exists(mp4_path):
            os.remove(mp4_path)
            logging.info("Cleaned up temp file: %s", mp4_path)
        
        return func.HttpResponse(
            json.dumps({
                "status": "success",
                "blob_path": blob_path,
                "container": container,
                "job_id": job_id,
                "user_id": user_id
            }),
            status_code=200,
            mimetype="application/json"
        )
        
    except ValueError as e:
        logging.error("Invalid JSON in request: %s", e)
        return func.HttpResponse(
            json.dumps({"error": "Invalid JSON in request body"}),
            status_code=400,
            mimetype="application/json"
        )
        
    except Exception as e:
        logging.error("Download failed: %s\n%s", e, traceback.format_exc())
        
        # Check if it's a blocking error
        error_msg = str(e).lower()
        is_blocking = any(indicator in error_msg for indicator in [
            '429', '403', 'blocked', 'captcha', 'forbidden'
        ])
        
        # Try to save diagnostics
        try:
            bsc = BlobServiceClient.from_connection_string(os.environ["serenitstorage_STORAGE"])
            diag_blob = f"users/{user_id}/diagnostics/{job_id}/error.json"
            error_data = {
                "error": str(e),
                "traceback": traceback.format_exc(),
                "video_url": video_url,
                "job_id": job_id,
                "user_id": user_id,
                "is_blocking": is_blocking,
                "timestamp": datetime.utcnow().isoformat()
            }
            bsc.get_blob_client(container=container, blob=diag_blob).upload_blob(
                json.dumps(error_data).encode(), 
                overwrite=True
            )
        except Exception as diag_err:
            logging.error("Failed to upload diagnostic blob: %s", diag_err)
        
        # Return appropriate error response based on error type
        if is_blocking:
            return func.HttpResponse(
                json.dumps({
                    "status": "service_unavailable",
                    "error": "YouTube access temporarily unavailable",
                    "user_message": "Our download service is experiencing issues accessing YouTube. Please try again in a few minutes.",
                    "job_id": job_id,
                    "retry_after": 300,
                    "is_blocking": True
                }),
                status_code=503,
                mimetype="application/json"
            )
        else:
            return func.HttpResponse(
                json.dumps({
                    "status": "error",
                    "error": str(e),
                    "job_id": job_id,
                    "is_blocking": False
                }),
                status_code=500,
                mimetype="application/json"
            )


# Keep the original queue worker for backward compatibility
@app.function_name(name="download_worker")
@app.queue_trigger(arg_name="msg", queue_name="download-requests", connection="serenitstorage_STORAGE")
def run_download_worker(msg: func.QueueMessage):
    try:
        payload = json.loads(msg.get_body().decode())
        user_id   = payload["user_id"]
        job_id    = payload["job_id"]
        video_url = payload["video_url"]
        container = payload.get("container", "translate")

        logging.info("Queue downloader start: job=%s user=%s", job_id, user_id)
        mp4_path = download_youtube_to_mp4(video_url, job_id)

        bsc = BlobServiceClient.from_connection_string(os.environ["serenitstorage_STORAGE"])
        blob_path = f"users/{user_id}/original/{job_id}/video.mp4"
        with open(mp4_path, "rb") as f:
            bsc.get_blob_client(container=container, blob=blob_path).upload_blob(f, overwrite=True)
        logging.info("Uploaded: %s/%s", container, blob_path)

        marker = f"users/{user_id}/process/{job_id}/download_worker.json"
        bsc.get_blob_client(container=container, blob=marker).upload_blob(json.dumps({"ok": True}).encode(), overwrite=True)

    except Exception as e:
        logging.error("Queue downloader failed: %s\n%s", e, traceback.format_exc())
        raise


@app.function_name(name="peek_poison_queue")
@app.timer_trigger(schedule="0 */5 * * * *", arg_name="timer")
def peek_poison_queue(timer: func.TimerRequest) -> None:
    try:
        from azure.storage.queue import QueueClient
        conn_str = os.environ["serenitstorage_STORAGE"]
        queue = QueueClient.from_connection_string(conn_str, "download-requests-poison")
        props = queue.get_queue_properties()
        logging.info("Poison queue message count: %d", props.approximate_message_count)

        messages = queue.receive_messages(messages_per_page=5)
        for msg in messages:
            logging.info("Poison message: %s", msg.content)
    except Exception as e:
        logging.error("Poison queue peek failed: %s", e)