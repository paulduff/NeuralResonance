using System.Text.Json;
using NeuralResonanceEngine.Shared.Contracts;

namespace NRE.SimAvatar;

// Isolated sensitivity model of the 110 x 250 mm box soles. A field stays
// anchored to the same foot as the contact pattern changes. Neither the
// sampling depths nor the ending positions are fitted to human skin.
internal sealed record PlantarStressGeometry(double DepthM, double InsetM)
{
    internal const double HalfWidthM=.055, HalfLengthM=.125, OffsetM=.001;

    internal void Validate()
    {
        if (!double.IsFinite(DepthM) || DepthM is < .0001 or > .04 ||
            !double.IsFinite(InsetM) || InsetM<=OffsetM || InsetM>=HalfWidthM-OffsetM)
            throw new ArgumentException("Sample below the surface with all four sites inside the named region.");
    }

    internal (double X, double Z) Site(PlantarField field, int trigger)
    {
        Validate();
        if (!Enum.IsDefined(field.Region) || !Enum.IsDefined(field.Side) || trigger is < 0 or > 3)
            throw new ArgumentOutOfRangeException(nameof(trigger));
        bool medial=field.Region is PlantarRegion.HeelMedial or PlantarRegion.ForefootMedial;
        bool heel=field.Region is PlantarRegion.HeelMedial or PlantarRegion.HeelLateral;
        int sx=(field.Side==PlantarSide.Left)==medial ? 1 : -1;
        int sz=heel ? -1 : 1;
        // The eight-complex site is nearest its corner on both sides.
        return (sx*(HalfWidthM-InsetM+(trigger%2==0 ? OffsetM : -OffsetM)),
                sz*(HalfLengthM-InsetM+(trigger<2 ? OffsetM : -OffsetM)));
    }

    // Boussinesq normal stress at positive depth beneath a point load.
    // SI units throughout. Compressive stress is positive. No artificial
    // area, saturation, receptor gain, pressure floor or neural threshold.
    internal double CompressionPa(double newtons, double dx, double dz)
    {
        Validate();
        if (!double.IsFinite(newtons) || newtons<0 || !double.IsFinite(dx) || !double.IsFinite(dz))
            throw new ArgumentException("Finite compression and in-plane coordinates required.");
        double r2=DepthM*DepthM+dx*dx+dz*dz;
        double c=DepthM/Math.Sqrt(r2);
        double value=(1.5/Math.PI)*newtons*c*c*c/r2;
        if (!double.IsFinite(value) || !double.IsFinite(r2)) throw new ArithmeticException("Invalid stress.");
        return value;
    }
}

internal sealed record PlantarFieldStress(PlantarField Field, MerkelStressPa Pascals);
internal sealed record PlantarStressReceipt(long Step, double AvailableAtMs, double UntilMs, string SourceDigest,
    IReadOnlyList<PlantarFieldStress> Fields);

// One physical publisher. The interval that produced a measured impulse
// has already elapsed. Use that measurement only on the following interval.
internal sealed class AvatarPlantarStressInput
{
    private readonly int _owner=Environment.CurrentManagedThreadId;
    private readonly PhysicalSampleClock _clock;
    private readonly PlantarStressGeometry _geometry;
    private PlantarStressReceipt? _last;

    internal AvatarPlantarStressInput(PhysicalSampleClock clock, PlantarStressGeometry geometry)
    {
        clock.Validate();
        geometry.Validate();
        if (clock.SourceId!="avatar_unity_body" || clock.InitialPhysicsStep!=0)
            throw new ArgumentException("Require the original Unity contact clock from placement.");
        _clock=clock;
        _geometry=geometry;
    }

    internal PlantarStressReceipt Publish(PlantarPointEndpoint sample, long step, string stateHash, string observationsHash)
        => PublishAcknowledged(sample,step,stateHash,observationsHash,step<=0 ? 0 : checked(2*step-1));

    internal PlantarStressReceipt PublishAcknowledged(PlantarPointEndpoint sample, long step, string stateHash,
        string observationsHash, long captureSequence)
    {
        if (_owner!=Environment.CurrentManagedThreadId) throw new InvalidOperationException("Wrong sensory owner.");
        var reading=AvatarPlantarImpulse.ResolveAcknowledged(sample,_clock.SessionId.ToString("N"),step,stateHash,
            observationsHash,_clock.PhysicsStepMs,captureSequence);
        var key=PhysicalSampleProtocol.Digest(JsonSerializer.Serialize(new { _clock.Fingerprint,Geometry=_geometry,Sample=sample }));
        if (_last?.Step==step)
        {
            if (_last.SourceDigest!=key) throw new InvalidDataException("Conflicting point observations.");
            return _last;
        }
        if (step!=(_last?.Step+1 ?? 0)) throw new InvalidDataException("Missing or out-of-order point observation.");
        var fields=new List<PlantarFieldStress>(8);
        for (int side=0;side<2;side++)
        {
            var foot=reading.Feet[side];
            if (!foot.Consistent) throw new InvalidDataException("Unreconciled point impulses.");
            var loads=new List<(double Force,double X,double Z)>();
            var pairs=sample.Feet[side].Pairs;
            for(int j=0;j<pairs.Length;j++)
            foreach(var point in pairs[j].Points)
            {
                // Only the horizontal floor was characterized for this
                // isolated experiment. Never substitute a wall or a link sum.
                if (point.Other!="Physical floor" || point.Normal.Y<=0 ||
                    Math.Abs(point.Normal.X)>1e-6 || Math.Abs(point.Normal.Z)>1e-6)
                    throw new InvalidDataException("Expected a horizontal floor.");
                double ns=foot.Audits[j].Orientation*point.Impulse.Dot(point.Normal)/point.Normal.Length;
                if (ns<0) throw new InvalidDataException("Tensile floor contact.");
                loads.Add((ns*1000/_clock.PhysicsStepMs,point.Local.X,point.Local.Z));
            }
            foreach (var region in Enum.GetValues<PlantarRegion>())
            {
                var field=new PlantarField((PlantarSide)side,region);
                double At(int site)
                {
                    var p=_geometry.Site(field,site);
                    double value=0;
                    foreach(var q in loads) value+=_geometry.CompressionPa(q.Force,q.X-p.X,q.Z-p.Z);
                    if (!double.IsFinite(value)) throw new ArithmeticException("Combined stress overflow.");
                    return value;
                }
                fields.Add(new(field,new(At(0),At(1),At(2),At(3))));
            }
        }
        return _last=new(step,_clock.AtStep(step).NeuralMs,_clock.AtStep(checked(step+1)).NeuralMs,
            key,fields.AsReadOnly());
    }
}
