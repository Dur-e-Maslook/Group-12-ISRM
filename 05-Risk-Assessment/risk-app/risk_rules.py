"""The project's risk methodology: a 3x3 qualitative matrix.
Risk Score = Likelihood x Impact. 1-2 = Low, 3-4 = Medium, 6-9 = High."""


def calculate_score(likelihood, impact):
    return int(likelihood) * int(impact)


def level_of(score):
    if score <= 2:
        return "Low"
    if score <= 4:
        return "Medium"
    return "High"