# MCP NBP Server

A Model Context Protocol (MCP) server for accessing the Polish National Bank (NBP) API. This server provides access to exchange rates and gold prices through NBP's public API.

## Features

- **Exchange Rates**: Access to current and historical foreign exchange rates
  - Table A: Average exchange rates for major currencies
  - Table B: Average exchange rates for less common currencies  
  - Table C: Buy and sell exchange rates
- **Gold Prices**: Current and historical gold prices from NBP
- **Flexible Queries**: Support for specific dates, date ranges, and latest N records
- **Multiple Formats**: JSON and XML response formats
- **Docker Deployment**: Ready-to-use Docker container

## Available Tools

### Exchange Rate Tools

1. **get_current_exchange_rates**: Get current exchange rates table
2. **get_currency_rate**: Get exchange rate for a specific currency
3. **get_currency_rate_range**: Get exchange rates for a currency within a date range
4. **get_last_currency_rates**: Get last N exchange rates for a currency
5. **get_available_currencies**: Get list of available currencies in a table

### Gold Price Tools

1. **get_current_gold_price**: Get current gold price
2. **get_gold_price_for_date**: Get gold price for a specific date
3. **get_gold_price_range**: Get gold prices within a date range
4. **get_last_gold_prices**: Get last N gold price records

## Quick Start with Docker

### Using Docker Compose (Recommended)

```bash
# Clone or navigate to the project directory
cd mcp_nbp

# Build and start the service
docker-compose up -d

# Check logs
docker-compose logs -f

# Stop the service
docker-compose down
```

### Using Docker directly

```bash
# Build the image
docker build -t nbp-mcp-server .

# Run the container
docker run -d -p 8000:8000 --name nbp-mcp-server nbp-mcp-server

# Check logs
docker logs -f nbp-mcp-server

# Stop the container
docker stop nbp-mcp-server
docker rm nbp-mcp-server
```

## Development Setup

### Prerequisites

- Python 3.10 or higher
- pip

### Installation

```bash
# Install dependencies
pip install -e .

# For development dependencies
pip install -e .[dev]
```

### Running locally

```bash
# Run the server
python server.py

# Or with uvicorn
uvicorn server:mcp --host 0.0.0.0 --port 8000 --reload
```

## Usage Examples

### Get Current USD Exchange Rate

```python
# Get current USD rate from table A (average rates)
await get_currency_rate("USD", table="a")
```

### Get EUR Rates for Date Range

```python
# Get EUR rates from 2024-01-01 to 2024-01-31
await get_currency_rate_range("EUR", "2024-01-01", "2024-01-31", table="a")
```

### Get Last 10 Gold Prices

```python
# Get last 10 gold price records
await get_last_gold_prices(10)
```

### Get Available Currencies

```python
# Get list of currencies available in table A
await get_available_currencies("a")
```

## API Endpoints

Once running, the MCP server will be available at:
- Health check: `http://localhost:8000/health`
- MCP endpoint: `http://localhost:8000` (for MCP client connections)

## NBP API Information

This server uses the official NBP (Polish National Bank) API:
- Base URL: `https://api.nbp.pl/api/`
- Documentation: Available in `api_nbp.txt`
- Data availability:
  - Exchange rates: From January 2, 2002
  - Gold prices: From January 2, 2013
- Rate limits: Max 93-day range per query, max 255 records per query

## Exchange Rate Tables

- **Table A**: Average exchange rates for major currencies (published daily)
- **Table B**: Average exchange rates for less common currencies (published weekly)
- **Table C**: Buy and sell exchange rates (published daily)

## Supported Currency Codes

The server supports all currency codes available in NBP API tables, including:
- USD, EUR, GBP, CHF, JPY (Table A - daily)
- AUD, CAD, HUF, NOK, SEK, DKK, CZK (Table A - daily)
- And many more in tables B and C

## Error Handling

The server handles various error conditions:
- Invalid currency codes
- Invalid date formats
- Date ranges exceeding 93 days
- Queries exceeding 255 records limit
- Network timeouts and API errors

## Docker Configuration

### Environment Variables

- `LOG_LEVEL`: Set logging level (default: INFO)

### Ports

- `8000`: MCP server HTTP port

### Health Checks

The container includes health checks that verify the server is responding correctly.

## Development

### Code Style

The project uses Black and isort for code formatting:

```bash
# Format code
black .
isort .

# Check formatting
black --check .
isort --check-only .
```

### Testing

```bash
# Run tests
pytest

# Run tests with coverage
pytest --cov=server
```

## License

This project is open source. Please refer to the LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Support

For issues related to:
- This MCP server: Open an issue in this repository
- NBP API: Check the official NBP API documentation
- MCP protocol: Check the MCP documentation