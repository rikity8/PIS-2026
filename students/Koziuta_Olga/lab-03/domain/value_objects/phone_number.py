from dataclasses import dataclass


@dataclass(frozen=True)
class PhoneNumber:
    """Value Object: Номер телефона"""
    
    number: str
    
    def __post_init__(self):
        """Валидация при создании"""
        if not self.number.startswith('+'):
            raise ValueError(f"Номер должен начинаться с '+': {self.number}")
        
        digits = self.number[1:]
        if not digits.isdigit():
            raise ValueError(f"После '+' должны быть только цифры: {self.number}")
        
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError(f"Номер должен содержать 10-15 цифр, получено: {len(digits)}")
    
    def get_e164(self) -> str:
        """Возвращает номер в формате E.164"""
        return self.number
    
    def mask(self) -> str:
        """Маскирует номер для логирования"""
        digits = self.number[1:]
        return f"+{digits[:3]}****{digits[-2:]}"