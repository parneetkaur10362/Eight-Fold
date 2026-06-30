from abc import ABC, abstractmethod
from typing import List
from src.models import Candidate

class BaseParser(ABC):
    def __init__(self, source_name: str, base_confidence: float):
        self.source_name = source_name
        self.base_confidence = base_confidence

    @abstractmethod
    def parse(self, file_path: str) -> List[Candidate]:
        """Parse file and return a list of Candidate objects with partial details."""
        pass
