from enum import Enum


class SchedulingStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    INFEASIBLE = "INFEASIBLE"
    SEARCH_LIMIT_REACHED = "SEARCH_LIMIT_REACHED"
    INVALID_INPUT = "INVALID_INPUT"
    ERROR = "ERROR"


class SharingDecision(str, Enum):
    ALLOWED = "ALLOWED"
    DENIED = "DENIED"
    UNVERIFIABLE = "UNVERIFIABLE"


class AlgorithmName(str, Enum):
    FIRST_FIT = "FIRST_FIT"
    DSATUR = "DSATUR"
    SIMULATED_ANNEALING = "SIMULATED_ANNEALING"
