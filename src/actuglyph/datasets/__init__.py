"""ProofPack dataset factory, verification, advanced suite, structural generalization, and organizer export."""

from actuglyph.datasets.advanced_suite import build_advanced_benchmark_suite
from actuglyph.datasets.factory import DEFAULT_TEMPLATES, MARGIN_SCHEDULE_MM, generate_dataset
from actuglyph.datasets.organizer_adapter import export_blind_human_audit, export_organizer_jsonl
from actuglyph.datasets.structural_generalization import build_structural_generalization_cohort
from actuglyph.datasets.verifier import DatasetVerificationReport, reproduce_dataset, verify_dataset

__all__ = [
    "DEFAULT_TEMPLATES",
    "DatasetVerificationReport",
    "MARGIN_SCHEDULE_MM",
    "build_advanced_benchmark_suite",
    "build_structural_generalization_cohort",
    "export_blind_human_audit",
    "export_organizer_jsonl",
    "generate_dataset",
    "reproduce_dataset",
    "verify_dataset",
]
