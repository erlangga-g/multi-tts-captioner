from abc import ABC, abstractmethod

import numpy as np


class TTSProvider(ABC):
    @abstractmethod
    def generate_speech(self, text: str, **kwargs) -> tuple[np.ndarray, int]:
        """Menghasilkan sampel audio dan sampel rate"""
