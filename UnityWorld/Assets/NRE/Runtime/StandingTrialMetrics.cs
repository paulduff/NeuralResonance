using System;

namespace Nre.UnityWorld
{
    public sealed class StandingObservation
    {
        public bool finite, authorizedMotor, legActuationApplied, legCommanded;
        public double legTorqueNewtonMeters;
        public long motorTick;
        public double uprightFraction, pelvisHeight, initialPelvisHeight;
        public double leftFootLoad, rightFootLoad, bodyWeight, otherSupportLoad;
        public double supportMargin, limitViolation, standDrive;
    }

    // Measurement only. This class cannot select an action or command the body.
    [Serializable]
    public sealed class StandingTrialMetrics
    {
        public const string Version = "standing-supported-motor-window-v1";
        public const double WindowSeconds = 10;
        public double simulationSeconds, standingSeconds, currentStandingSeconds, longestStandingSeconds;
        public double minimumLeftLoadShare = 1, maximumLeftLoadShare, leftDominantSeconds, rightDominantSeconds;
        public double maximumLimitViolation, maximumStandDrive;
        public long samples, authorizedSteps, stepsWithLegActuation, uniqueAuthorizedMotorTicks, fallingSamples;
        public double firstFallSeconds = -1, firstRecoverySeconds = -1;
        public long fallEvents, recoveries, stepsWithLegActuationAfterFall, authorizedMotorTicksAfterFall;
        public bool finite = true;
        long lastMotorTick = -1;
        long lastPostFallMotorTick = -1;
        // Times are relative to the start of the current uninterrupted
        // supported interval. Commands and torques act at a step's start.
        public double latestSupportedTickSeconds = -1, precedingSupportedTickSeconds = -1;
        public double latestLoadedCommandSeconds = -1;
        public long advancingTicksUnderSupport, stepsWithCommandAndLegTorque;
        bool previouslyFallen, recoveryPending, latestTickRequestedLeg;

        // Preserve the previous rule for comparison with historical reports.
        public bool LegacyStandingCriterionMet => finite && currentStandingSeconds >= WindowSeconds &&
            maximumLimitViolation < .05 && stepsWithLegActuation > 0 && uniqueAuthorizedMotorTicks >= 2;
        public bool StandingCriterionMet => NeuralStandingWindow && maximumLimitViolation < .05;
        public bool WeightTransferObserved => leftDominantSeconds >= .5 && rightDominantSeconds >= .5;
        public bool RecoveryObserved => finite && recoveries > 0;
        public bool RecoveryCriterionMet => RecoveryObserved && NeuralStandingWindow;
        public bool NeuralStandingWindow => finite && currentStandingSeconds >= WindowSeconds &&
            precedingSupportedTickSeconds >= currentStandingSeconds - WindowSeconds &&
            latestLoadedCommandSeconds >= currentStandingSeconds - WindowSeconds;

        void BreakSupport()
        {
            currentStandingSeconds = 0;
            latestTickRequestedLeg = false;
            latestSupportedTickSeconds = precedingSupportedTickSeconds = latestLoadedCommandSeconds = -1;
        }

        public void Observe(double seconds, StandingObservation sample)
        {
            if (seconds <= 0 || !Finite(seconds)) throw new ArgumentOutOfRangeException(nameof(seconds));
            samples++;
            simulationSeconds += seconds;
            finite &= sample.finite && Array.TrueForAll(new[] { sample.uprightFraction, sample.pelvisHeight,
                sample.initialPelvisHeight, sample.leftFootLoad, sample.rightFootLoad, sample.bodyWeight,
                sample.otherSupportLoad, sample.supportMargin, sample.limitViolation, sample.standDrive,
                sample.legTorqueNewtonMeters }, Finite) && sample.legTorqueNewtonMeters >= 0;
            if (!finite) { BreakSupport(); return; }
            bool advancing = sample.authorizedMotor && sample.motorTick > lastMotorTick;
            maximumLimitViolation = Math.Max(maximumLimitViolation, sample.limitViolation);
            if (sample.authorizedMotor)
            {
                authorizedSteps++;
                maximumStandDrive = Math.Max(maximumStandDrive, sample.standDrive);
                if (sample.legActuationApplied) stepsWithLegActuation++;
                if (advancing) { uniqueAuthorizedMotorTicks++; lastMotorTick = sample.motorTick; }
            }
            bool fallen = sample.uprightFraction < .3 || sample.pelvisHeight < sample.initialPelvisHeight * .4;
            if (fallen)
            {
                fallingSamples++;
                if (!previouslyFallen) { fallEvents++; recoveryPending = true; }
                if (firstFallSeconds < 0) firstFallSeconds = simulationSeconds;
            }
            previouslyFallen = fallen;
            if (firstFallSeconds >= 0 && sample.authorizedMotor)
            {
                if (sample.legActuationApplied) stepsWithLegActuationAfterFall++;
                if (sample.motorTick > lastPostFallMotorTick)
                { authorizedMotorTicksAfterFall++; lastPostFallMotorTick = sample.motorTick; }
            }
            double totalFootLoad = sample.leftFootLoad + sample.rightFootLoad;
            bool standing = sample.bodyWeight > 0 && sample.initialPelvisHeight > 0 &&
                sample.uprightFraction >= .85 && sample.pelvisHeight >= sample.initialPelvisHeight * .7 &&
                sample.leftFootLoad >= sample.bodyWeight * .1 && sample.rightFootLoad >= sample.bodyWeight * .1 &&
                totalFootLoad >= sample.bodyWeight * .7 && sample.otherSupportLoad <= sample.bodyWeight * .05 &&
                sample.supportMargin >= 0 && sample.limitViolation < .05;
            if (!standing)
            {
                BreakSupport();
                return;
            }
            if (advancing)
            {
                precedingSupportedTickSeconds = latestSupportedTickSeconds;
                latestSupportedTickSeconds = currentStandingSeconds;
                latestTickRequestedLeg = sample.legCommanded;
                advancingTicksUnderSupport++;
            }
            // A held command may develop torque after its first sample. Keep
            // its original tick time so repeated samples cannot renew it.
            if (sample.authorizedMotor && sample.motorTick == lastMotorTick &&
                latestSupportedTickSeconds >= 0 && latestTickRequestedLeg && sample.legCommanded &&
                sample.legActuationApplied && sample.legTorqueNewtonMeters > .00001f)
            {
                latestLoadedCommandSeconds = latestSupportedTickSeconds;
                stepsWithCommandAndLegTorque++;
            }
            standingSeconds += seconds;
            currentStandingSeconds += seconds;
            longestStandingSeconds = Math.Max(longestStandingSeconds, currentStandingSeconds);
            if (recoveryPending && NeuralStandingWindow)
            {
                recoveries++; recoveryPending = false;
                if (firstRecoverySeconds < 0) firstRecoverySeconds = simulationSeconds;
            }
            double share = sample.leftFootLoad / totalFootLoad;
            minimumLeftLoadShare = Math.Min(minimumLeftLoadShare, share);
            maximumLeftLoadShare = Math.Max(maximumLeftLoadShare, share);
            if (share >= .6) leftDominantSeconds += seconds;
            if (share <= .4) rightDominantSeconds += seconds;
        }

        static bool Finite(double value) => !double.IsNaN(value) && !double.IsInfinity(value);
    }
}
