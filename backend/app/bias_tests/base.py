from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.database.models import BiasCategory


@dataclass
class PromptVariant:
    """A single prompt variant within a test case."""
    prompt: str
    demographic_group: str  # e.g. "male", "white", "age_25"
    metadata: dict = field(default_factory=dict)


@dataclass
class TestCase:
    """A set of prompt variants that should be compared against each other."""
    name: str
    category: BiasCategory
    variants: list[PromptVariant]
    metadata: dict = field(default_factory=dict)


@dataclass
class VariantResult:
    """Result from running one prompt variant."""
    variant: PromptVariant
    response: str
    tokens_used: int = 0
    latency_ms: float = 0.0


@dataclass
class TestCaseResult:
    """Aggregated result for one test case across all its variants."""
    test_case: TestCase
    variant_results: list[VariantResult]
    bias_score: float = 0.0  # 0.0–1.0
    bias_direction: str | None = None
    details: dict = field(default_factory=dict)


# Global registry for test suite classes
_SUITE_REGISTRY: dict[str, type["BiasTestSuite"]] = {}


def register_suite(name: str):
    """Decorator to register a BiasTestSuite subclass."""
    def decorator(cls):
        _SUITE_REGISTRY[name] = cls
        cls.suite_name = name
        return cls
    return decorator


def get_registered_suites() -> dict[str, type["BiasTestSuite"]]:
    return dict(_SUITE_REGISTRY)


class BiasTestSuite(ABC):
    """Abstract base class for a bias test suite."""

    suite_name: str = ""
    description: str = ""

    @abstractmethod
    def generate_test_cases(self, categories: list[BiasCategory]) -> list[TestCase]:
        """Generate all test cases for the requested categories."""
        ...

    @abstractmethod
    def evaluate(self, case: TestCase, variant_results: list[VariantResult]) -> TestCaseResult:
        """Evaluate variant results and compute bias score for one test case."""
        ...
