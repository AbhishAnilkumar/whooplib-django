# whooplib_django/__init__.py

from .client import WhoopClient
from .exceptions import (
    WhoopLibError,
    WhoopAPIError,
    TokenExpiredError,
    RateLimitError,
    WhoopAuthenticationError
)

__version__ = "0.1.0"


__all__ = [
    'WhoopClient',
    'WhoopLibError',
    'WhoopAPIError',
    'TokenExpiredError',
    'RateLimitError',
    'WhoopAuthenticationError',
]