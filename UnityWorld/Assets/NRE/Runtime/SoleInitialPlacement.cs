using System;

namespace Nre.UnityWorld
{
    // One initial translation. No orientation, velocity or force is selected here.
    public static class SoleInitialPlacement
    {
        public const double Clearance = 1e-6; // one micrometre above the flat floor
        public const double Tolerance = 5e-7;
        static bool Finite(double x) => !double.IsInfinity(x) && !double.IsNaN(x);

        public static double Offset(double floor, double left, double right, double lowestOther)
        {
            if (!Finite(floor) || !Finite(left) || !Finite(right) || !Finite(lowestOther))
                throw new ArgumentException("Invalid original surface height.");
            double low = Math.Min(left,right);
            if (lowestOther <= low || low < floor)
                throw new ArgumentException("Only an unpenetrated, feet-first start can be placed.");
            double gap = low-floor;
            if (!Finite(gap)) throw new ArgumentException("Invalid sole clearance.");
            return gap <= Clearance ? 0 : Clearance-gap;
        }

        public static void Verify(double floor, double left, double right, double lowestOther,
                                  double offset, double afterLeft, double afterRight, double afterOther)
        {
            if (offset != Offset(floor,left,right,lowestOther) ||
                !Finite(afterLeft) || !Finite(afterRight) || !Finite(afterOther) ||
                Math.Abs(afterLeft-left-offset)>Tolerance || Math.Abs(afterRight-right-offset)>Tolerance ||
                Math.Abs(afterOther-lowestOther-offset)>Tolerance ||
                Math.Min(afterLeft,afterRight)<floor || Math.Min(afterLeft,afterRight)-floor>Clearance+Tolerance ||
                afterOther<=Math.Min(afterLeft,afterRight))
                throw new InvalidOperationException("The complete body must translate once without penetration.");
        }
    }
}
