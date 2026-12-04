#nullable enable
using System;

namespace Nre.UnityWorld
{
    // A frozen diagnostic schedule, not a live physics-rate selector. Binary
    // subdivisions retain the original float interval and every force switch.
    internal sealed class RoutedMuscleStepSchedule
    {
        internal const float OriginalStepSeconds=.005f;
        internal readonly int Substeps;
        internal readonly bool RecordsKinematics;
        internal float StepSeconds=>OriginalStepSeconds/Substeps;
        internal int PassiveSteps=>Substeps;
        internal int LoadedSteps=>7*Substeps;
        internal int TotalSteps=>8*Substeps;
        internal RoutedMuscleStepSchedule(string? selection)
        {
            RecordsKinematics=selection!=null;
            switch(selection)
            {
                case null:case "1":Substeps=1;break;
                case "2":Substeps=2;break;
                case "4":Substeps=4;break;
                case "8":Substeps=8;break;
                case "16":Substeps=16;break;
                default:throw new ArgumentException("Routed refinement explicitly supports only 1, 2, 4, 8 or 16 substeps.");
            }
        }
        internal int PulseInterval(int loadedStep)
        {
            if(loadedStep<0||loadedStep>=LoadedSteps)throw new ArgumentOutOfRangeException(nameof(loadedStep));
            return loadedStep/Substeps;
        }
        internal double ElapsedSeconds(long completedSteps)
        {
            if(completedSteps<0||completedSteps>TotalSteps)throw new ArgumentOutOfRangeException(nameof(completedSteps));
            return completedSteps*(double)StepSeconds;
        }
    }
}
