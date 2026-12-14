using System.Text.Json;
using NeuralResonanceEngine.Shared.Contracts;

namespace NRE.SimAvatar;

// Link impulse magnitude and contact-point distribution are separate observations.
// Unity supplies the latter in N, not as measured stress or normal force.
public sealed record AvatarFootObservation(string SiteId, SomaticContactFrameRequest Contact,
    PhysicalFootPressureFrame RegionalLoads, bool HasRegionalLoad);

public sealed record AvatarPlantarReading(Guid SampleId, string ObservationSha256, long PhysicsStep,
    double PhysicalTimeMs, double AvailableAtNeuralMs, double? PreviousPhysicalTimeMs,
    AvatarFootObservation Left, AvatarFootObservation Right);

public sealed record AvatarPlantarReceipt(AvatarPlantarReading Reading, string Sha256);

// One serial owner per combined physical stream. At step k the impulse describes
// the interval just completed. It becomes available only at the endpoint, never
// as a command or a sensory event in that interval.
public sealed class AvatarPlantarInput
{
    private readonly int _owner = Environment.CurrentManagedThreadId;
    private readonly PhysicalObservationLayout _layout;
    private AvatarPlantarReceipt? _last;
    public bool Pending { get; private set; }
    public AvatarPlantarInput(PhysicalObservationLayout layout)
    {
        ArgumentNullException.ThrowIfNull(layout);
        if (layout.Clock.SourceId != "avatar_unity_body" ||
            !layout.ContactSites.Contains(new PhysicalContactSite("left_foot", "avatar_unity_left_foot_contact")) ||
            !layout.ContactSites.Contains(new PhysicalContactSite("right_foot", "avatar_unity_right_foot_contact")))
            throw new ArgumentException("The Unity body and both identified foot contacts are required.");
        foreach (var path in layout.BodyProfile.ReferenceMembers.Concat(layout.BodyProfile.UnavailableMembers))
        {
            if (path == "/articulation" || path.StartsWith("/articulation/leftFoot", StringComparison.Ordinal) ||
                path.StartsWith("/articulation/rightFoot", StringComparison.Ordinal))
                throw new ArgumentException("Foot loads and plantar regions must be observations.");
        }
        _layout = layout;
    }

    public AvatarPlantarReceipt Publish(PhysicalObservationSample sample)
    {
        RequireOwner();
        var frame = PhysicalObservationProtocol.Decode(_layout, sample);
        if (_last is not null && _last.Reading.PhysicsStep == sample.PhysicsStep)
        {
            if (_last.Reading.ObservationSha256 != sample.ObservationSha256)
                throw new ArgumentException("Conflicting observation at the same endpoint.");
            return _last;
        }
        if (Pending) throw new InvalidOperationException("Acknowledge the retained plantar receipt first.");
        long next = _last is null ? _layout.Clock.InitialPhysicsStep : checked(_last.Reading.PhysicsStep + 1);
        if (sample.PhysicsStep != next) throw new ArgumentException("A contiguous physical history is required.");
        var body = frame.Body.Articulation ?? throw new ArgumentException("Missing articulated body.");
        var left = Foot("left_foot", body.LeftFootLoadNewtons, body.LeftFootPressure);
        var right = Foot("right_foot", body.RightFootLoadNewtons, body.RightFootPressure);
        var reading = new AvatarPlantarReading(sample.SampleId, sample.ObservationSha256, next,
            sample.PhysicalTimeMs, sample.NeuralTimeMs, _last?.Reading.PhysicalTimeMs, left, right);
        var digest = PhysicalSampleProtocol.Digest(JsonSerializer.Serialize(new
        {
            Version = "unity-plantar-input-v1", Layout = _layout.Fingerprint, Reading = reading
        }));
        _last = new(reading, digest);
        Pending = true;
        return _last;

        AvatarFootObservation Foot(string site, float force, PhysicalFootPressureFrame? pressure)
        {
            var contact = frame.Contacts.Single(c => c.SiteId == site).Observation;
            if (pressure is null || !PhysicalContactLimits.ValidForce(force) || force != contact.ForceNewtons ||
                !float.IsFinite(contact.ImpulseNewtonSeconds) || contact.ImpulseNewtonSeconds is < 0f or > 1_000f ||
                (force == 0) != (contact.ImpulseNewtonSeconds == 0))
                throw new ArgumentException("Require matching body and contact force plus a measured impulse and complete regions.");
            // The Unity sensor sums |impulse|/dt over collisions in binary32.
            // The independent impulse measurement must agree at this clock.
            double estimate = force * (_layout.Clock.PhysicsStepMs / 1000);
            var impulse = contact.ImpulseNewtonSeconds;
            if (Math.Abs(estimate - impulse) > 8d * (MathF.BitIncrement(impulse) - impulse))
                throw new ArgumentException("Contact impulse disagrees with force and physical step duration.");
            bool loaded = pressure != PhysicalFootPressureFrame.Unloaded;
            // A wall contact can load the link with no upward support points.
            // Keep this distinct from a missing measurement and from sole load.
            if (loaded && !PhysicalContactLimits.MatchesPlantarLoad(force, pressure))
                throw new ArgumentException("Plantar distribution disagrees with link force.");
            return new(site, contact, pressure, loaded);
        }
    }

    public void Acknowledge(string sha256)
    {
        RequireOwner();
        if (_last is null || sha256 != _last.Sha256)
            throw new ArgumentException("Only the exact last plantar receipt can be acknowledged.");
        Pending = false;
    }

    private void RequireOwner()
    {
        if (Environment.CurrentManagedThreadId != _owner)
            throw new InvalidOperationException("Only the physical input owner may publish or acknowledge.");
    }
}
