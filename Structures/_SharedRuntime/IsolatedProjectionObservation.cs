using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;

// Only the isolated receiving owner may combine these already-routed
// descending messages with the typed cutaneous packets. The ordinary
// public spike inlet stays closed for every observed sensory preparation.
internal sealed class IsolatedSpinalProjections
{
    private readonly HashSet<(StructureId,string,Guid)> _allowed;
    internal string Fingerprint { get; }

    internal IsolatedSpinalProjections(IEnumerable<(StructureId Source,string Instance,SynapticConnection Route)> routes)
    {
        var selected=routes.OrderBy(r=>r.Source).ToArray();
        if(selected.Length!=2 || selected.Select(r=>r.Instance).Distinct(StringComparer.Ordinal).Count()!=2 ||
            selected.Select(r=>r.Route.SynapseId).Distinct().Count()!=2 ||
            !selected.Select(r=>r.Source).ToHashSet().SetEquals([StructureId.VestibularNuclei,StructureId.ReticularFormation]) ||
            selected.Any(r=>!r.Instance.StartsWith("isolated-",StringComparison.Ordinal) ||
                r.Route.Target!=StructureId.SpinalCordMotor || r.Route.SynapseId==Guid.Empty ||
                r.Route.SynapseId==ObservedPlantarOrigin.CutaneousProjection))
            throw new ArgumentException("Require the two original nucleus and reticular projections into spinal cells.");
        _allowed=selected.Select(r=>(r.Source,r.Instance,r.Route.SynapseId)).ToHashSet();
        Fingerprint=PhysicalSampleProtocol.Digest(JsonSerializer.Serialize(selected.Select(r=>new{r.Source,r.Instance,r.Route})));
    }

    internal void Validate(SpikeMessage m)
    {
        if(m.TargetStructure!=StructureId.SpinalCordMotor || m.IsSyntheticBackground ||
            !_allowed.Contains((m.SourceStructure,m.SourceInstanceKey,m.ProjectionId)))
            throw new ArgumentException("Message does not belong to this isolated spinal projection.");
    }
}

internal sealed record ProjectionReceiverEngineObservation(double? StartedThroughMs,long CompletedTick,
    int QueuedEvents,int ReceivingContacts,string CellStateJson,string UndrainedOutputJson);

public sealed partial class StructureEngine
{
    private readonly IsolatedSpinalProjections? _pairedSpinal;

    internal ValueTask<int> EnqueuePairedSpinalBatch(IsolatedSpinalProjections owner,IReadOnlyList<SpikeMessage> messages)
    {
        if(_pairedSpinal is null || !ReferenceEquals(_pairedSpinal,owner))
            throw new InvalidOperationException("Only the attached spinal projection owner can admit a descending batch.");
        foreach(var message in messages)owner.Validate(message);
        return EnqueueValidatedBatch(messages);
    }

    internal int MinimumIsolatedProjectionDelayMs(StructureId source)
    {
        lock(_stateGate)
        {
            RequireIsolatedProjectionRecipient();
            if(source is not (StructureId.VestibularNuclei or StructureId.ReticularFormation or StructureId.SpinalCordMotor))
                throw new ArgumentException("Declare an original vestibular/reticular/spinal source.");
            // ClampDelay enforces this lower bound for either feed-forward or
            // feedback events, regardless of cell, transmitter or spike type.
            // This is a bound on the existing calculation, not an added delay.
            var tract=GetTractDelayWindow(source,_profile.StructureId);
            return Math.Max(0,Math.Min(tract.MinMs,_feedbackDelayWindow.MinMs));
        }
    }
    // Read-only access to the existing delay calculation and actual failed-step
    // state. These methods neither enqueue a spike nor advance/repair a cell.
    internal double DescribeIsolatedProjectionArrival(SpikeMessage message)
    {
        lock(_stateGate)
        {
            RequireIsolatedProjectionRecipient();
            if(message.TargetStructure!=_profile.StructureId)throw new ArgumentException("Foreign projection recipient.");
            double arrival=message.TimestampMs+ComputeConductionDelayMs(message);
            if(!double.IsFinite(arrival)||arrival<message.TimestampMs)throw new ArgumentException("Invalid original conduction time.");
            return arrival;
        }
    }
    internal ProjectionReceiverEngineObservation ObserveIsolatedProjectionRecipient()
    {
        lock(_stateGate)
        {
            RequireIsolatedProjectionRecipient();
            return new(double.IsFinite(_lastBiologicalTimestampMs)?_lastBiologicalTimestampMs:null,_lastProcessedTick,
                _feedForward.Count+_feedback.Count,_inboundSynapses.Count,
                JsonSerializer.Serialize(_neurons.Select(n=>new{n.Id,n.MembranePotentialMillivolts,n.NetSynapticCurrent,
                    n.FiringRateHz,n.ActivityTrace,Receptors=n.CaptureCorticalReceptors()})),JsonSerializer.Serialize(_outbound.ToArray()));
        }
    }
    private void RequireIsolatedProjectionRecipient()
    {
        if(!_instanceKey.StartsWith("isolated-",StringComparison.Ordinal)||
            _profile.StructureId is not (StructureId.ReticularFormation or StructureId.SpinalCordMotor))
            throw new InvalidOperationException("This observer is restricted to isolated reticular/spinal receiving populations.");
    }
}
