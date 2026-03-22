from typing import List
from pydantic import BaseModel

class Person(BaseModel):
    personal_code: str
    has_debt: bool
    credit_modifier: int

# In-memory "database" to support frontend API retrieval and decision engine lookups
MOCK_PERSONS = [
    Person(personal_code="49002010965", has_debt=True, credit_modifier=0),
    Person(personal_code="49002010976", has_debt=False, credit_modifier=100),
    Person(personal_code="49002010987", has_debt=False, credit_modifier=300),
    Person(personal_code="49002010998", has_debt=False, credit_modifier=1000),
]

_PERSON_DB = {p.personal_code: p for p in MOCK_PERSONS}

def get_all_persons() -> List[Person]:
    """Return all mock customers so the frontend can list them."""
    return MOCK_PERSONS

def get_person(personal_code: str) -> Person:
    """Retrieve a person strictly by their internal personal code."""
    if personal_code not in _PERSON_DB:
        raise ValueError(f"Unknown personal code: {personal_code!r}")
    return _PERSON_DB[personal_code]

def add_person(person: Person) -> None:
    """Add a person to the database primarily for testing edge cases."""
    _PERSON_DB[person.personal_code] = person

def remove_person(personal_code: str) -> None:
    """Remove a person from the database used for test cleanups."""
    _PERSON_DB.pop(personal_code, None)
