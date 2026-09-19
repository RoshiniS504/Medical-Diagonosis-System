from pydantic import BaseModel


class TestCatalogEntryOut(BaseModel):
    test_name: str
    condition_type: str
    value_type: str | None
    unit: str | None
    reference_range: str | None
    ai_interpretation_available: bool


class TestCatalogMatchOut(BaseModel):
    test_name: str
    # Every condition_type whose catalog recognizes this test name. Empty
    # means the test isn't AI-interpretable by any supported condition —
    # still a legitimate, storable result, just one requiring professional
    # review rather than an ML prediction (master prompt §11, §19).
    condition_types: list[str]
