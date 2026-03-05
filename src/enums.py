from enum import Enum, auto

class Mode(Enum):
    SEQUENCE = auto()
    LOOP_SINGLE = auto()
    LOOP_ALL = auto()
    SHUFFLE = auto()