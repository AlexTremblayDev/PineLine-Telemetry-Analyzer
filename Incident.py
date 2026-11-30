
class Incident:
    """
    Base class for telemetry incidents, storing their timing,
    lap position, and severity.
    """

    def __init__(self, startTime, lapDistPercent, lapNumber, endTime=None):
        """Initialize an incident with its timing and lap information."""
        self.startTime = startTime
        self.endTime = endTime
        self.severity = 0
        self.lapDistPercent = lapDistPercent
        self.lapNumber = lapNumber

    def toString(self):
        location = (
            f"Lap {self.lapNumber}, "
            f"{self.lapDistPercent * 100:.2f}%"
        )

        if isinstance(self, slideIncident):
            return f"Slide: {location}"

        elif isinstance(self, lateBrakeIncident):
            return f"Possible late braking: {location}"

        else:
            return f"Unclassified: {location}"


class slideIncident(Incident):
    """
    Represents a vehicle slide, storing its maximum slip angle,
    timing, lap position, and severity.
    """

    def __init__(self, maxSlipAngle, startTime, endTime, lapDistPercent, lapNumber):
        """Initialize a slide incident with its recorded telemetry values."""
        super().__init__(startTime, lapDistPercent, lapNumber, endTime)
        self.maxSlipAngle = maxSlipAngle
        self.severity = 0


class wheelLockIncident(Incident):
    """
    Represents a wheel lock incident, storing its timing
    and severity.
    """

    def __init__(self, startTime, endTime):
        """Initialize a wheel lock incident with its start and end times."""
        super().__init__(startTime, endTime)
        self.severity = 0

class lateBrakeIncident(Incident):
    # TODO: Add number of meters late variable to class
    def __init__(self, startTime, endTime, lapDistPercent, lapNumber):
        super().__init__(startTime, lapDistPercent, lapNumber, endTime)