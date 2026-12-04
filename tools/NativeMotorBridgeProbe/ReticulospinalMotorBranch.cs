#nullable enable
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;

internal sealed record ReticulospinalMotorContact(int SourceIndex,string Site,int Compartment,
    MotorReceptorKind Kind,double ConductanceNs,double DelayMs);
internal sealed record ReticulospinalMotorCell(ReceptorMotorIdentity Identity,MotoneuronReferenceParameters Parameters,
    IReadOnlyList<ReticulospinalMotorContact> Contacts,double InitialVoltageMv=-65,double SampleMs=.125,double MaximumStepMs=.003125);

// Explicit, isolated collateral anatomy. This binds original RF primary outputs
// to individual receiving receptors; it does not turn RF spikes into motor spikes,
// assign anatomical motor recruitment, or calibrate the reference cell/receptors.
internal sealed class ReticulospinalMotorBranch
{
    internal const string Version="isolated-recurrent-motor-branch-v1";
    internal Guid Session { get; }
    internal string Instance { get; }
    internal IReadOnlyList<ReticulospinalMotorCell> Cells { get; }
    internal string Fingerprint { get; }
    internal int MaximumCells { get; }

    internal ReticulospinalMotorBranch(Guid session,string instance,IReadOnlyList<ReticulospinalMotorCell> cells,int maximumCells=256)
    {
        ArgumentNullException.ThrowIfNull(cells);
        static bool Key(string? x)=>x is not null&&x.StartsWith("isolated-",StringComparison.Ordinal)&&x==x.Trim();
        if(session==Guid.Empty||!Key(instance)||maximumCells is <1 or >4096||cells.Count<1||cells.Count>maximumCells||
            cells.Any(c=>c is null||c.Identity is null||!Key(c.Identity.Instance)||c.Identity.Instance==instance||
                c.Parameters is null||c.Contacts is null||c.Contacts.Count is <1 or >4096||c.Contacts.Any(d=>d is null))||
            cells.Select(c=>c.Identity.Instance).Distinct(StringComparer.Ordinal).Count()!=cells.Count||
            cells.Select(c=>c.Identity.Neuron).Distinct(StringComparer.Ordinal).Count()!=cells.Count||
            cells.Sum(c=>c.Contacts.Count)>4096)
            throw new ArgumentException("Declare distinct isolated motor owners and bounded individual contacts.");
        foreach(var cell in cells)
        {
            cell.Parameters.Validate();
            if(string.IsNullOrWhiteSpace(cell.Identity.Neuron)||cell.Identity.Projection==Guid.Empty||cell.Identity.Synapse==Guid.Empty||
                !double.IsFinite(cell.InitialVoltageMv)||!double.IsFinite(cell.SampleMs)||cell.SampleMs<=0||
                !double.IsFinite(cell.MaximumStepMs)||cell.MaximumStepMs<=0||
                cell.Contacts.Any(c=>c.SourceIndex<0||string.IsNullOrWhiteSpace(c.Site)||c.Site!=c.Site.Trim()||
                    c.Compartment is <0 or >4||!Enum.IsDefined(c.Kind)||!double.IsFinite(c.ConductanceNs)||c.ConductanceNs<=0||
                    !double.IsFinite(c.DelayMs)||c.DelayMs<0)||
                cell.Contacts.Select(c=>(c.SourceIndex,c.Site)).Distinct().Count()!=cell.Contacts.Count)
                throw new ArgumentException("Declare valid cell clocks, source indices and distinct physical boutons.");
        }
        Session=session;Instance=instance;MaximumCells=maximumCells;
        Cells=Array.AsReadOnly(cells.OrderBy(c=>c.Identity.Instance,StringComparer.Ordinal).Select(c=>c with
            {Contacts=Array.AsReadOnly(c.Contacts.OrderBy(d=>d.SourceIndex).ThenBy(d=>d.Site,StringComparer.Ordinal).ToArray())}).ToArray());
        Fingerprint=VestibularProjectionOutbox.Hash(JsonSerializer.Serialize(new{Version,Session,Instance,Cells}));
        if(maximumCells!=256)Fingerprint=VestibularProjectionOutbox.Hash(JsonSerializer.Serialize(
            new{Version="declared-motor-population-limit-v1",Original=Fingerprint,MaximumCells}));
    }

    internal void ValidateDeclaration(IsolatedDescendingProjection? declaration,string sourceInstance)
    {
        if(declaration is null||declaration.SourceStructure!=StructureId.ReticularFormation||
            Instance==sourceInstance||Instance==sourceInstance+"-reticular"||Instance==sourceInstance+"-spinal"||
            Cells.Any(c=>c.Identity.Instance==sourceInstance||c.Identity.Instance==sourceInstance+"-reticular"||c.Identity.Instance==sourceInstance+"-spinal"))
            throw new ArgumentException("Declare original RF output anatomy before attaching its distinct motor collateral.");
        var covered=new HashSet<(int Source,string Target)>();
        foreach(var cell in Cells)foreach(var contact in cell.Contacts)
        {
            if(!declaration.DeclaresContact(contact.SourceIndex,cell.Identity.Neuron))
                throw new ArgumentException("Motor contacts must match the original target declared before neuronal emission.");
            covered.Add((contact.SourceIndex,cell.Identity.Neuron));
        }
        if(!covered.SetEquals(declaration.Contacts.Select(c=>(c.SourceIndex,c.TargetNeuron))))
            throw new ArgumentException("Every declared primary and collateral bouton needs its actual receiving contact; never discard unmatched spikes.");
    }

    internal DescendingMotorPool Bind(IReadOnlyList<DescendingPrimaryOutput> outputs,SynapticConnection route,
        VestibularProjectionInput input)
    {
        ArgumentNullException.ThrowIfNull(outputs);
        var byIndex=outputs.ToDictionary(o=>(o.SourceIndex,o.TargetNeuron));
        if(byIndex.Count!=Cells.SelectMany(c=>c.Contacts.Select(d=>(d.SourceIndex,c.Identity.Neuron))).Distinct().Count()||
            route.Target!=StructureId.SpinalCordMotor||input.SourceStructure!=StructureId.ReticularFormation)
            throw new ArgumentException("Bind the complete original source population to its declared spinal projection.");
        var cells=Cells.Select((cell,index)=>new DescendingMotorCell(cell.Identity,cell.Parameters,
            Array.AsReadOnly(cell.Contacts.Select(contact=>
            {
                if(!byIndex.TryGetValue((contact.SourceIndex,cell.Identity.Neuron),out var original)||original.SourceInstance!=input.SourceInstance||
                    original.SourceStructure!=input.SourceStructure||original.TargetStructure!=route.Target||
                    original.TargetNeuron!=cell.Identity.Neuron||original.Transmitter!=route.Neurotransmitter)
                    throw new ArgumentException("Original source identity, target or chemistry differs from the declared motor branch.");
                var receptor=new MotorReceptorDefinition(original.SourceInstance,original.SourceStructure,original.SourceNeuron,
                    original.SourceSynapse,route.SynapseId,cell.Identity.Instance,cell.Identity.Neuron,index,contact.Site,
                    contact.Compartment,contact.Kind,contact.ConductanceNs,contact.DelayMs);
                receptor.Validate();
                if(receptor.Transmitter!=original.Transmitter)throw new ArgumentException("Receiving receptor chemistry must match the original event.");
                return receptor;
            }).ToArray()),cell.InitialVoltageMv,cell.SampleMs,cell.MaximumStepMs)).ToArray();
        return new(Session,Instance,cells,[input],MaximumCells);
    }
}
