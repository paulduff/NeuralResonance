#nullable enable
using System.Text.Json;
using NRE.SimAvatar;

// Reconstructs the already reviewed active sensory fixture at the actual body
// epoch. A second identity is a separately owned reference cell in the SAME
// right-canal model; it is not a newly calibrated left labyrinth or firing source.
internal static partial class NativeActiveCanalSource
{
    internal sealed record Identity(Guid CellId,string Instance,string Neuron);
    internal sealed record Built(AvatarCanalAfferentInput Source,AvatarVestibularAfferentDynamics Cell,
        AvatarCupulaShearField Field,AvatarCupulaBundleAttachment Attachment);
    private sealed record Topology(string HairCellId,double HairApicalPf,double HairPerilymphPf,
        AvatarCleftMaterial Material,AvatarCleftCompartment[] Compartments,AvatarCleftConnection[] Connections,
        AvatarCleftPerilymph Reservoir,AvatarCleftApexFace[] Faces);
    private sealed record Sensory(AvatarHairCellParameters HairParameters,AvatarCalyxParameters CalyxParameters,
        Topology Topology,double HairMv,double PerilymphMv,AvatarCleftCompartmentState[] States,AvatarCleftLocalMembraneInput[] Inputs);
    private sealed record CableTopology(AvatarAfferentCableNode[] Nodes,AvatarAfferentCableEdge[] Edges,AvatarAfferentCableTerminal[] Terminals);
    private sealed record Fixture(Sensory Sensory,CableTopology CableTopology,AvatarCleftAfferentAttachment[] Attachments,AvatarAfferentCableState[] CableStates);
    private sealed record Settings(double VoltageAbsoluteToleranceMv,double IonAbsoluteToleranceMm,double GateAbsoluteTolerance,
        double RelativeTolerance,int MaximumNewtonIterations,int MaximumLineSearchHalvings);
    private static readonly JsonSerializerOptions Json=new(JsonSerializerDefaults.Web);

    internal static Built Create(JsonElement protocol,AvatarCanalAfferentClock clock,
        AvatarSkullObservation baseline,AvatarSkullObservation passiveEndpoint,Identity identity,int packetSteps=512)
    {
        var (cell,site)=LoadCell(protocol,clock,baseline,passiveEndpoint,identity);
        if(baseline.SensorId!="right"||passiveEndpoint.SensorId!="right")
            throw new ArgumentException("The original canal geometry requires both right-side observations.");
        var bundle=protocol.GetProperty("bundle");var g=bundle.GetProperty("geometry");var a=bundle.GetProperty("attachment");
        var parameters=AvatarCoupledCanalParameters.PublishedRightLabyrinth1();
        var field=AvatarCupulaMechanicalBinding.EquivalentCircularField(parameters,g.GetProperty("organId").GetString()!,
            (AvatarCupulaCanal)g.GetProperty("canal").GetInt32(),g.GetProperty("source").GetString()!,g.GetProperty("sourceSha256").GetString()!,
            g.GetProperty("shearModulusPascal").GetDouble(),g.GetProperty("thicknessOverRadius").GetDouble());
        var attachment=new AvatarCupulaBundleAttachment(identity.CellId,field.OrganId,field.Canal,
            a.GetProperty("source").GetString()!,a.GetProperty("rootXOverRadius").GetDouble(),a.GetProperty("bundleLengthMeters").GetDouble(),
            a.GetProperty("excitatoryPolarity").GetInt32());
        var mechanics=new AvatarCanalBundleInput(clock.PhysicalClock,baseline.HeadBodyId,baseline.SensorId,baseline.LocalPointMeters,
            AvatarCanalPrimeBasis.PublishedPrintedRightLabyrinth1(),parameters,new(default,default),AvatarCanalStepSchedule.BoundaryRefined(4),field,attachment);
        mechanics.Consume(baseline);mechanics.Consume(passiveEndpoint);
        var source=new AvatarCanalAfferentInput(mechanics,cell,site,clock,packetSteps,AvatarCanalForcingPolicy.MidpointHeld);
        return new(source,cell,field,attachment);
    }

    internal sealed record GravityFibre(Identity Identity,string SensorId,AvatarVestibularBundleProjection Projection);
    internal sealed record LoadedOtolith(AvatarOtolithAfferentInput Source,AvatarVestibularAfferentDynamics Cell,
        GravityFibre Mount);

    // Same loaded membrane, cleft and cable equations. Only the mechanical
    // input is replaced. No implicit orientation, displacement gain or threshold.
    internal static LoadedOtolith CreateOtolith(JsonElement protocol,AvatarCanalAfferentClock clock,
        AvatarSkullObservation baseline,AvatarSkullObservation passiveEndpoint,GravityFibre mount,int packetSteps=512)
    {
        ArgumentNullException.ThrowIfNull(mount);ArgumentNullException.ThrowIfNull(mount.Identity);
        ArgumentNullException.ThrowIfNull(mount.Projection);ArgumentNullException.ThrowIfNull(baseline);
        ArgumentNullException.ThrowIfNull(passiveEndpoint);
        mount.Projection.Validate();
        if(mount.Projection.Receptor!=AvatarVestibularBundleReceptor.Otolith||
            mount.Projection.HairCellId!=mount.Identity.CellId||mount.SensorId is not ("left" or "right")||
            baseline.SensorId!=mount.SensorId||passiveEndpoint.SensorId!=mount.SensorId)
            throw new ArgumentException("Bind the declared otolith to its own cell and the same measured ear at both endpoints.");
        var (cell,site)=LoadCell(protocol,clock,baseline,passiveEndpoint,mount.Identity);
        var source=new AvatarOtolithAfferentInput(clock,mount.Projection,cell,site,baseline,passiveEndpoint,packetSteps);
        return new(source,cell,mount);
    }

    private static (AvatarVestibularAfferentDynamics Cell,AvatarAfferentObservationSite Site) LoadCell(
        JsonElement protocol,AvatarCanalAfferentClock clock,AvatarSkullObservation baseline,
        AvatarSkullObservation passiveEndpoint,Identity identity)
    {
        ArgumentNullException.ThrowIfNull(baseline);ArgumentNullException.ThrowIfNull(passiveEndpoint);
        ArgumentNullException.ThrowIfNull(clock);ArgumentNullException.ThrowIfNull(identity);
        if(identity.CellId==Guid.Empty||string.IsNullOrWhiteSpace(identity.Instance)||!identity.Instance.StartsWith("isolated-",StringComparison.Ordinal)||
            string.IsNullOrWhiteSpace(identity.Neuron)||
            baseline.PhysicsStep!=0||passiveEndpoint.PhysicsStep!=1||
            protocol.GetProperty("version").GetString()!="prescribed-head-midpoint-afferent-v1"||
            protocol.GetProperty("forcingPolicy").GetString()!="MidpointHeld"||
            protocol.GetProperty("activationPolicy").GetString()!="EndpointHold")
            throw new ArgumentException("Use the original active sensory equations and first two physical endpoints.");
        var fixture=protocol.GetProperty("fixture").Deserialize<Fixture>(Json)??throw new ArgumentException("Missing active sensory fixture.");
        var settings=protocol.GetProperty("nonlinearSettings").Deserialize<Settings>(Json)??throw new ArgumentException("Missing original nonlinear settings.");
        var f=fixture.Sensory;var t=f.Topology;
        if(f.Inputs.Any(x=>x.AxonOutgoingPa!=0))throw new ArgumentException("The original active cable must own all calyx loading.");
        var spatial=new AvatarCleftSpatialCoupling(t.HairCellId,t.HairApicalPf,t.HairPerilymphPf,t.Material,t.Compartments,t.Connections);
        var membranes=new AvatarVestibularCleftMembranes(new(spatial,t.Reservoir,t.Faces),f.HairParameters,f.CalyxParameters);
        var cable=new AvatarAfferentCable(fixture.CableTopology.Nodes,fixture.CableTopology.Edges,fixture.CableTopology.Terminals,AvatarSodiumActivationContinuation.EndpointHold);
        var kernel=new AvatarVestibularCleftAfferent(membranes,cable,fixture.Attachments);
        var cell=new AvatarVestibularAfferentDynamics(clock.PhysicalClock.SessionId,identity.CellId,kernel,
            new(clock.SourceStepMs,settings.VoltageAbsoluteToleranceMv,settings.IonAbsoluteToleranceMm,settings.GateAbsoluteTolerance,
                settings.RelativeTolerance,settings.MaximumNewtonIterations,settings.MaximumLineSearchHalvings),f.HairMv,f.PerilymphMv,
            f.States,f.Inputs.Select(x=>new AvatarCleftGateState(x.Id,x.HairGates,x.CalyxGates)).ToArray(),fixture.CableStates,clock.SourceEpochMs);
        return (cell,new(identity.Instance,identity.Neuron,protocol.GetProperty("observationNode").GetString()!,
            protocol.GetProperty("thresholdMv").GetDouble()));
    }
}
