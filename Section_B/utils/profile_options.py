"""Choices for the profile fields, shared by the profile cards and the "My profile" pop-up."""

OCCUPATIONS = ["Student", "Employed full-time", "Employed part-time", "Self-employed",
               "Looking for work", "Retired", "Other"]
GENDERS = ["Prefer not to say", "Female", "Male", "Non-binary", "Other"]
GOALS = ["Building general savings", "House or rent deposit", "Further education",
         "Travel or a big purchase", "Retirement", "Not sure yet"]


def index_of(options: list, value, default: int = 0) -> int:
    return options.index(value) if value in options else default
