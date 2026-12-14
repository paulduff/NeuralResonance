using NeuralResonanceEngine.Protocol;

namespace NRE.SimAvatar;

public enum PlantarSide { Left, Right }
public enum PlantarRegion { HeelMedial, HeelLateral, ForefootMedial, ForefootLateral }

// This address belongs to the foot, even when it crosses the pelvis midline.
public readonly record struct PlantarField(PlantarSide Side, PlantarRegion Region)
{
    public float ReadNewtons(AvatarPlantarReading reading)
    {
        var foot = Side switch
        {
            PlantarSide.Left => reading.Left,
            PlantarSide.Right => reading.Right,
            _ => throw new ArgumentOutOfRangeException(nameof(Side))
        };
        if (foot.SiteId != (Side == PlantarSide.Left ? "left_foot" : "right_foot"))
            throw new ArgumentException("Foot identity differs.");
        var p = foot.RegionalLoads;
        return Region switch
        {
            PlantarRegion.HeelMedial => p.HeelMedialLoadNewtons,
            PlantarRegion.HeelLateral => p.HeelLateralLoadNewtons,
            PlantarRegion.ForefootMedial => p.ForefootMedialLoadNewtons,
            PlantarRegion.ForefootLateral => p.ForefootLateralLoadNewtons,
            _ => throw new ArgumentOutOfRangeException(nameof(Region))
        };
    }
}

// Internal compressive stress held from the START of one sensory interval.
// No implicit conversion from link force, collider area or penetration.
public readonly record struct MerkelStressPa(double Eight, double Five, double Three, double One)
{
    public static MerkelStressPa Uniform(double pascals) => new(pascals, pascals, pascals, pascals);
    internal double At(int i) => i switch { 0 => Eight, 1 => Five, 2 => Three, 3 => One, _ => throw new ArgumentOutOfRangeException(nameof(i)) };
}

public readonly record struct MerkelHeminode(double StressPa, double FastPa, double SlowPa, double UltraSlowPa,
    double CurrentPicoampsPerComplex, double VoltageMv);
public sealed record MerkelFibreSpike(Guid EventId, Guid CellId, long Ordinal, long CompletedStep,
    double TimeMs, int InitiatingClusterSize);
public sealed record MerkelFibreReceipt(long StartingStep, double StartMs, double EndMs, MerkelStressPa Input,
    IReadOnlyList<MerkelHeminode> Heminodes, double RefractoryRemainingMs, MerkelFibreSpike? Spike);

// Gerling et al., PLoS Comput Biol 2018, doi:10.1371/journal.pcbi.1006264,
// Table 1 wildtype with USI, Eqs 1-4, single end organ. Mouse-derived model.
// Voltage is depolarisation above rest. Fast/slow histories are signed and
// only the total generator current (pA per complex) is rectified.
public sealed class AvatarMerkelFibre
{
    public const string Version = "gerling-2018-held-internal-stress-v1";
    private const double Fast = 1d/8, Slow = 1d/200, Ultra = 1d/1744.6;
    private const double ResistanceGOhm = 5, CapacitancePf = 30, ThresholdMv = 30, RefractoryMs = 1;
    private const double Leak = 1 / (ResistanceGOhm * CapacitancePf);
    private static readonly int[] Sizes = [8, 5, 3, 1];
    private readonly int _owner = Environment.CurrentManagedThreadId;
    private MerkelFibreReceipt? _last;
    public Guid SessionId { get; }
    public Guid CellId { get; }
    public PlantarField Field { get; }
    public double EpochMs { get; }
    public double StepMs { get; }
    public long CompletedSteps { get; private set; }
    public long EventCount { get; private set; }

    public AvatarMerkelFibre(Guid sessionId, Guid cellId, PlantarField field, double epochMs, double stepMs)
    {
        if (sessionId == Guid.Empty || cellId == Guid.Empty || !Enum.IsDefined(field.Side) || !Enum.IsDefined(field.Region) ||
            !double.IsFinite(epochMs) || epochMs < 0 || !double.IsNormal(stepMs) || stepMs <= 0 || stepMs > RefractoryMs ||
            !double.IsFinite(epochMs + stepMs) || epochMs + stepMs <= epochMs)
            throw new ArgumentException("Require an identified field, fresh epoch and a representable interval of at most 1 ms.");
        SessionId = sessionId;
        CellId = cellId;
        Field = field;
        EpochMs = epochMs;
        StepMs = stepMs;
    }

    public MerkelFibreReceipt Advance(long startingStep, MerkelStressPa stress)
    {
        if (Environment.CurrentManagedThreadId != _owner) throw new InvalidOperationException("Single sensory clock owner required.");
        if (_last is not null && startingStep == _last.StartingStep && stress == _last.Input) return _last;
        if (startingStep != CompletedSteps || startingStep >= 9_007_199_254_740_991)
            throw new ArgumentException("Only contiguous input or an exact retry is allowed.");
        double start = EpochMs + startingStep * StepMs, end = EpochMs + (startingStep + 1) * StepMs;
        if (!double.IsFinite(end) || end <= start) throw new InvalidOperationException("Fibre clock exhausted.");
        double refractory = _last?.RefractoryRemainingMs ?? 0;
        double earliest = double.PositiveInfinity;
        int winner = -1;
        var next = new MerkelHeminode[4];
        for (int i = 0; i < 4; i++)
        {
            double p = stress.At(i);
            if (!double.IsFinite(p) || p < 0) throw new ArgumentException("Require four finite compressive stresses in Pa.");
            var old = _last is null ? default : _last.Heminodes[i];
            double jump = p - old.StressPa;
            var kernel = new Generator(old.FastPa + jump, old.SlowPa + jump, old.UltraSlowPa + jump, p);
            var (v, time) = kernel.Integrate(Sizes[i], old.VoltageMv, refractory, StepMs);
            if (time < earliest) { earliest = time; winner = i; }
            next[i] = kernel.Endpoint(StepMs, v);
        }
        MerkelFibreSpike? spike = null;
        if (winner >= 0)
        {
            // The other trigger sites reset with the first. A tied crossing
            // yields one event in canonical cluster order. Generator history
            // keeps evolving throughout the shared absolute refractory period.
            for (int i = 0; i < 4; i++) next[i] = next[i] with { VoltageMv = 0 };
            refractory = RefractoryMs - (StepMs - earliest);
            long ordinal = checked(EventCount + 1);
            var id = StableNeuralIdentity.Create(Version, SessionId, CellId, Field.Side, Field.Region, ordinal);
            double time = start + earliest;
            if (!(time > start && time <= end)) throw new ArithmeticException("Unrepresentable crossing time.");
            spike = new(id, CellId, ordinal, startingStep + 1, time, Sizes[winner]);
        }
        else refractory = Math.Max(0, refractory - StepMs);
        _last = new(startingStep, start, end, stress, Array.AsReadOnly(next), refractory, spike);
        CompletedSteps++;
        if (spike is not null) EventCount++;
        return _last;
    }

    private readonly record struct Generator(double R, double S, double U, double Held)
    {
        private double A => .74*R;
        private double B => .24*.87*S;
        private double C => .07*U;
        private double D => .24*.13*Held;
        private double Raw(double t) => A*Math.Exp(-Fast*t) + B*Math.Exp(-Slow*t) + C*Math.Exp(-Ultra*t) + D;

        internal MerkelHeminode Endpoint(double dt, double v)
        {
            double current = Math.Max(0, Raw(dt));
            if (!double.IsFinite(current) || !double.IsFinite(v) || v < 0 || v > ThresholdMv ||
                !double.IsFinite(R) || !double.IsFinite(S) || !double.IsFinite(U))
                throw new ArithmeticException("Invalid Merkel current or membrane state.");
            return new(Held, R*Math.Exp(-Fast*dt), S*Math.Exp(-Slow*dt), U*Math.Exp(-Ultra*dt), current, v);
        }

        // Integrate an exponential forcing against the membrane leak.
        private static double Phi(double x) => Math.Abs(x) > .001 ? (Math.Exp(x)-1)/x :
            1+x*(.5+x*(1d/6+x*(1d/24+x*(1d/120+x/720))));
        private double Voltage(double v, int size, double t, double h)
        {
            double integral = h * (A*Math.Exp(-Fast*t)*Phi((Leak-Fast)*h) +
                B*Math.Exp(-Slow*t)*Phi((Leak-Slow)*h) + C*Math.Exp(-Ultra*t)*Phi((Leak-Ultra)*h) +
                D*Phi(Leak*h));
            // Called only on a nonnegative current segment.
            double result = Math.Exp(-Leak*h) * (v + size*(Math.Max(0, integral)/CapacitancePf));
            if (!double.IsFinite(result)) throw new ArithmeticException("Generator integration overflow.");
            return result;
        }

        // At most one current zero and one threshold-maintaining current
        // per monotone interval. Partition first so a short excursion above
        // threshold cannot hide between two subthreshold endpoints.
        internal (double Voltage, double Crossing) Integrate(int size, double v, double start, double end)
        {
            if (start >= end) return (0, double.PositiveInfinity);
            double sustain = ThresholdMv/(ResistanceGOhm*size);
            Span<double> extrema = stackalloc double[4];
            int n = Extrema(extrema, start, end);
            Span<double> cuts = stackalloc double[4];
            for (int k = 1; k < n; k++)
            {
                double a = extrema[k-1], b = extrema[k], left = Raw(a), right = Raw(b);
                if (!double.IsFinite(left) || !double.IsFinite(right)) throw new ArithmeticException("Generator overflow.");
                int count = 0;
                cuts[count++] = a;
                if (Straddles(left, right, 0)) cuts[count++] = Root(a, b, 0, false);
                if (Straddles(left, right, sustain)) cuts[count++] = Root(a, b, sustain, false);
                cuts[count++] = b;
                cuts[..count].Sort();
                for (int j = 1; j < count; j++)
                {
                    double t = cuts[j-1], h = cuts[j]-t;
                    if (h == 0) continue;
                    if (Raw(t+h*.5) <= 0) { v *= Math.Exp(-Leak*h); continue; }
                    double finish = Voltage(v, size, t, h);
                    if (finish >= ThresholdMv)
                    {
                        double lo = 0, hi = h;
                        for (int iteration = 0; iteration < 60; iteration++)
                        {
                            double m = (lo+hi)*.5;
                            if (Voltage(v, size, t, m) >= ThresholdMv) hi = m; else lo = m;
                        }
                        return (ThresholdMv, t+hi);
                    }
                    v = finish;
                }
            }
            return (v, double.PositiveInfinity);
        }

        // Divide -I'(t) by exp(-Ultra*t). The resulting constant plus
        // two exponentials has at most one turning point.
        private const double P = Fast-Ultra, Q = Slow-Ultra;
        private double Slope(double t) => Fast*A*Math.Exp(-P*t) + Slow*B*Math.Exp(-Q*t) + Ultra*C;
        private int Extrema(Span<double> points, double start, double end)
        {
            int count = 0;
            points[count++] = start;
            double split = end;
            if (Straddles(A, B, 0))
            {
                double candidate = Math.Log(-(Fast*P*A)/(Slow*Q*B))/(P-Q);
                if (candidate > start && candidate < end) split = candidate;
            }
            if (Straddles(Slope(start), Slope(split), 0)) points[count++] = Root(start, split, 0, true);
            if (split < end && Straddles(Slope(split), Slope(end), 0)) points[count++] = Root(split, end, 0, true);
            points[count++] = end;
            return count;
        }

        private static bool Straddles(double a, double b, double level) =>
            a < level && b > level || a > level && b < level;
        private double Root(double lo, double hi, double level, bool slope)
        {
            bool below = (slope ? Slope(lo) : Raw(lo)) < level;
            for (int i = 0; i < 60; i++)
            {
                double m = (lo+hi)*.5;
                if (((slope ? Slope(m) : Raw(m)) < level) == below) lo = m; else hi = m;
            }
            return hi;
        }
    }
}
