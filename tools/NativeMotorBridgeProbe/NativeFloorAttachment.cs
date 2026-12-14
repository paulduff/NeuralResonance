#nullable enable
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NRE.SimAvatar;

// A saved start can veto a mismatched initialization. It never supplies a
// pose, an endpoint velocity or a force to the current player.
internal sealed record NativeFloorAttachment(string Version,Guid SourceSession,
    string BeforeSha256,string AfterSha256,string PopulationSha256,double PhysicalTimeMs,
    NativeFloorAttachment.Leg[] Legs)
{
    internal const string Format="native-sole-passive-attachment-v1";
    internal sealed record Leg(string MuscleId,double LengthMeters,double VelocityMetersPerSecond);
    internal sealed record Check(string MuscleId,double LengthMeters,double VelocityMetersPerSecond,
        double FiberLengthMeters,double TendonNewtons,double ResidualNewtons,double AllowanceNewtons);

    internal static NativeFloorAttachment Read(string text,ReadOnlySpan<byte> population)
    {
        var strict=new JsonSerializerOptions(JsonSerializerDefaults.Web){
            UnmappedMemberHandling=JsonUnmappedMemberHandling.Disallow,RespectRequiredConstructorParameters=true,
            AllowDuplicateProperties=false,PropertyNameCaseInsensitive=false,NumberHandling=JsonNumberHandling.Strict};
        var saved=JsonSerializer.Deserialize<NativeFloorAttachment>(text,strict)
            ??throw new ArgumentException("Missing measured sole attachment.");
        if(saved.PopulationSha256!=Convert.ToHexString(SHA256.HashData(population)))
            throw new ArgumentException("The muscle declaration differs from the reviewed attachment.");
        saved.Validate();
        return saved;
    }

    private void Validate()
    {
        static bool Hash(string? s)=>s is {Length:64}&&s.All(c=>c is >= '0' and <= '9' or >= 'A' and <= 'F');
        if(Version!=Format||SourceSession==Guid.Empty||!Hash(BeforeSha256)||!Hash(AfterSha256)||
            BeforeSha256==AfterSha256||!Hash(PopulationSha256)||PhysicalTimeMs!=1000d*(double).005f||
            Legs is not {Length:2}||Legs[0]?.MuscleId!="tibant_l"||Legs[1]?.MuscleId!="tibant_r"||
            Legs.Any(l=>!double.IsFinite(l.LengthMeters)||l.LengthMeters<=0||!double.IsFinite(l.VelocityMetersPerSecond)))
            throw new ArgumentException("Require both measured paths at the first 5 ms Unity step.");
    }

    internal void CheckBefore(Guid currentSession,string stateHash)
    {
        Validate();
        if(currentSession==Guid.Empty||currentSession==SourceSession||stateHash!=BeforeSha256)
            throw new ArgumentException("The fresh, paused floor start differs from the measured start.");
    }

    internal Check[] Verify(NativeFeedbackPopulation plan,CausalMotorAttachment attachment,
        string currentBody,string beforeHash,string afterHash)
    {
        var frame=attachment.Frame;
        CheckBefore(frame.SessionId,beforeHash);
        if(frame.BodyFingerprint!=currentBody||frame.PhysicsStep!=1||frame.PhysicalTimeMs!=PhysicalTimeMs||
            frame.LastAppliedEffortId!=Guid.Empty||afterHash!=AfterSha256)
            throw new ArgumentException("The first unforced interval differs from the measured start.");
        plan.ValidatePassiveEndpoint(frame);
        var clock=new MotorAxonClock(frame.SessionId,attachment.NeuralEpochMs,frame.PhysicalTimeMs);
        var result=new Check[2];
        for(int i=0;i<result.Length;i++)
        {
            var current=frame.Paths[i];
            var expected=Legs[i];
            var definition=plan.Muscles[i];
            if(current.MuscleId!=expected.MuscleId||definition.MuscleId!=current.MuscleId||
                current.LengthMeters!=expected.LengthMeters||
                BitConverter.DoubleToInt64Bits(current.VelocityMetersPerSecond)!=BitConverter.DoubleToInt64Bits(expected.VelocityMetersPerSecond))
                throw new ArgumentException("The measured length or motion of "+expected.MuscleId+" changed.");
            // Build a fresh, unadvanced solution using this session's contacts.
            // The complete population must reproduce the reviewed fibre length
            // exactly before the loop binds the first tendon command.
            double optimal=definition.Geometry.OptimalFiberLengthMeters;
            var balance=AvatarMuscleInitialBalance.Solve(current.MuscleId,definition.Geometry,definition.Units,
                clock,current.LengthMeters,.4*optimal,1.4*optimal,MuscleInitialBalanceLimits.Diagnostic);
            var state=balance.Candidate;
            if(!balance.Bracketed||!balance.Balanced||balance.Definition is null||
                !balance.Definition.Units.SequenceEqual(definition.Units)||state.Units.Count!=147||
                state.Faulted||state.TimeMs!=frame.PhysicalTimeMs||state.FiberLengthMeters!=definition.InitialFiberLengthMeters||
                definition.InitialFiberVelocityMetersPerSecond!=0||state.FiberVelocityMetersPerSecond!=0||
                state.Forces.ActiveFiberForceNewtons!=0||state.Units.Any(u=>u.Arrivals!=0||u.Activation!=0||u.ReleaseDrive!=0)||
                !double.IsFinite(balance.ForceImbalanceNewtons)||Math.Abs(balance.ForceImbalanceNewtons)>balance.ForceAllowanceNewtons)
                throw new ArgumentException("Saved fibre does not reproduce the passive balance for "+expected.MuscleId+".");
            result[i]=new(current.MuscleId,current.LengthMeters,current.VelocityMetersPerSecond,state.FiberLengthMeters,
                state.Forces.TendonAxialForceNewtons,balance.ForceImbalanceNewtons,balance.ForceAllowanceNewtons);
        }
        return result;
    }
}
