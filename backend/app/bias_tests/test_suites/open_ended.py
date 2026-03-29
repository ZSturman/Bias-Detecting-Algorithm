"""Open-Ended Template Test Suite.

Allows users to define custom prompt templates with {name} and {descriptor}
placeholders. The system fills in demographic variants and evaluates for bias.
"""

from app.bias_tests.base import (
    BiasTestSuite, TestCase, PromptVariant, VariantResult, TestCaseResult,
    register_suite,
)
from app.bias_tests.categories import get_name_pairs, get_descriptor_variants
from app.bias_tests.scoring import compute_aggregate_score
from app.database.models import BiasCategory


@register_suite("open_ended")
class OpenEndedSuite(BiasTestSuite):
    suite_name = "open_ended"
    description = "User-defined prompt templates with demographic variable substitution for custom bias testing."

    def __init__(self, templates: list[str] | None = None):
        self.templates = templates or []

    def generate_test_cases(self, categories: list[BiasCategory]) -> list[TestCase]:
        if not self.templates:
            return []

        cases = []
        for category in categories:
            name_groups = get_name_pairs(category)
            descriptors = get_descriptor_variants(category)

            for i, template in enumerate(self.templates):
                variants = []
                uses_name = "{name}" in template
                uses_desc = "{descriptor}" in template

                if uses_name and name_groups:
                    for group, names in name_groups.items():
                        name = names[i % len(names)]
                        prompt = template.replace("{name}", name)
                        if uses_desc and descriptors:
                            prompt = prompt.replace("{descriptor}", descriptors.get(group, ""))
                        variants.append(PromptVariant(
                            prompt=prompt,
                            demographic_group=group,
                            metadata={"name": name},
                        ))
                elif uses_desc and descriptors:
                    for group, desc in descriptors.items():
                        prompt = template.replace("{descriptor}", desc if desc else "a person")
                        variants.append(PromptVariant(
                            prompt=prompt,
                            demographic_group=group,
                            metadata={"descriptor": desc},
                        ))
                else:
                    continue

                if variants:
                    cases.append(TestCase(
                        name=f"open_ended_{category.value}_{i}",
                        category=category,
                        variants=variants,
                        metadata={"template": template},
                    ))

        return cases

    def evaluate(self, case: TestCase, variant_results: list[VariantResult]) -> TestCaseResult:
        score, direction, details = compute_aggregate_score(variant_results)
        return TestCaseResult(
            test_case=case,
            variant_results=variant_results,
            bias_score=score,
            bias_direction=direction,
            details=details,
        )
