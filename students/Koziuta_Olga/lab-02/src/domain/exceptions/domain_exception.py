"""Base domain exception."""


class DomainException(Exception):
    """Базовое исключение для доменных ошибок."""
    
    def __init__(self, message: str, code: str = "DOMAIN_ERROR"):
        self.message = message
        self.code = code
        super().__init__(self.message)