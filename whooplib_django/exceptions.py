class WhoopLibError(Exception):
    """Base exception for whooplib-django."""
    pass


class WhoopAPIError(WhoopLibError):
    """Raised when Whoop API returns an error."""
    pass


class TokenExpiredError(WhoopLibError):
    """Raised when access token is expired and refresh fails."""
    pass


class RateLimitError(WhoopLibError):
    """Raised when API rate limit is exceeded."""
    pass


class WhoopAuthenticationError(WhoopLibError):
    """Raised when authentication credentials are missing or invalid."""
    pass