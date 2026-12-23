"""Read numbers from requests, answering 400 (not 500) when they are not numbers."""
from rest_framework.exceptions import ValidationError

# Largest value of a PostgreSQL integer primary key (BigAutoField).
MAX_ID = 2 ** 63 - 1


def int_param(source, name, default=None, minimum=1, maximum=MAX_ID):
    """
    Return ``source[name]`` as an int within [minimum, maximum].

    ``source`` is ``request.GET`` or ``request.data``. A missing or empty value
    returns ``default``; anything else that is not a whole number in range
    raises a ValidationError naming the parameter.
    """
    raw = source.get(name) if hasattr(source, 'get') else None
    if raw is None or raw == '':
        return default
    try:
        if isinstance(raw, (bool, float)):
            raise ValueError
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError({name: ['A whole number is required.']})
    if not minimum <= value <= maximum:
        raise ValidationError({name: [f'Must be between {minimum} and {maximum}.']})
    return value


def days_param(request, default=30):
    """The ``?days=`` look-back window, capped at ten years."""
    return int_param(request.GET, 'days', default, minimum=0, maximum=3650)
