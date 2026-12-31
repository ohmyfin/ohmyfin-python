"""
Ohmyfin Python SDK

Official SDK for Ohmyfin API - sanctions screening, payment checks and tracking.

Get your API key at https://ohmyfin.ai/profile/api

Example:
    >>> from ohmyfin import Ohmyfin
    >>> client = Ohmyfin(api_key='your-api-key')
    >>> result = client.screen('Example Trading FZE')
    >>> print(result['recommended_action'], result['report_id'])
"""

from .client import Ohmyfin, OhmyfinError

__version__ = "1.1.0"
__all__ = ["Ohmyfin", "OhmyfinError"]
