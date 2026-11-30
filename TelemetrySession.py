import math
import numpy as np
from bisect import bisect_left
from Incident import Incident
from Incident import slideIncident
from Incident import lateBrakeIncident


class TelemetrySession:
    """
    Stores telemetry data from an iRacing session and provides methods
    for calculating vehicle dynamics, lap times, and detecting incidents.
    """

    def __init__(self):
        """Initialize lists for recorded and calculated telemetry data."""
        self.times = []
        self.laps = []
        self.throttles = []
        self.brakes = []
        self.steering = []
        self.rpms = []
        self.gears = []
        self.RRtempsCL = []
        self.RRtempsCM = []
        self.RRtempsCR = []
        self.velocityx = []
        self.velocityy = []
        self.velocityz = []
        self.velocity = []
        self.lateralAccelerations = []
        self.speeds = []
        self.slipAngles = []
        self.pitches = []
        self.rolls = []
        self.yaws = []
        self.yawRates = []
        self.lapDistCompleteds = []
        self.LapDeltaToOptimalLaps = []
        self.LapDeltaToOptimalLap_DDs = []
        self.LapDeltaToOptimalLap_OKs = []

    def getLapStartTimes(self):
        """
        Return the session times corresponding to the
        beginning of each lap.
        """
        currentLap = 0
        lapStartTimes = []

        for index, time in enumerate(self.times):
            if self.laps[index] > currentLap:
                lapStartTimes.append(time)
                currentLap = self.laps[index]

        return lapStartTimes

    def getLapTimes(self):
        """
        Calculate lap times using the difference between
        consecutive lap starts.
        """
        lapStartTimes = self.getLapStartTimes()
        lapTimes = []

        for i in range(len(lapStartTimes) - 1):
            lapTimes.append(
                lapStartTimes[i + 1] - lapStartTimes[i]
            )

        return lapTimes

    def getVelocity(self):
        """
        Calculate horizontal velocity magnitude from
        longitudinal and lateral velocities.
        """
        self.velocity.clear()

        for i in range(len(self.velocityx)):
            self.velocity.append(
                np.sqrt(
                    self.velocityx[i] ** 2
                    + self.velocityy[i] ** 2
                )
            )

    def getSlipAngles(self):
        """
        Calculate vehicle sideslip angles in degrees
        from longitudinal and lateral velocity components.
        """
        self.slipAngles.clear()

        for i in range(len(self.times)):
            self.slipAngles.append(
                math.degrees(
                    math.atan2(
                        self.velocityy[i],
                        self.velocityx[i]
                    )
                )
            )

    def getLateralAccelerationDisparities(self):
        """
        Calculate the absolute difference between measured
        and expected lateral acceleration.
        """
        lateralAccelerationDisparities = []

        for i in range(len(self.lateralAccelerations)):
            lateralAccelerationDisparities.append(
                abs(
                    self.lateralAccelerations[i]
                    - (self.velocityx[i] * self.yawRates[i])
                )
            )

        return lateralAccelerationDisparities

    def detectIncidents(self):
        """
        Detect potential incidents using changes in lap time
        delta and classify them using telemetry analysis.

        Incidents are not permitted to span lap boundaries.
        Incidents continuing through the end of the session
        are retained.
        """

        DELTA_RATE_THRESHOLD = 0.075

        incidents = []
        currentIncident = None

        for i, deltaRate in enumerate(
            self.LapDeltaToOptimalLap_DDs
        ):

            # Close an active incident at a lap boundary.
            if currentIncident is not None:
                if self.laps[i] != currentIncident.lapNumber:
                    currentIncident.endTime = self.times[i - 1]
                    incidents.append(currentIncident)
                    currentIncident = None

            # Close active incidents if the delta becomes invalid.
            if (
                not math.isfinite(deltaRate)
                or (
                    self.LapDeltaToOptimalLap_OKs is not None
                    and len(self.LapDeltaToOptimalLap_OKs) > 0
                    and not self.LapDeltaToOptimalLap_OKs[i]
                )
            ):

                if currentIncident is not None:
                    currentIncident.endTime = self.times[i - 1]
                    incidents.append(currentIncident)
                    currentIncident = None

                continue

            # Begin tracking a potential incident.
            if (
                deltaRate > DELTA_RATE_THRESHOLD
                and currentIncident is None
            ):

                currentIncident = Incident(
                    startTime=self.times[i],
                    lapDistPercent=self.lapDistCompleteds[i],
                    lapNumber=self.laps[i]
                )

            # End the incident when the delta rate recovers.
            elif (
                deltaRate <= DELTA_RATE_THRESHOLD
                and currentIncident is not None
            ):

                currentIncident.endTime = self.times[i]
                incidents.append(currentIncident)
                currentIncident = None

        # Retain an incident continuing through the final sample.
        if currentIncident is not None:
            currentIncident.endTime = self.times[-1]
            incidents.append(currentIncident)

        self.analyzeIncidents(incidents)

        return incidents

    def analyzeIncidents(self, incidentList):
        """
        Coordinate the classification of detected incidents.

        Modifies the provided incident list in place.
        Slide classifications take priority over potential
        late-braking classifications.
        """

        # Map timestamps to telemetry indices to avoid
        # repeatedly performing linear list searches.
        timeIndices = {
            time: index
            for index, time in enumerate(self.times)
        }

        self.analyzeSlideIncidents(
            incidentList,
            timeIndices
        )

        self.analyzeLateBrakeIncidents(
            incidentList,
            timeIndices
        )

    def hasSustainedCondition(
        self,
        startIndex,
        endIndex,
        condition,
        minDuration
    ):
        """
        Determine whether a telemetry condition remains true
        continuously for a specified duration in seconds.

        Both startIndex and endIndex are inclusive.
        """

        conditionStartTime = None

        for i in range(startIndex, endIndex + 1):

            if condition(i):

                if conditionStartTime is None:
                    conditionStartTime = self.times[i]

                conditionDuration = (
                    self.times[i] - conditionStartTime
                )

                if conditionDuration >= minDuration:
                    return True

            else:
                conditionStartTime = None

        return False

    def analyzeSlideIncidents(
        self,
        incidentList,
        timeIndices
    ):
        """
        Identify potential slides using lateral acceleration
        disparity, vehicle sideslip angle, speed, and duration.

        A slide may be identified through moderate sideslip
        combined with acceleration disparity, or through
        sustained high sideslip alone.

        All detection thresholds are provisional and require
        validation against recorded telemetry.
        """

        RESIDUAL_THRESHOLD = 1.0
        SLIP_ANGLE_THRESHOLD = 3.0
        HIGH_SLIP_ANGLE_THRESHOLD = 8.0
        MIN_SLIDE_DURATION = 0.2
        MIN_SPEED = 10.0

        for index, incident in enumerate(incidentList):

            startIndex = timeIndices[incident.startTime]
            endIndex = timeIndices[incident.endTime]

            startSlideTime = None

            for j in range(startIndex, endIndex + 1):

                # Compare measured lateral acceleration
                # with the velocity-based expectation.
                residual = abs(
                    self.lateralAccelerations[j]
                    - (
                        self.velocityx[j]
                        * self.yawRates[j]
                    )
                )

                # Sideslip angles are already stored in degrees.
                slipAngle = abs(self.slipAngles[j])

                # Ignore low-speed and reverse movements.
                sufficientSpeed = (
                    self.velocityx[j] >= MIN_SPEED
                )

                # Identify developing or sustained slides.
                possibleSlide = sufficientSpeed and (
                    (
                        residual >= RESIDUAL_THRESHOLD
                        and slipAngle >= SLIP_ANGLE_THRESHOLD
                    )
                    or slipAngle >= HIGH_SLIP_ANGLE_THRESHOLD
                )

                if possibleSlide:

                    # Begin tracking the slide duration.
                    if startSlideTime is None:
                        startSlideTime = self.times[j]

                    slideDuration = (
                        self.times[j] - startSlideTime
                    )

                    # Require a sustained slide before classification.
                    if slideDuration >= MIN_SLIDE_DURATION:

                        incidentList[index] = slideIncident(
                            maxSlipAngle=max(
                                abs(angle)
                                for angle in self.slipAngles[
                                    startIndex:endIndex + 1
                                ]
                            ),
                            startTime=incident.startTime,
                            endTime=incident.endTime,
                            lapDistPercent=incident.lapDistPercent,
                            lapNumber=incident.lapNumber
                        )

                        break

                else:
                    # Reset tracking if the condition is interrupted.
                    startSlideTime = None

    def analyzeLateBrakeIncidents(
        self,
        incidentList,
        timeIndices
    ):
        """
        Identify potential late-braking incidents by detecting
        sustained time gains under braking followed by sustained
        time losses during corner exit.

        Classification requires a net time loss through the
        analyzed section.

        Previously classified slides are preserved.

        Late-braking classifications remain provisional until
        braking points can be compared against a reference lap.
        """

        BRAKE_THRESHOLD = 0.05
        THROTTLE_THRESHOLD = 0.30

        DELTA_GAIN_THRESHOLD = -0.075
        DELTA_LOSS_THRESHOLD = 0.075

        MIN_GAIN_DURATION = 0.15
        MIN_LOSS_DURATION = 0.20
        MIN_TIME_LOSS = 0.075

        LOOKBACK_DURATION = 3.0

        for index, incident in enumerate(incidentList):

            # Preserve previously classified slides.
            if isinstance(incident, slideIncident):
                continue

            startIndex = timeIndices[incident.startTime]
            endIndex = timeIndices[incident.endTime]

            # Ignore incidents with insufficient telemetry.
            if endIndex <= startIndex:
                continue

            # Avoid comparing deltas across lap boundaries.
            if self.laps[startIndex] != self.laps[endIndex]:
                continue

            # Locate telemetry preceding the incident.
            lookbackIndex = bisect_left(
                self.times,
                incident.startTime - LOOKBACK_DURATION
            )

            # Prevent the lookback from entering a previous lap.
            while (
                lookbackIndex < startIndex
                and self.laps[lookbackIndex]
                != self.laps[startIndex]
            ):
                lookbackIndex += 1

            for i in range(lookbackIndex + 1, endIndex + 1):

                # Identify the point where the driver
                # releases the brakes.
                brakeReleased = (
                    self.brakes[i - 1] > BRAKE_THRESHOLD
                    and self.brakes[i] <= BRAKE_THRESHOLD
                )

                if not brakeReleased:
                    continue

                brakeReleaseIndex = i
                brakeStartIndex = i - 1

                # Trace backward to locate the beginning
                # of the braking event.
                while (
                    brakeStartIndex > lookbackIndex
                    and self.brakes[brakeStartIndex - 1]
                    > BRAKE_THRESHOLD
                ):
                    brakeStartIndex -= 1

                # Determine whether the driver gained time
                # continuously while braking.
                gainedTimeUnderBraking = (
                    self.hasSustainedCondition(
                        brakeStartIndex,
                        brakeReleaseIndex - 1,
                        lambda j: (
                            self.brakes[j] > BRAKE_THRESHOLD
                            and self.LapDeltaToOptimalLap_DDs[j]
                            <= DELTA_GAIN_THRESHOLD
                        ),
                        MIN_GAIN_DURATION
                    )
                )

                if not gainedTimeUnderBraking:
                    continue

                # Determine the end of the corner exit phase.
                exitEndIndex = endIndex

                # Prevent analysis from including a subsequent
                # braking event.
                for j in range(
                    brakeReleaseIndex,
                    endIndex + 1
                ):

                    if self.brakes[j] > BRAKE_THRESHOLD:
                        exitEndIndex = j - 1
                        break

                exitStartIndex = max(
                    brakeReleaseIndex,
                    startIndex
                )

                if exitStartIndex > exitEndIndex:
                    continue

                # Determine whether the driver consistently
                # loses time while applying throttle.
                lostTimeOnExit = self.hasSustainedCondition(
                    exitStartIndex,
                    exitEndIndex,
                    lambda j: (
                        self.throttles[j] >= THROTTLE_THRESHOLD
                        and self.LapDeltaToOptimalLap_DDs[j]
                        >= DELTA_LOSS_THRESHOLD
                    ),
                    MIN_LOSS_DURATION
                )

                if not lostTimeOnExit:
                    continue

                # Retrieve the accumulated time deltas.
                entryDelta = self.LapDeltaToOptimalLaps[
                    brakeStartIndex
                ]

                exitDelta = self.LapDeltaToOptimalLaps[
                    exitEndIndex
                ]

                # Ignore non-finite delta measurements.
                if not (
                    math.isfinite(entryDelta)
                    and math.isfinite(exitDelta)
                ):
                    continue

                # Calculate the net time lost from the
                # beginning of braking through corner exit.
                timeLoss = exitDelta - entryDelta

                # Require a meaningful net time loss.
                if timeLoss >= MIN_TIME_LOSS:

                    incidentList[index] = lateBrakeIncident(
                        startTime=incident.startTime,
                        endTime=incident.endTime,
                        lapDistPercent=incident.lapDistPercent,
                        lapNumber=incident.lapNumber
                    )

                    break