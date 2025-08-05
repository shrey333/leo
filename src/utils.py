"""Utility functions for Google Ads Agent."""

import re
from typing import Dict, List, Optional, Any
from google.ads.googleads.client import GoogleAdsClient


def format_currency(amount_micros: int, currency_code: str = "USD") -> str:
    """Format amount in micros to currency string."""
    amount = amount_micros / 1_000_000
    return f"${amount:.2f}" if currency_code == "USD" else f"{amount:.2f} {currency_code}"


def parse_currency(amount_str: str) -> int:
    """Parse currency string to amount in micros."""
    # Remove currency symbols and convert to float
    amount_clean = re.sub(r'[^\d.]', '', amount_str)
    amount = float(amount_clean)
    return int(amount * 1_000_000)


def format_resource_name(customer_id: str, resource_type: str, resource_id: str) -> str:
    """Format a Google Ads resource name."""
    return f"customers/{customer_id}/{resource_type}/{resource_id}"


def extract_id_from_resource_name(resource_name: str) -> str:
    """Extract the ID from a Google Ads resource name."""
    return resource_name.split("/")[-1]


def validate_customer_id(customer_id: str) -> bool:
    """Validate Google Ads customer ID format."""
    # Customer ID should be 10 digits
    return bool(re.match(r'^\d{10}$', customer_id.replace('-', '')))


def normalize_customer_id(customer_id: str) -> str:
    """Normalize customer ID by removing dashes."""
    return customer_id.replace('-', '')


def build_search_query(
    select_fields: List[str],
    from_table: str,
    where_conditions: Optional[List[str]] = None,
    order_by: Optional[str] = None,
    limit: Optional[int] = None
) -> str:
    """Build a GAQL (Google Ads Query Language) query."""
    
    query = f"SELECT {', '.join(select_fields)} FROM {from_table}"
    
    if where_conditions:
        query += f" WHERE {' AND '.join(where_conditions)}"
    
    if order_by:
        query += f" ORDER BY {order_by}"
    
    if limit:
        query += f" LIMIT {limit}"
    
    return query


def parse_error_message(error: Exception) -> str:
    """Parse Google Ads API error messages to extract useful information."""
    error_str = str(error)
    
    # Extract specific error details if it's a Google Ads API error
    if "GoogleAdsFailure" in error_str:
        # Try to extract the more specific error message
        import re
        match = re.search(r'message: "([^"]+)"', error_str)
        if match:
            return match.group(1)
    
    return error_str


def get_enum_value(ads_client: GoogleAdsClient, enum_type: str, value: str) -> Any:
    """Get an enum value from the Google Ads API."""
    try:
        enum_class = getattr(ads_client.enums, enum_type)
        return getattr(enum_class, value.upper())
    except AttributeError:
        raise ValueError(f"Invalid enum type {enum_type} or value {value}")


def format_performance_metrics(metrics: Dict[str, Any]) -> str:
    """Format performance metrics for display."""
    formatted_metrics = []
    
    if 'impressions' in metrics:
        formatted_metrics.append(f"Impressions: {metrics['impressions']:,}")
    
    if 'clicks' in metrics:
        formatted_metrics.append(f"Clicks: {metrics['clicks']:,}")
    
    if 'cost_micros' in metrics:
        cost = metrics['cost_micros'] / 1_000_000
        formatted_metrics.append(f"Cost: ${cost:.2f}")
    
    if 'clicks' in metrics and 'impressions' in metrics and metrics['impressions'] > 0:
        ctr = (metrics['clicks'] / metrics['impressions']) * 100
        formatted_metrics.append(f"CTR: {ctr:.2f}%")
    
    if 'cost_micros' in metrics and 'clicks' in metrics and metrics['clicks'] > 0:
        cpc = (metrics['cost_micros'] / 1_000_000) / metrics['clicks']
        formatted_metrics.append(f"CPC: ${cpc:.2f}")
    
    return " | ".join(formatted_metrics)


def validate_campaign_type(campaign_type: str) -> bool:
    """Validate if campaign type is supported."""
    valid_types = ["SEARCH", "DISPLAY", "SHOPPING", "VIDEO", "PERFORMANCE_MAX"]
    return campaign_type.upper() in valid_types


def validate_match_type(match_type: str) -> bool:
    """Validate if keyword match type is supported."""
    valid_types = ["EXACT", "PHRASE", "BROAD", "BROAD_MATCH_MODIFIER"]
    return match_type.upper() in valid_types


def create_ads_client_from_config(config_path: str) -> GoogleAdsClient:
    """Create a Google Ads client from configuration file."""
    return GoogleAdsClient.load_from_storage(config_path)


def safe_get_attribute(obj: Any, attribute_path: str, default: Any = None) -> Any:
    """Safely get nested attributes from an object."""
    try:
        current = obj
        for attr in attribute_path.split('.'):
            current = getattr(current, attr)
        return current
    except AttributeError:
        return default


def format_table_output(headers: List[str], rows: List[List[str]]) -> str:
    """Format data as a simple table for console output."""
    if not rows:
        return "No data to display."
    
    # Calculate column widths
    col_widths = [len(header) for header in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))
    
    # Create format string
    format_str = " | ".join(f"{{:<{width}}}" for width in col_widths)
    
    # Build output
    output = []
    output.append(format_str.format(*headers))
    output.append("-" * (sum(col_widths) + 3 * (len(headers) - 1)))
    
    for row in rows:
        output.append(format_str.format(*[str(cell) for cell in row]))
    
    return "\n".join(output)


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text to specified length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."
