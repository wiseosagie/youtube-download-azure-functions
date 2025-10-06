# PowerShell Testing Script for Azure Functions
# Usage: .\test_functions.ps1

# Colors for output
function Write-Success { param($msg); Write-Host "✅ $msg" -ForegroundColor Green }
function Write-Error { param($msg); Write-Host "❌ $msg" -ForegroundColor Red }
function Write-Info { param($msg); Write-Host "ℹ️  $msg" -ForegroundColor Blue }
function Write-Warning { param($msg); Write-Host "⚠️  $msg" -ForegroundColor Yellow }

function Test-LocalHealth {
    Write-Host "`n==== Testing Local Health Endpoint ====" -ForegroundColor Cyan
    
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:7072/api/health" -Method GET
        Write-Success "Health endpoint working!"
        Write-Host ($response | ConvertTo-Json -Depth 3)
        return $true
    }
    catch {
        Write-Error "Health check failed: $($_.Exception.Message)"
        Write-Info "Make sure to run: func host start --port 7072"
        return $false
    }
}

function Test-LocalDownload {
    Write-Host "`n==== Testing Local Download Endpoint ====" -ForegroundColor Cyan
    
    $testPayload = @{
        video_url = "https://www.youtube.com/watch?v=dv13gl0a-FA"
        user_id = "test_user_123"  
        job_id = "ps_test_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        container = "translate"
    } | ConvertTo-Json
    
    try {
        Write-Info "Testing download with job_id: ps_test_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        $response = Invoke-RestMethod -Uri "http://localhost:7072/api/download" -Method POST -Body $testPayload -ContentType "application/json"
        Write-Success "Download request succeeded!"
        Write-Host ($response | ConvertTo-Json -Depth 3)
        return $true
    }
    catch {
        Write-Error "Download failed: $($_.Exception.Message)"
        return $false
    }
}

function Test-AzureHealth {
    param($FunctionUrl)
    
    Write-Host "`n==== Testing Azure Health Endpoint ====" -ForegroundColor Cyan
    
    try {
        $response = Invoke-RestMethod -Uri "$FunctionUrl/api/health" -Method GET
        Write-Success "Azure health endpoint working!"
        Write-Host ($response | ConvertTo-Json -Depth 3)
        return $true
    }
    catch {
        Write-Error "Azure health check failed: $($_.Exception.Message)"
        return $false
    }
}

function Test-AzureDownload {
    param($FunctionUrl, $FunctionKey = $null)
    
    Write-Host "`n==== Testing Azure Download Endpoint ====" -ForegroundColor Cyan
    
    $testPayload = @{
        video_url = "https://www.youtube.com/watch?v=dv13gl0a-FA"
        user_id = "azure_ps_user"
        job_id = "azure_ps_test_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        container = "translate"
    } | ConvertTo-Json
    
    $headers = @{ "Content-Type" = "application/json" }
    if ($FunctionKey) {
        $headers["x-functions-key"] = $FunctionKey
    }
    
    try {
        Write-Info "Testing Azure download..."
        $response = Invoke-RestMethod -Uri "$FunctionUrl/api/download" -Method POST -Body $testPayload -Headers $headers
        Write-Success "Azure download request succeeded!"
        Write-Host ($response | ConvertTo-Json -Depth 3)
        return $true
    }
    catch {
        Write-Error "Azure download failed: $($_.Exception.Message)"
        return $false
    }
}

# Main script
Write-Host "🧪 Azure Functions PowerShell Testing Suite" -ForegroundColor Magenta
Write-Host "============================================" -ForegroundColor Magenta

# Interactive menu
do {
    Write-Host "`nChoose a test:" -ForegroundColor Yellow
    Write-Host "1. Test local health endpoint"
    Write-Host "2. Test local download endpoint"  
    Write-Host "3. Test Azure health endpoint"
    Write-Host "4. Test Azure download endpoint"
    Write-Host "5. Run all local tests"
    Write-Host "6. Exit"
    
    $choice = Read-Host "`nEnter choice (1-6)"
    
    switch ($choice) {
        "1" { 
            Test-LocalHealth 
        }
        "2" { 
            Test-LocalDownload 
        }
        "3" { 
            $url = Read-Host "Enter Azure function URL (e.g., https://your-function.azurewebsites.net)"
            if ($url) { Test-AzureHealth -FunctionUrl $url }
        }
        "4" { 
            $url = Read-Host "Enter Azure function URL"
            $key = Read-Host "Enter function key (optional, press Enter to skip)"
            if ($url) { Test-AzureDownload -FunctionUrl $url -FunctionKey $key }
        }
        "5" {
            Write-Host "`n==== Running All Local Tests ====" -ForegroundColor Cyan
            $healthResult = Test-LocalHealth
            if ($healthResult) {
                Test-LocalDownload
            } else {
                Write-Warning "Skipping download test - health check failed"
            }
        }
        "6" { 
            Write-Host "Goodbye! 👋" -ForegroundColor Green
            break 
        }
        default { 
            Write-Warning "Invalid choice, please try again." 
        }
    }
} while ($choice -ne "6")