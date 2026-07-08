"""
users/workout_cycle.py

Maps a user's SELECTED workout days (from onboarding, e.g. ['Monday',
'Wednesday', 'Sunday']) to a rotating split, based on the ORDER those
days fall in during the week — not their literal weekday name.

Example: if a user picked Monday, Wednesday, Sunday:
    Monday   (1st picked day of the week) -> Push
    Wednesday(2nd picked day of the week) -> Pull
    Sunday   (3rd picked day of the week) -> Legs & Core

This repeats identically every week. If someone eventually picks all
7 days, the full cycle naturally lines up as:
    Day1 Push | Day2 Pull | Day3 Legs&Core | Day4 Arms |
    Day5 Choice | Day6 Cardio | Day7 Rest
"""

WEEKDAY_ORDER = [
    'Monday', 'Tuesday', 'Wednesday', 'Thursday',
    'Friday', 'Saturday', 'Sunday',
]

# The rotation itself, in order.
CYCLE_SEQUENCE = ['push', 'pull', 'legs_core', 'arms', 'choice', 'cardio', 'rest']

# Which WorkoutProgram.workout_type values satisfy each slot.
SLOT_WORKOUT_TYPES = {
    'push': ['push'],
    'pull': ['pull'],
    'legs_core': ['legs', 'core'],
    'arms': ['arms'],
    'choice': ['choice'],
    'cardio': ['cardio'],
    'rest': ['rest'],
}

SLOT_LABELS = {
    'push': 'Push Day',
    'pull': 'Pull Day',
    'legs_core': 'Legs & Core Day',
    'arms': 'Arms Day',
    'choice': 'Choice Day',
    'cardio': 'Cardio Day',
    'rest': 'Rest Day',
}


def _sorted_picked_days(profile):
    """Return the user's picked workout days sorted Mon->Sun order."""
    if not profile or not getattr(profile, 'workout_days', None):
        return []
    picked = [d for d in profile.workout_days if d in WEEKDAY_ORDER]
    return sorted(picked, key=lambda d: WEEKDAY_ORDER.index(d))


def get_cycle_slot(profile, weekday_name):
    """
    Given a UserProfile and a weekday name (e.g. 'Monday'), return the
    cycle slot key ('push', 'pull', ...) for that day, or None if the
    user did not select that day as a workout day.
    """
    sorted_days = _sorted_picked_days(profile)
    if weekday_name not in sorted_days:
        return None

    idx = sorted_days.index(weekday_name)
    return CYCLE_SEQUENCE[idx % len(CYCLE_SEQUENCE)]


def get_workout_types_for_day(profile, weekday_name):
    """Return the list of WorkoutProgram.workout_type values to query
    for this weekday, or None if it's not a scheduled day."""
    slot = get_cycle_slot(profile, weekday_name)
    if slot is None:
        return None
    return SLOT_WORKOUT_TYPES[slot]


def get_label_for_day(profile, weekday_name):
    """Human-readable label for a weekday, e.g. 'Push Day' or
    'Not a Workout Day' if it's not one of their picked days."""
    slot = get_cycle_slot(profile, weekday_name)
    if slot is None:
        return 'Not a Workout Day'
    return SLOT_LABELS[slot]


def get_all_day_labels(profile):
    """Return a dict {'monday': 'Push Day', 'tuesday': 'Not a Workout Day', ...}
    for all 7 days — handy for showing labels on the weekly plan cards."""
    return {
        wd.lower(): get_label_for_day(profile, wd)
        for wd in WEEKDAY_ORDER
    }