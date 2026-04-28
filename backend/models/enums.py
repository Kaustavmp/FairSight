"""
FairSight — Enumerations for protected attributes, severity levels, and metric types.
"""
from enum import Enum


class ProtectedAttribute(str, Enum):
    GENDER = "gender"
    RACE = "race"
    AGE = "age"
    DISABILITY = "disability"


class Severity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlertType(str, Enum):
    DIRECT_DISCRIMINATION = "direct_discrimination"
    PROXY_VARIABLE = "proxy_variable"
    SAMPLE_SIZE = "sample_size"
    CALIBRATION = "calibration"


class RemediationType(str, Enum):
    REMOVE_PROXY = "remove_proxy"
    REWEIGHT_DATA = "reweight_data"
    ADJUST_THRESHOLD = "adjust_threshold"
    POST_PROCESS = "post_process"


class MetricStatus(str, Enum):
    PASSING = "passing"
    NEEDS_REVIEW = "needs_review"
    CRITICAL = "critical"
