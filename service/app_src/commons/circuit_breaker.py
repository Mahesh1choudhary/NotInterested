from enum import Enum
import time


class CircuitState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(self, cooldown_period_seconds:int) -> None:
        self._current_circuit_state: CircuitState = CircuitState.CLOSED
        self._circuit_opened_at: float | None = None
        self._cooldown_period_seconds: int = cooldown_period_seconds

    def is_circuit_open(self) -> bool:
        if self._current_circuit_state == CircuitState.OPEN:
            current_time: float = time.time()
            if current_time - self._circuit_opened_at >= self._cooldown_period_seconds:
                self._current_circuit_state = CircuitState.HALF_OPEN
                return False
            else:
                return True

        return False


    def on_success(self):
        self._current_circuit_state = CircuitState.CLOSED
        self._circuit_opened_at = None

    def on_failure(self):
        self._current_circuit_state = CircuitState.OPEN
        self._circuit_opened_at = time.time()