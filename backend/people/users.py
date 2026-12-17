from typing import Literal

from pydantic import BaseModel


class Person(BaseModel):
    id: str
    name: str
    role: Literal["manager", "employee"]


MANAGER = Person(id="mgr-01", name="Morgan Patel", role="manager")
EMPLOYEES = tuple(
    Person(id=f"emp-{number:02}", name=name, role="employee")
    for number, name in enumerate(
        (
            "Avery Chen", "Jordan Rivera", "Casey Singh", "Taylor Brooks",
            "Riley Okafor", "Jamie Nguyen", "Sam Wilson", "Drew Kim",
            "Alex Turner", "Cameron Shah", "Blake Moreno", "Quinn Park",
            "Peyton Adams", "Rowan Das", "Reese Ito", "Dakota Bell",
            "Robin Lopez", "Hayden Ali", "Skylar Evans", "Emerson Yu",
        ),
        1,
    )
)
USERS = {person.id: person for person in (MANAGER, *EMPLOYEES)}
