from enum import Enum


class EnvironmentConfigClass(str, Enum):
    ENV = "ENV"  # "local" (default) or "prod"