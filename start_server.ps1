# NBP MCP Server - Start Script

Write-Host "Starting NBP MCP Server..." -ForegroundColor Green

# Check if Docker is running
try {
    docker info | Out-Null
    Write-Host "Docker is running." -ForegroundColor Green
} catch {
    Write-Host "Docker is not running. Please start Docker and try again." -ForegroundColor Red
    exit 1
}

# Build and start the service
Write-Host "Building and starting the NBP MCP server..." -ForegroundColor Yellow
docker-compose up -d --build

# Wait a moment for the service to start
Start-Sleep -Seconds 5

# Check if the service is running
$containerStatus = docker-compose ps -q nbp-mcp-server
if ($containerStatus) {
    Write-Host "NBP MCP Server started successfully!" -ForegroundColor Green
    Write-Host "Service is available at: http://localhost:8000" -ForegroundColor Cyan
    Write-Host "Health check: http://localhost:8000/health" -ForegroundColor Cyan
    
    # Show logs
    Write-Host "`nShowing recent logs (press Ctrl+C to stop):" -ForegroundColor Yellow
    docker-compose logs -f
} else {
    Write-Host "Failed to start NBP MCP Server. Check the logs:" -ForegroundColor Red
    docker-compose logs
}