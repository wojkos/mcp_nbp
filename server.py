"""
MCP NBP Server - National Bank of Poland API Integration

This MCP server provides access to NBP (Polish National Bank) API for:
- Current and historical foreign exchange rates (tables A, B, C)
- Gold prices
- Currency rate queries for specific dates and ranges

API Documentation: https://api.nbp.pl/
"""

import asyncio
import logging
from datetime import datetime, date
from typing import Optional, List, Dict, Any, Literal
from enum import Enum

import httpx
from fastmcp import FastMCP
from pydantic import BaseModel, Field, field_validator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP(name="nbp-server", version="1.0.0")

# NBP API Base URL
NBP_BASE_URL = "https://api.nbp.pl/api"


class TableType(str, Enum):
    """Exchange rate table types"""
    A = "a"  # Average exchange rates
    B = "b"  # Average exchange rates (less frequently used currencies)
    C = "c"  # Buy and sell exchange rates


class ResponseFormat(str, Enum):
    """API response format"""
    JSON = "json"
    XML = "xml"


class ExchangeRateRequest(BaseModel):
    """Model for exchange rate requests"""
    table: TableType = Field(description="Exchange rate table type (A, B, or C)")
    currency_code: Optional[str] = Field(None, description="Three-letter currency code (ISO 4217)")
    date: Optional[str] = Field(None, description="Specific date (YYYY-MM-DD)")
    start_date: Optional[str] = Field(None, description="Start date for range query (YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="End date for range query (YYYY-MM-DD)")
    top_count: Optional[int] = Field(None, description="Number of latest records to retrieve (max 255)")
    format: ResponseFormat = Field(ResponseFormat.JSON, description="Response format")

    @field_validator('currency_code')
    @classmethod
    def validate_currency_code(cls, v):
        if v and len(v) != 3:
            raise ValueError('Currency code must be 3 characters long')
        return v.upper() if v else v

    @field_validator('date', 'start_date', 'end_date')
    @classmethod
    def validate_date_format(cls, v):
        if v:
            try:
                datetime.strptime(v, '%Y-%m-%d')
            except ValueError:
                raise ValueError('Date must be in YYYY-MM-DD format')
        return v


class GoldPriceRequest(BaseModel):
    """Model for gold price requests"""
    date: Optional[str] = Field(None, description="Specific date (YYYY-MM-DD)")
    start_date: Optional[str] = Field(None, description="Start date for range query (YYYY-MM-DD)")
    end_date: Optional[str] = Field(None, description="End date for range query (YYYY-MM-DD)")
    top_count: Optional[int] = Field(None, description="Number of latest records to retrieve (max 255)")
    format: ResponseFormat = Field(ResponseFormat.JSON, description="Response format")

    @field_validator('date', 'start_date', 'end_date')
    @classmethod
    def validate_date_format(cls, v):
        if v:
            try:
                datetime.strptime(v, '%Y-%m-%d')
            except ValueError:
                raise ValueError('Date must be in YYYY-MM-DD format')
        return v


async def make_nbp_request(url: str, format: ResponseFormat = ResponseFormat.JSON) -> Dict[str, Any]:
    """Make HTTP request to NBP API"""
    headers = {}
    if format == ResponseFormat.JSON:
        headers["Accept"] = "application/json"
    else:
        headers["Accept"] = "application/xml"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            
            if format == ResponseFormat.JSON:
                return response.json()
            else:
                return {"xml_content": response.text}
                
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ValueError("No data found for the specified parameters")
            elif e.response.status_code == 400:
                raise ValueError("Invalid request parameters or date range too large (max 93 days)")
            else:
                raise ValueError(f"HTTP error {e.response.status_code}: {e.response.text}")
        except httpx.RequestError as e:
            raise ValueError(f"Request failed: {str(e)}")


def build_exchange_rate_url(request: ExchangeRateRequest) -> str:
    """Build URL for exchange rate requests"""
    base_url = f"{NBP_BASE_URL}/exchangerates"
    
    if request.currency_code:
        # Single currency queries
        url = f"{base_url}/rates/{request.table.value}/{request.currency_code.lower()}"
        
        if request.start_date and request.end_date:
            url += f"/{request.start_date}/{request.end_date}"
        elif request.date:
            url += f"/{request.date}"
        elif request.date == "today":
            url += "/today"
        elif request.top_count:
            url += f"/last/{request.top_count}"
        # If none specified, get current rate
    else:
        # Complete table queries
        url = f"{base_url}/tables/{request.table.value}"
        
        if request.start_date and request.end_date:
            url += f"/{request.start_date}/{request.end_date}"
        elif request.date:
            url += f"/{request.date}"
        elif request.date == "today":
            url += "/today"
        elif request.top_count:
            url += f"/last/{request.top_count}"
        # If none specified, get current table
    
    # Add format parameter
    if request.format == ResponseFormat.XML:
        url += "?format=xml"
    elif request.format == ResponseFormat.JSON:
        url += "?format=json"
    
    return url


def build_gold_price_url(request: GoldPriceRequest) -> str:
    """Build URL for gold price requests"""
    url = f"{NBP_BASE_URL}/cenyzlota"
    
    if request.start_date and request.end_date:
        url += f"/{request.start_date}/{request.end_date}"
    elif request.date:
        url += f"/{request.date}"
    elif request.date == "today":
        url += "/today"
    elif request.top_count:
        url += f"/last/{request.top_count}"
    # If none specified, get current gold price
    
    # Add format parameter
    if request.format == ResponseFormat.XML:
        url += "?format=xml"
    elif request.format == ResponseFormat.JSON:
        url += "?format=json"
    
    return url


@mcp.tool()
async def get_current_exchange_rates(
    table: Literal["a", "b", "c"] = "a",
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get current exchange rates table from NBP.
    
    Args:
        table: Exchange rate table type (a=average rates, b=average rates for less common currencies, c=buy/sell rates)
        format: Response format (json or xml)
    
    Returns:
        Current exchange rates table data
    """
    request = ExchangeRateRequest(table=TableType(table), format=ResponseFormat(format))
    url = build_exchange_rate_url(request)
    logger.info(f"Fetching current exchange rates from: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "url": url}


@mcp.tool()
async def get_currency_rate(
    currency_code: str,
    table: Literal["a", "b", "c"] = "a",
    date: Optional[str] = None,
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get exchange rate for a specific currency.
    
    Args:
        currency_code: Three-letter currency code (e.g., 'USD', 'EUR')
        table: Exchange rate table type
        date: Specific date in YYYY-MM-DD format (optional, defaults to current)
        format: Response format (json or xml)
    
    Returns:
        Exchange rate data for the specified currency
    """
    request = ExchangeRateRequest(
        table=TableType(table),
        currency_code=currency_code,
        date=date,
        format=ResponseFormat(format)
    )
    url = build_exchange_rate_url(request)
    logger.info(f"Fetching currency rate for {currency_code} from: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "currency": currency_code, "table": table}


@mcp.tool()
async def get_currency_rate_range(
    currency_code: str,
    start_date: str,
    end_date: str,
    table: Literal["a", "b", "c"] = "a",
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get exchange rates for a currency within a date range.
    
    Args:
        currency_code: Three-letter currency code (e.g., 'USD', 'EUR')
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        table: Exchange rate table type
        format: Response format (json or xml)
    
    Returns:
        Exchange rate data for the specified currency and date range
    """
    request = ExchangeRateRequest(
        table=TableType(table),
        currency_code=currency_code,
        start_date=start_date,
        end_date=end_date,
        format=ResponseFormat(format)
    )
    url = build_exchange_rate_url(request)
    logger.info(f"Fetching currency rates for {currency_code} from {start_date} to {end_date}: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "currency": currency_code, "period": f"{start_date} to {end_date}"}


@mcp.tool()
async def get_last_currency_rates(
    currency_code: str,
    count: int,
    table: Literal["a", "b", "c"] = "a",
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get last N exchange rates for a specific currency.
    
    Args:
        currency_code: Three-letter currency code (e.g., 'USD', 'EUR')
        count: Number of latest records to retrieve (max 255)
        table: Exchange rate table type
        format: Response format (json or xml)
    
    Returns:
        Last N exchange rates for the specified currency
    """
    if count > 255:
        raise ValueError("Count cannot exceed 255")
    
    request = ExchangeRateRequest(
        table=TableType(table),
        currency_code=currency_code,
        top_count=count,
        format=ResponseFormat(format)
    )
    url = build_exchange_rate_url(request)
    logger.info(f"Fetching last {count} rates for {currency_code} from: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "currency": currency_code, "count": count}


@mcp.tool()
async def get_current_gold_price(
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get current gold price from NBP.
    
    Args:
        format: Response format (json or xml)
    
    Returns:
        Current gold price data
    """
    request = GoldPriceRequest(format=ResponseFormat(format))
    url = build_gold_price_url(request)
    logger.info(f"Fetching current gold price from: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "type": "gold_price"}


@mcp.tool()
async def get_gold_price_for_date(
    date: str,
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get gold price for a specific date.
    
    Args:
        date: Date in YYYY-MM-DD format
        format: Response format (json or xml)
    
    Returns:
        Gold price data for the specified date
    """
    request = GoldPriceRequest(date=date, format=ResponseFormat(format))
    url = build_gold_price_url(request)
    logger.info(f"Fetching gold price for {date} from: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "date": date}


@mcp.tool()
async def get_gold_price_range(
    start_date: str,
    end_date: str,
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get gold prices within a date range.
    
    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        format: Response format (json or xml)
    
    Returns:
        Gold price data for the specified date range
    """
    request = GoldPriceRequest(start_date=start_date, end_date=end_date, format=ResponseFormat(format))
    url = build_gold_price_url(request)
    logger.info(f"Fetching gold prices from {start_date} to {end_date}: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "period": f"{start_date} to {end_date}"}


@mcp.tool()
async def get_last_gold_prices(
    count: int,
    format: Literal["json", "xml"] = "json"
) -> Dict[str, Any]:
    """
    Get last N gold price records.
    
    Args:
        count: Number of latest records to retrieve (max 255)
        format: Response format (json or xml)
    
    Returns:
        Last N gold price records
    """
    if count > 255:
        raise ValueError("Count cannot exceed 255")
    
    request = GoldPriceRequest(top_count=count, format=ResponseFormat(format))
    url = build_gold_price_url(request)
    logger.info(f"Fetching last {count} gold prices from: {url}")
    
    result = await make_nbp_request(url, request.format)
    return {"data": result, "source": "NBP API", "count": count}


@mcp.tool()
async def get_available_currencies(
    table: Literal["a", "b", "c"] = "a"
) -> Dict[str, Any]:
    """
    Get list of available currencies in a specific table.
    
    Args:
        table: Exchange rate table type (a, b, or c)
    
    Returns:
        List of available currencies with their codes and names
    """
    try:
        current_table = await get_current_exchange_rates(table=table)
        if isinstance(current_table, list) and len(current_table) > 0:
            rates = current_table[0].get('rates', [])
            currencies = []
            for rate in rates:
                currencies.append({
                    'code': rate.get('code'),
                    'currency': rate.get('currency'),
                    'country': rate.get('country', '')
                })
            return {
                'table': table.upper(),
                'currencies': currencies,
                'count': len(currencies)
            }
        else:
            return {'table': table.upper(), 'currencies': [], 'count': 0}
    except Exception as e:
        logger.error(f"Error fetching available currencies: {str(e)}")
        raise ValueError(f"Failed to fetch available currencies: {str(e)}")

# Add a simple health check tool
@mcp.tool()
async def health_check() -> Dict[str, Any]:
    """
    Check server health status.
    
    Returns:
        Server health information
    """
    return {"status": "healthy", "service": "nbp-mcp-server", "version": "1.0.0"}

if __name__ == "__main__":
    # Use FastMCP's built-in run method
    mcp.run(transport="sse", host="0.0.0.0", port=8000)