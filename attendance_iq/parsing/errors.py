"""Human-readable errors raised while reading an uploaded PDF.

Messages never contain file content, so they are safe to show and to log.
"""


class AttendanceIQError(Exception):
    """Base class. ``str(error)`` is always safe to show to the user."""


class FileTooLargeError(AttendanceIQError):
    pass


class NotAPDFError(AttendanceIQError):
    pass


class CorruptPDFError(AttendanceIQError):
    pass


class PasswordProtectedPDFError(AttendanceIQError):
    pass


class EmptyPDFError(AttendanceIQError):
    pass


class ScannedPDFError(AttendanceIQError):
    pass


class UnsupportedFormatError(AttendanceIQError):
    pass


class TooManyPagesError(AttendanceIQError):
    pass
