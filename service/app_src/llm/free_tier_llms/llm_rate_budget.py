import time

class LLMRateBudget:
    def __init__(self, rate_per_minute_limit:int, rate_per_day_limit:int) -> None:
        self._rate_per_minute_limit:int = rate_per_minute_limit
        self._rate_per_day_limit:int = rate_per_day_limit
        self._rpm_counter:int = self._rate_per_minute_limit
        self._rpd_counter:int = self._rate_per_day_limit
        self._minute_window_start_time: float = time.time()
        self._day_window_start_time: float = time.time()


    def consume_capacity_if_available(self) -> bool:
        current_time:float = time.time()
        if current_time - self._minute_window_start_time > 60:
            self._minute_window_start_time = current_time
            self._rpm_counter = self._rate_per_minute_limit

        if current_time - self._day_window_start_time > 86400:
            self._day_window_start_time = current_time
            self._rpd_counter = self._rate_per_day_limit

        if self._rpm_counter > 0 and self._rpd_counter > 0:
            self._rpm_counter -= 1
            self._rpd_counter -= 1
            return True

        return False