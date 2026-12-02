from dataclasses import dataclass

from .models import RequestEvent, Resource


CACHE_DIAGNOSTIC_FIELDS = ("evictions", "oversized_requests", "average_utilization_ratio")


@dataclass
class CacheDiagnostics:
    capacity_bytes: int
    resources: dict[str, Resource]
    evictions: int = 0
    oversized_requests: int = 0
    occupied_byte_steps: int = 0
    steps: int = 0

    def record(self, event: RequestEvent) -> None:
        self.evictions += len(event.evicted)
        self.oversized_requests += self.resources[event.request.resource_id].size_bytes > self.capacity_bytes
        self.occupied_byte_steps += event.cache_used_bytes
        self.steps += 1

    def summary(self) -> dict[str, int | float]:
        byte_steps = self.capacity_bytes * self.steps
        return {
            "evictions": self.evictions,
            "oversized_requests": self.oversized_requests,
            "average_utilization_ratio": self.occupied_byte_steps / byte_steps if byte_steps else 0.0,
        }
