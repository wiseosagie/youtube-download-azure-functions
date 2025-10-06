#!/usr/bin/env python3
"""
Unit tests for the download_youtube_to_mp4 function.
Run these tests without needing a full Azure Functions environment.
"""
import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import sys

# Add the current directory to the path so we can import function_app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from function_app import download_youtube_to_mp4

class TestDownloadFunction(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_video_url = "https://www.youtube.com/watch?v=dv13gl0a-FA"  # Short test video
        self.test_job_id = "test_job_123"
    
    @patch('function_app.yt_dlp.YoutubeDL')
    @patch('function_app.shutil.which')
    @patch('function_app.subprocess.run')
    @patch('function_app.os.path.exists')
    @patch('function_app.shutil.move')
    def test_download_mp4_direct(self, mock_move, mock_exists, mock_subprocess, mock_which, mock_ytdl_class):
        """Test downloading a video that's already in MP4 format."""
        
        # Mock yt-dlp behavior
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl
        
        mock_info = {"id": "test123", "ext": "mp4"}
        mock_ytdl.extract_info.return_value = mock_info
        mock_ytdl.prepare_filename.return_value = "/tmp/test_job_123_test123.mp4"
        
        mock_exists.return_value = False  # Final MP4 doesn't exist yet
        
        # Run the function
        result = download_youtube_to_mp4(self.test_video_url, self.test_job_id)
        
        # Verify results
        self.assertTrue(result.endswith("test_job_123_video.mp4"))
        mock_ytdl.extract_info.assert_called_once_with(self.test_video_url, download=True)
        mock_move.assert_called_once()
    
    @patch('function_app.yt_dlp.YoutubeDL')
    @patch('function_app.shutil.which')
    @patch('function_app.subprocess.run')
    @patch('function_app.os.path.exists')
    @patch('function_app.os.remove')
    def test_download_with_ffmpeg_conversion(self, mock_remove, mock_exists, mock_subprocess, mock_which, mock_ytdl_class):
        """Test downloading a video that needs FFmpeg conversion."""
        
        # Mock yt-dlp behavior for non-MP4 format
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl
        
        mock_info = {"id": "test123", "ext": "webm"}
        mock_ytdl.extract_info.return_value = mock_info
        mock_ytdl.prepare_filename.return_value = "/tmp/test_job_123_test123.webm"
        
        mock_exists.return_value = False
        mock_which.return_value = "/usr/bin/ffmpeg"  # FFmpeg is available
        
        # Run the function
        result = download_youtube_to_mp4(self.test_video_url, self.test_job_id)
        
        # Verify results
        self.assertTrue(result.endswith("test_job_123_video.mp4"))
        mock_subprocess.assert_called_once()
        mock_remove.assert_called_once()  # Original file should be removed
    
    @patch('function_app.yt_dlp.YoutubeDL')
    @patch('function_app.shutil.which')
    def test_missing_ffmpeg_error(self, mock_which, mock_ytdl_class):
        """Test error handling when FFmpeg is not available."""
        
        # Mock yt-dlp returning non-MP4 format
        mock_ytdl = MagicMock()
        mock_ytdl_class.return_value.__enter__.return_value = mock_ytdl
        
        mock_info = {"id": "test123", "ext": "webm"}
        mock_ytdl.extract_info.return_value = mock_info
        mock_ytdl.prepare_filename.return_value = "/tmp/test_job_123_test123.webm"
        
        mock_which.return_value = None  # FFmpeg not found
        
        # Should raise RuntimeError
        with self.assertRaises(RuntimeError) as context:
            download_youtube_to_mp4(self.test_video_url, self.test_job_id)
        
        self.assertIn("ffmpeg not found", str(context.exception))

class TestRealDownload(unittest.TestCase):
    """
    Integration tests that actually download videos.
    Only run these if you want to test with real network calls.
    """
    
    @unittest.skip("Skip real download test by default - uncomment to run")
    def test_real_download(self):
        """Test actual video download - only run manually."""
        
        # Very short video for testing
        test_url = "https://www.youtube.com/watch?v=dv13gl0a-FA"  # ~11 seconds
        job_id = "integration_test"
        
        try:
            result = download_youtube_to_mp4(test_url, job_id)
            self.assertTrue(os.path.exists(result))
            self.assertTrue(result.endswith(".mp4"))
            
            # Clean up
            if os.path.exists(result):
                os.remove(result)
                
        except Exception as e:
            self.fail(f"Real download test failed: {e}")

if __name__ == "__main__":
    print("🧪 Running Azure Functions Unit Tests")
    print("====================================")
    
    # Run the tests
    unittest.main(verbosity=2)