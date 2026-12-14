namespace NRE.SimAvatar;

// Original Unity samples. The force on a collider is not tissue pressure.
public readonly record struct PlantarVector(double X, double Y, double Z)
{
    internal double Dot(PlantarVector v) => X*v.X + Y*v.Y + Z*v.Z;
    internal double Length => Math.Sqrt(Dot(this));
    internal PlantarVector Scale(double k) => new(X*k,Y*k,Z*k);
    internal PlantarVector Plus(PlantarVector v) => new(X+v.X,Y+v.Y,Z+v.Z);
    internal void Validate()
    {
        if (!double.IsFinite(Length)) throw new InvalidDataException("Nonfinite point geometry or impulse.");
    }
}

public sealed record PlantarPoint(PlantarVector Position, PlantarVector Normal, PlantarVector Impulse,
    PlantarVector Local, double Separation, bool OwnCollider, string Other);
public sealed record PlantarPair(bool Onset, PlantarVector Impulse, PlantarPoint[] Points);
public sealed record PlantarSole(string Site, PlantarPair[] Pairs);
public sealed record PlantarPointEndpoint(string SessionId, string StateHash, string ObservationsHash,
    long Sequence, long PhysicsStep, PlantarSole[] Feet);

public sealed record PlantarPairAudit(int Orientation, double VectorErrorNs, double VectorLimitNs,
    double ProjectedErrorNs, double TangentialNs, bool Consistent);
public sealed record PlantarFootLoad(string Site, IReadOnlyList<double> RegionNs, double SupportNs,
    double ExcludedNs, double NormalNewtons, double? CentreX, double? CentreZ,
    IReadOnlyList<PlantarPairAudit> Audits, bool Consistent);
public sealed record PlantarPointReading(long PhysicsStep, string ObservationsHash, IReadOnlyList<PlantarFootLoad> Feet);

public static class AvatarPlantarImpulse
{
    // This opt-in attachment is specific to the paused tendon bridge's hello,
    // prelude, bind, alternating step/inspect protocol. Inspections do not sample.
    public static PlantarPointReading Resolve(PlantarPointEndpoint sample, string sessionId,
        long step, string stateHash, string observationsHash, double stepMs)
        => ResolveAcknowledged(sample,sessionId,step,stateHash,observationsHash,stepMs,
            step<=0 ? 0 : checked(2*step-1));

    // The active host may inspect a stationary endpoint any number of times.
    // Only the command which advanced physics owns the point capture.
    internal static PlantarPointReading ResolveAcknowledged(PlantarPointEndpoint sample, string sessionId,
        long step, string stateHash, string observationsHash, double stepMs, long captureSequence)
    {
        if (sample is null || step < 0 || !(stepMs > 0) || !double.IsFinite(stepMs) ||
            !Guid.TryParseExact(sessionId, "N", out var session) || session == Guid.Empty ||
            sample.SessionId != sessionId || sample.PhysicsStep != step ||
            sample.Sequence != captureSequence || (step==0 ? captureSequence!=0 : captureSequence<step) ||
            !Hash(stateHash) || !Hash(observationsHash) ||
            sample.StateHash != stateHash || sample.ObservationsHash != observationsHash ||
            sample.Feet is not [{ Site:"left_foot", Pairs: not null }, { Site:"right_foot", Pairs: not null }] ||
            step == 0 && sample.Feet.Any(f => f.Pairs.Length != 0))
            throw new InvalidDataException("Unmatched plantar point endpoint.");
        return new(step,observationsHash,Array.AsReadOnly(new[]{
            Foot(sample.Feet[0],true,stepMs), Foot(sample.Feet[1],false,stepMs) }));
    }

    private static bool Hash(string s) => s is { Length:64 } && s.All(Uri.IsHexDigit);

    private static PlantarFootLoad Foot(PlantarSole foot, bool left, double stepMs)
    {
        // Heel medial, heel lateral, forefoot medial, forefoot lateral.
        var regions = new double[4];
        var audits = new List<PlantarPairAudit>();
        double support=0, excluded=0, x=0, z=0;
        foreach (var pair in foot.Pairs)
        {
            if (pair?.Points is not { Length: > 0 }) throw new InvalidDataException("Missing contact points.");
            pair.Impulse.Validate();
            PlantarVector sum=default, projected=default;
            double strongest=0, tangential=0, magnitude=0;
            foreach (var p in pair.Points)
            {
                if (p is not { OwnCollider:true } || string.IsNullOrWhiteSpace(p.Other) ||
                    !double.IsFinite(p.Separation)) throw new InvalidDataException("Foreign or invalid contact.");
                p.Impulse.Validate(); p.Normal.Validate(); p.Position.Validate(); p.Local.Validate();
                if (Math.Abs(p.Normal.Length-1)>2e-5) throw new InvalidDataException("Invalid normal.");
                var direction=p.Normal.Scale(1/p.Normal.Length);
                var component=p.Impulse.Dot(direction);
                if (Math.Abs(component)>Math.Abs(strongest)) strongest=component;
                sum=sum.Plus(p.Impulse);
                magnitude+=p.Impulse.Length;
                projected=projected.Plus(direction.Scale(component));
                tangential+=p.Impulse.Plus(direction.Scale(-component)).Length;
            }
            // The receiving actor may reverse the contact normal. Pick one
            // orientation per collision. Opposing impulses must remain visible.
            int sign=strongest<0 ? -1 : 1;
            double limit=1e-6+1e-5*Math.Max(pair.Impulse.Length,magnitude);
            double error=Math.Min(sum.Plus(pair.Impulse).Length,sum.Plus(pair.Impulse.Scale(-1)).Length);
            bool consistent=error<=limit;
            foreach (var p in pair.Points)
            {
                double component=sign*p.Impulse.Dot(p.Normal)/p.Normal.Length;
                if (component < -1e-8) consistent=false;
                if (p.Normal.Y<=.5) { excluded+=component; continue; }
                bool medial=left ? p.Local.X>=0 : p.Local.X<=0;
                regions[(p.Local.Z>=0 ? 2 : 0)+(medial ? 0 : 1)]+=component;
                support+=component;
                x+=component*p.Local.X; z+=component*p.Local.Z;
            }
            double normalError=Math.Min(projected.Plus(pair.Impulse).Length,projected.Plus(pair.Impulse.Scale(-1)).Length);
            audits.Add(new(sign,error,limit,normalError,tangential,consistent));
        }
        var force=support*1000/stepMs;
        if (!new[]{x,z,support,excluded,force}.All(double.IsFinite))
            throw new InvalidDataException("Invalid integrated load.");
        return new(foot.Site,Array.AsReadOnly(regions),support,excluded,force,
            support>0 ? x/support : null,support>0 ? z/support : null,audits.AsReadOnly(),audits.All(a=>a.Consistent));
    }
}
