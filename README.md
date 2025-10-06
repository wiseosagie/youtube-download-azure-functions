# YouTube Download Azure Functions

A serverless Azure Functions application for downloading YouTube videos with robust error handling, health monitoring, and multiple deployment options.

## Features

- **Health Check Endpoint**: Monitor YouTube access and service status
- **HTTP Download Endpoint**: Direct HTTP API for video downloads
- **Queue Worker**: Process downloads via Azure Storage Queue
- **Error Handling**: Detects and alerts on YouTube blocking
- **Comprehensive Testing**: Multiple testing approaches included
- **Monitoring**: Built-in poison queue monitoring

## Architecture

```
┌─────────────────┐    ┌──────────────────────┐    ┌─────────────────┐
│   HTTP Client   │───▶│  Azure Functions     │───▶│  Azure Storage  │
│                 │    │  - Health Check      │    │  - Blob Storage │
│                 │    │  - Download Endpoint │    │  - Queue        │
└─────────────────┘    │  - Queue Worker      │    └─────────────────┘
                       └──────────────────────┘
```

## Endpoints

### GET /api/health
Health check endpoint that verifies YouTube access is working.

**Response:**
```json
{
  "status": "healthy",
  "service": "youtube_download", 
  "timestamp": "2025-10-06T04:52:45.452204",
  "message": "YouTube access is working normally"
}
```

### POST /api/download
Download a YouTube video and store it in Azure Blob Storage.

**Request:**
```json
{
  "video_url": "https://youtube.com/watch?v=...",
  "user_id": "user123",
  "job_id": "job456",
  "container": "translate"
}
```

**Response:**
```json
{
  "status": "success",
  "blob_path": "users/user123/original/job456/video.mp4",
  "container": "translate",
  "job_id": "job456",
  "user_id": "user123"
}
```

## Setup

### Prerequisites
- Python 3.11 or 3.12
- Azure Functions Core Tools
- Azure Storage Account
- FFmpeg (for video conversion)

### Local Development

1. **Clone the repository:**
   ```bash
   git clone https://github.com/wiseosagie/youtube-download-azure-functions.git
   cd youtube-download-azure-functions
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # Linux/Mac
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   cp .env.example local.settings.json
   # Edit local.settings.json with your Azure Storage connection string
   ```

5. **Start local function host:**
   ```bash
   func host start
   ```

### Azure Deployment

1. **Create Function App:**
   ```bash
   az functionapp create \
     --resource-group your-resource-group \
     --consumption-plan-location eastus2 \
     --runtime python \
     --runtime-version 3.11 \
     --functions-version 4 \
     --name your-function-app-name \
     --storage-account your-storage-account
   ```

2. **Deploy:**
   ```bash
   func azure functionapp publish your-function-app-name
   ```

## Testing

### Local Testing
Run the comprehensive test suite:
```bash
python test_manual.py
```

Or use PowerShell:
```powershell
.\test_functions.ps1
```

### Manual Testing
- **Health Check**: `curl http://localhost:7071/api/health`
- **Download Test**: Use the test scripts to send requests
- **Queue Test**: Run `python test_queue.py` to test queue functionality

## Configuration

### Environment Variables
- `serenitstorage_STORAGE`: Azure Storage connection string
- `AZURE_STORAGE_ACCOUNT_NAME`: Storage account name (alternative)
- `AZURE_STORAGE_ACCOUNT_KEY`: Storage account key (alternative)

### Function App Settings
Configure these in your Azure Function App:
- `serenitstorage_STORAGE`: Your Azure Storage connection string
- `FUNCTIONS_WORKER_RUNTIME`: python
- `WEBSITES_ENABLE_APP_SERVICE_STORAGE`: false

## Error Handling

The application includes sophisticated error handling:

- **YouTube Blocking Detection**: Automatically detects 429, 403, and other blocking errors
- **Alerting System**: Stores alerts in blob storage for monitoring dashboards
- **Poison Queue Monitoring**: Monitors failed queue messages
- **Graceful Degradation**: Returns appropriate HTTP status codes

## Files Structure

```
├── function_app.py          # Main Azure Functions code
├── requirements.txt         # Python dependencies
├── host.json               # Azure Functions host configuration
├── test_manual.py          # Comprehensive testing suite
├── test_functions.ps1      # PowerShell testing script
├── test_queue.py           # Queue functionality tests
├── http_test_example.py    # HTTP endpoint examples
└── .env.example           # Environment variables template
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Create an issue in the GitHub repository
- Check the Azure Functions documentation
- Review the comprehensive test suite for usage examples