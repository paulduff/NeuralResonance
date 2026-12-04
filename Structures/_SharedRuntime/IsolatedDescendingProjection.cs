using System.Security.Cryptography;
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;

internal sealed record DescendingPrimaryTarget(int SourceIndex, string TargetNeuron);
internal sealed record DescendingPrimaryOutput(string SourceInstance, StructureId SourceStructure,
    string SourceNeuron, int SourceIndex, StructureId TargetStructure, string TargetNeuron,
    Guid SourceSynapse, Guid Projection, NTEnum Transmitter);

// Retains the existing primary output and optionally declares additional axon
// boutons before a fresh population exists. Each receives the actual source
// firing time with its own contact identity/state. This is not calibrated anatomy.
internal sealed class IsolatedDescendingProjection
{
    internal const string Version = "isolated-declared-descending-primary-v1";
    internal const string ArborVersion = "isolated-declared-descending-arbor-v1";
    internal StructureId SourceStructure { get; }
    internal IReadOnlyList<DescendingPrimaryTarget> Targets { get; }
    internal string Fingerprint { get; }
    private readonly DescendingPrimaryTarget[] _targets;
    private readonly IReadOnlyList<string>[] _collaterals;
    internal IReadOnlyList<DescendingPrimaryTarget> Contacts { get; }
    internal bool HasCollaterals { get; }

    internal IsolatedDescendingProjection(StructureId source, IEnumerable<DescendingPrimaryTarget> targets,
        IEnumerable<DescendingPrimaryTarget>? collateralTargets = null)
    {
        ArgumentNullException.ThrowIfNull(targets);
        var copied = targets.ToArray();
        if (source is not (StructureId.VestibularNuclei or StructureId.ReticularFormation) ||
            copied.Length is < 1 or > 65536 || copied.Any(t => t is null || t.SourceIndex < 0 ||
                string.IsNullOrWhiteSpace(t.TargetNeuron) || t.TargetNeuron.Length > 128 ||
                t.TargetNeuron.Any(c => char.IsWhiteSpace(c) || char.IsControl(c) || c == '|')))
            throw new ArgumentException("Declare explicit vestibular/reticular cells and canonical motor-cell names.");
        _targets = copied.OrderBy(t => t.SourceIndex).ToArray();
        if (_targets.Where((t, i) => t.SourceIndex != i).Any())
            throw new ArgumentException("Every original source cell needs exactly one primary output, with no gaps or duplicates.");
        var branches=(collateralTargets??[]).OrderBy(t=>t?.SourceIndex).ThenBy(t=>t?.TargetNeuron,StringComparer.Ordinal).ToArray();
        if(branches.Length>4096||branches.Any(t=>t is null||t.SourceIndex<0||t.SourceIndex>=_targets.Length||
            string.IsNullOrWhiteSpace(t.TargetNeuron)||t.TargetNeuron.Length>128||
            t.TargetNeuron.Any(c=>char.IsWhiteSpace(c)||char.IsControl(c)||c=='|')||
            _targets[t.SourceIndex].TargetNeuron==t.TargetNeuron)||
            branches.Select(t=>(t.SourceIndex,t.TargetNeuron)).Distinct().Count()!=branches.Length)
            throw new ArgumentException("Declare distinct additional boutons on existing original axons; no missing source or repeated primary contact.");
        _collaterals=Enumerable.Range(0,_targets.Length).Select(i=>(IReadOnlyList<string>)Array.AsReadOnly(
            branches.Where(b=>b.SourceIndex==i).Select(b=>b.TargetNeuron).ToArray())).ToArray();
        Contacts=Array.AsReadOnly(_targets.SelectMany(t=>new[]{t}.Concat(branches.Where(b=>b.SourceIndex==t.SourceIndex))).ToArray());
        HasCollaterals=branches.Length!=0;
        SourceStructure = source;
        Targets = Array.AsReadOnly(_targets);
        Fingerprint = Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new
            { Version, SourceStructure, TargetStructure = StructureId.SpinalCordMotor, Targets = _targets })));
        if(HasCollaterals)Fingerprint=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(
            new{Version=ArborVersion,OriginalPrimaryFingerprint=Fingerprint,CollateralContacts=branches})));
    }

    internal void ValidateFor(StructureId source, int cells)
    {
        if (source != SourceStructure || cells != _targets.Length)
            throw new ArgumentException("The declaration must cover this entire original source population.");
    }
    internal string Target(int sourceIndex) => _targets[sourceIndex].TargetNeuron;
    internal IReadOnlyList<string> Collaterals(int sourceIndex) => _collaterals[sourceIndex];
    internal bool DeclaresContact(int sourceIndex,string targetNeuron) => sourceIndex>=0&&sourceIndex<_targets.Length&&
        (_targets[sourceIndex].TargetNeuron==targetNeuron||_collaterals[sourceIndex].Contains(targetNeuron,StringComparer.Ordinal));
}

public sealed partial class StructureEngine
{
    private readonly IsolatedDescendingProjection? _diagnosticDescendingProjection;

    // Apply anatomy before choosing/creating the actual output synapse and before
    // the original event exists. Chemistry and firing decisions stay untouched.
    private void ResolveDeclaredDescendingOutput(int sourceIndex, bool feedback,
        ref StructureId target, ref string targetNeuron)
    {
        if (_diagnosticDescendingProjection is null || feedback) return;
        target = StructureId.SpinalCordMotor;
        targetNeuron = _diagnosticDescendingProjection.Target(sourceIndex);
    }

    // Read-only identity prediction uses exactly the existing persistence key.
    // Calling this does not create a synapse or perform any learning/integration.
    internal IReadOnlyList<DescendingPrimaryOutput> DescribeDeclaredDescendingOutputs() => DescribeDescendingContacts(false);
    internal IReadOnlyList<DescendingPrimaryOutput> DescribeDeclaredDescendingContacts() => DescribeDescendingContacts(true);
    private IReadOnlyList<DescendingPrimaryOutput> DescribeDescendingContacts(bool includeCollaterals)
    {
        lock (_stateGate)
        {
            var declared = _diagnosticDescendingProjection ??
                throw new InvalidOperationException("No descending anatomy was declared for this population.");
            return Array.AsReadOnly(_neurons.SelectMany(n =>
                (includeCollaterals?new[]{declared.Target(n.Index)}.Concat(declared.Collaterals(n.Index)):new[]{declared.Target(n.Index)}).Select(name=>
            {
                const StructureId target = StructureId.SpinalCordMotor;
                string key = n.Id + "|" + target + "|" + name + "|" + n.PreferredNt + "|N";
                Guid synapse = _outboundSynapses.TryGetValue(key, out var existing) ? existing.SynapseId :
                    StableNeuralIdentity.Create(StableNeuralIdentity.TopologyVersion, _instanceKey, key);
                return new DescendingPrimaryOutput(_instanceKey, _profile.StructureId, n.Id, n.Index,
                    target, name, synapse, synapse, n.PreferredNt);
            })).ToArray());
        }
    }
}
