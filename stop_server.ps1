# NBP MCP Server - Stop Script

Write-Host "Stopping NBP MCP Server..." -ForegroundColor Yellow

# Stop and remove containers
docker-compose down

Write-Host "NBP MCP Server stopped successfully!" -ForegroundColor Green

# Optional: Remove the image (uncomment if needed)
# Write-Host "Removing Docker image..." -ForegroundColor Yellow
# docker rmi nbp-mcp-server:latest