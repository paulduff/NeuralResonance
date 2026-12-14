namespace NeuralResonanceEngine.Shared.Contracts;

// This is the existing somatic wire range. It is neither an injury threshold
// nor evidence that a contact model or an impact peak is accurate.
public static class PhysicalContactLimits
{
    public const float MaximumForceNewtons = 20_000f;

    public static bool MatchesPlantarLoad(float footNewtons, PhysicalFootPressureFrame? pressure)
    {
        if (pressure is null || !ValidForce(footNewtons) ||
            !ValidForce(pressure.HeelMedialLoadNewtons) || !ValidForce(pressure.HeelLateralLoadNewtons) ||
            !ValidForce(pressure.ForefootMedialLoadNewtons) || !ValidForce(pressure.ForefootLateralLoadNewtons))
            return false;
        double sum = (double)pressure.HeelMedialLoadNewtons + pressure.HeelLateralLoadNewtons +
                     pressure.ForefootMedialLoadNewtons + pressure.ForefootLateralLoadNewtons;
        // Unity divides a binary32 load over contact points then sums the shares.
        // Permit eight binary32 spacings at the original scale, never a load at zero.
        return footNewtons == 0 ? sum == 0 :
            sum > 0 && Math.Abs(sum - footNewtons) <= 8d * (MathF.BitIncrement(footNewtons) - footNewtons);
    }

    public static bool ValidForce(float value) => float.IsFinite(value) && value is >= 0 and <= MaximumForceNewtons;
}
