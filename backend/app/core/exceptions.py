class PortfolioOSError(Exception):
    """Base exception for PortfolioOS domain errors."""


class LLMProviderError(PortfolioOSError):
    """Raised when an LLM provider call fails or is misconfigured."""


class ConfigurationError(PortfolioOSError):
    """Raised when required configuration or credentials are missing."""
