"""Domain entity: Master (Мастер салона)."""

from typing import List, Optional


class Master:
    """
    Доменная сущность: Мастер.
    """
    
    def __init__(
        self,
        master_id: str,
        name: str,
        specialty: str,
        rating: float = 0.0,
        phone: Optional[str] = None
    ):
        self.id = master_id
        self.name = name
        self.specialty = specialty
        self.rating = rating
        self.phone = phone
        self.service_ids: List[str] = []
    
    def add_service(self, service_id: str) -> None:
        """Добавляет услугу мастеру."""
        if service_id not in self.service_ids:
            self.service_ids.append(service_id)
    
    def can_perform(self, service_id: str) -> bool:
        """Проверяет, может ли мастер выполнить услугу."""
        return service_id in self.service_ids
    
    def update_rating(self, new_rating: float) -> None:
        """Обновляет рейтинг мастера."""
        if 0 <= new_rating <= 5:
            self.rating = new_rating