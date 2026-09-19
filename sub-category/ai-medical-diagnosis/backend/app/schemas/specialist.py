from pydantic import BaseModel


class SuggestedSpecialtyOut(BaseModel):
    specialty: str
    # Matches `specialties.slug` (M1) so this response can be turned
    # directly into a doctor-directory filter.
    slug: str
