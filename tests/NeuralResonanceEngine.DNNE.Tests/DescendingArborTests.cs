using System.Text.Json;
using System.Text.Json.Nodes;
using System.Text.Json.Serialization;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;

namespace NeuralResonanceEngine.DNNE.Tests;

// Explicit axon-contact anatomy. Prescribed upstream input drives real source
// neurons; contact emission is never substituted for their firing decision.
[Collection(EnvironmentVariableTestCollection.Name)]
public sealed class DescendingArborTests
{
    static readonly Guid Session=Guid.Parse("1296366d-8ff4-42ab-8d4c-c2851b7a3661");
    const string Pool="isolated-arbor-motor-pool";
    static readonly JsonSerializerOptions Options=new(){NumberHandling=JsonNumberHandling.AllowNamedFloatingPointLiterals};
    static string Json(object value)=>JsonSerializer.Serialize(value,Options);
    static DescendingPrimaryTarget[] Primary()=>Enumerable.Range(0,256).Select(i=>new DescendingPrimaryTarget(i,"motor-0")).ToArray();
    static DescendingPrimaryTarget[] Collaterals()=>Enumerable.Range(0,256).Select(i=>new DescendingPrimaryTarget(i,"motor-1")).ToArray();
    static IsolatedDescendingProjection Pair()=>new(StructureId.ReticularFormation,Primary(),Collaterals());
    static ReticulospinalMotorCell Cell(int index,IEnumerable<int> sourceIndices,string? neuron=null)=>new(
        new("isolated-arbor-motor-"+index.ToString("D3"),neuron??"motor-"+index,
            StableNeuralIdentity.Create("arbor-axon",index),StableNeuralIdentity.Create("arbor-nmj",index)),
        MotoneuronReferenceParameters.CatLowThreshold,
        sourceIndices.Select(i=>new ReticulospinalMotorContact(i,"dendrite-"+i,1,MotorReceptorKind.AmpaReference,50,.125)).ToArray());
    static ReticulospinalMotorCell[] PairCells()=>[Cell(0,Enumerable.Range(0,256)),Cell(1,Enumerable.Range(0,256))];
    static void Evidence(string name,object value)
    {
        string? root=Environment.GetEnvironmentVariable("NRE_DESCENDING_ARBOR_EVIDENCE_DIR");if(string.IsNullOrWhiteSpace(root))return;
        if(!Path.IsPathFullyQualified(root))throw new ArgumentException("Absolute evidence directory required.");
        Directory.CreateDirectory(root);using var stream=new FileStream(Path.Combine(root,name+".json"),FileMode.CreateNew);
        JsonSerializer.Serialize(stream,value,Options);
    }
    static string WithoutIndependentId(SpikeMessage value)
    {
        var copy=JsonNode.Parse(Json(value))!.AsObject();copy.Remove("MessageId");return copy.ToJsonString();
    }
    static string NeuronalEvent(SpikeMessage value)
    {
        var copy=JsonNode.Parse(Json(value))!.AsObject();
        foreach(string key in new[]{"MessageId","SynapseId","ProjectionId","TargetNeuronId"})copy.Remove(key);
        return copy.ToJsonString();
    }

    [Fact]
    public void OptionalArborRetainsOriginalPrimaryIdentityAndOwnsDetachedDistinctContacts()
    {
        var primary=Primary();var branches=Collaterals();var original=new IsolatedDescendingProjection(StructureId.ReticularFormation,primary);
        var empty=new IsolatedDescendingProjection(StructureId.ReticularFormation,primary,[]);
        var arbor=new IsolatedDescendingProjection(StructureId.ReticularFormation,primary,branches);
        var reordered=new IsolatedDescendingProjection(StructureId.ReticularFormation,primary.Reverse(),branches.Reverse());
        Assert.Equal(original.Fingerprint,empty.Fingerprint);Assert.False(empty.HasCollaterals);
        Assert.Equal(arbor.Fingerprint,reordered.Fingerprint);Assert.NotEqual(original.Fingerprint,arbor.Fingerprint);
        Assert.Equal(original.Targets,arbor.Targets);Assert.Equal(512,arbor.Contacts.Count);Assert.Equal(256,arbor.Targets.Count);
        branches[0]=new(0,"changed");primary[0]=new(0,"changed");
        Assert.Equal("motor-0",arbor.Target(0));Assert.Equal("motor-1",Assert.Single(arbor.Collaterals(0)));
        Assert.Throws<NotSupportedException>(()=>((IList<string>)arbor.Collaterals(0))[0]="changed");
        Assert.Throws<NotSupportedException>(()=>((IList<DescendingPrimaryTarget>)arbor.Contacts)[0]=new(0,"changed"));
    }

    [Fact]
    public void ArborRejectsUnknownSourcesPrimaryReuseDuplicatesAndAmbiguousTargets()
    {
        foreach(var branches in new DescendingPrimaryTarget[][]{[new(-1,"motor-1")],[new(256,"motor-1")],
            [new(0,"motor-0")],[new(0,"motor-1"),new(0,"motor-1")],[new(0,"motor|1")],[new(0,"motor 1")],[null!]})
            Assert.Throws<ArgumentException>(()=>new IsolatedDescendingProjection(StructureId.ReticularFormation,Primary(),branches));
        Assert.Throws<ArgumentException>(()=>new IsolatedDescendingProjection(StructureId.ReticularFormation,Primary(),
            Enumerable.Range(0,4097).Select(i=>new DescendingPrimaryTarget(0,"other-"+i))));
    }

    [Fact]
    public void ActualFiringEmitsEveryDeclaredBoutonWhilePreservingOriginalCellTrajectoryAndPrimaryOutput()
    {
        using var ordinary=new DeclaredDescendingProjectionTests.Fixture(anatomy:new(StructureId.ReticularFormation,Primary()));
        using var branched=new DeclaredDescendingProjectionTests.Fixture(anatomy:Pair());
        string before=Json(branched.Receiver.Capture());var contacts=branched.Receiver.DescribeMotorContacts();
        Assert.Equal(before,Json(branched.Receiver.Capture()));Assert.Equal(512,contacts.Count);
        Assert.Equal(256,branched.Receiver.DescribePrimaryMotorOutputs().Count);Assert.Equal(512,contacts.Select(c=>c.SourceSynapse).Distinct().Count());
        ordinary.Send();branched.Send();var original=ordinary.Receiver.PublishCompleted();var candidate=branched.Receiver.PublishCompleted();
        var a=DeclaredDescendingProjectionTests.Emissions(original);var b=DeclaredDescendingProjectionTests.Emissions(candidate);
        Assert.NotEmpty(a);Assert.Equal(a.Length*2,b.Length);Assert.Equal(b.Length,b.Select(e=>e.MessageId).Distinct().Count());
        Assert.Equal(ordinary.InputEvidence,branched.InputEvidence);
        Assert.Equal(ordinary.Receiver.Capture().Actual.CellStateJson,branched.Receiver.Capture().Actual.CellStateJson);
        Assert.Equal(a.Select(WithoutIndependentId),b.Where(e=>e.TargetNeuronId=="motor-0").Select(WithoutIndependentId));
        for(int i=0;i<a.Length;i++)
        {
            var primary=b[2*i];var collateral=b[2*i+1];
            Assert.Equal("motor-0",primary.TargetNeuronId);Assert.Equal("motor-1",collateral.TargetNeuronId);
            Assert.Equal(NeuronalEvent(primary),NeuronalEvent(collateral));Assert.NotEqual(primary.SynapseId,collateral.SynapseId);
            foreach(var emitted in new[]{primary,collateral})
            {
                var contact=Assert.Single(contacts,c=>c.SourceNeuron==emitted.SourceNeuronId&&c.TargetNeuron==emitted.TargetNeuronId);
                Assert.Equal(contact.SourceSynapse,emitted.SynapseId);Assert.Equal(contact.Projection,emitted.ProjectionId);
                Assert.False(emitted.IsSyntheticBackground);Assert.False(emitted.IsFeedback);
            }
        }
        Evidence("source",new{Input=ordinary.InputEvidence,Original=original,Candidate=candidate,Contacts=contacts,
            OriginalState=ordinary.Receiver.Capture(),CandidateState=branched.Receiver.Capture(),
            ActualPrimaryEmissions=a.Length,ActualCollateralEmissions=a.Length,
            UpstreamInputPrescribed=true,NumericalTolerance=0,PhysiologyQualified=false,StandingQualified=false});
    }

    [Fact]
    public void SeparateReceptorsReceiveOriginalPrimaryAndCollateralEventsWithoutTargetRewriting()
    {
        var map=Pair();using var f=new DeclaredDescendingProjectionTests.Fixture(anatomy:map);
        var contacts=f.Receiver.DescribeMotorContacts();string source=contacts[0].SourceInstance;
        var route=new SynapticConnection(StructureId.SpinalCordMotor,StableNeuralIdentity.Create("arbor-real-motor-route"),NTEnum.GLUTAMATE,"declared-boutons");
        var output=new RecipientNucleusProjection(f.Receiver,"L",[route],[new(StructureId.SpinalCordMotor,Pool,"L",new Uri("http://127.0.0.1:1"))]);
        var branch=new ReticulospinalMotorBranch(Session,Pool,PairCells());branch.ValidateDeclaration(map,"isolated-arbor-upstream");
        var pool=branch.Bind(contacts,route,new(source,output.Fingerprint,0,.125,[route],StructureId.ReticularFormation));
        f.Send();var frame=output.PublishCompleted();var originalSource=f.Receiver.Capture().Pending!;var packet=Assert.Single(frame.Packets);var receipt=pool.Admit(packet);
        output.Accept(receipt);output.ReleaseSource(frame.Sha256);
        var frames=new List<DescendingMotorFrame>();
        while(pool.HasCompletedWork){var next=pool.PublishCompleted();frames.Add(next);pool.Acknowledge(next.Sha256);}
        var state=pool.Capture();Assert.Equal(2,state.Cells.Count);Assert.True(packet.EventCount>0);
        Assert.Equal(packet.EventCount,state.Cells.Sum(c=>c.Cell.AdmittedEvents));
        Assert.All(state.Cells,c=>{Assert.True(c.Cell.AdmittedEvents>0);Assert.True(c.Cell.DeliveredEvents>0);Assert.False(c.Faulted);});
        Assert.Equal(state.Cells[0].Cell.AdmittedEvents,state.Cells[1].Cell.AdmittedEvents);
        using var doc=JsonDocument.Parse(packet.CanonicalJson);var events=doc.RootElement.GetProperty("Events").EnumerateArray().ToArray();
        foreach(var row in events)
        {
            var original=JsonSerializer.Deserialize<SpikeMessage>(row.GetProperty("OriginalEventJson").GetString()!)!;
            var routed=JsonSerializer.Deserialize<SpikeMessage>(row.GetProperty("RoutedEventJson").GetString()!)!;
            Assert.Equal(original.TargetNeuronId,routed.TargetNeuronId);Assert.Equal(original.SynapseId,routed.SynapseId);
            Assert.Equal(original.TimestampMs,routed.TimestampMs);
        }
        Evidence("contacts",new{Input=f.InputEvidence,OriginalSource=originalSource,Output=frame,Receipt=receipt,MotorFrames=frames,Motor=state,
            UpstreamInputPrescribed=true,PhysiologyQualified=false,StandingQualified=false});
    }

    [Fact]
    public void MissingCollateralRecipientIsRejectedBeforeAnySourceCanRun()
    {
        var cells=PairCells();cells[1]=cells[1] with{Contacts=cells[1].Contacts.Skip(1).ToArray()};
        Assert.Throws<ArgumentException>(()=>new ReticulospinalMotorBranch(Session,Pool,cells).ValidateDeclaration(Pair(),"isolated-arbor-upstream"));
        Assert.Throws<ArgumentException>(()=>new ReticulospinalMotorBranch(Session,Pool,PairCells()).ValidateDeclaration(
            new(StructureId.ReticularFormation,Primary()),"isolated-arbor-upstream"));
    }

    [Fact]
    public void All294DistinctMotorOwnersRequireExplicitCapacityAndTheirCompleteDeclaredArbor()
    {
        var primary=Enumerable.Range(0,256).Select(i=>new DescendingPrimaryTarget(i,"motor-"+i)).ToArray();
        var branches=Enumerable.Range(0,38).Select(i=>new DescendingPrimaryTarget(i,"motor-"+(i+256))).ToArray();
        var map=new IsolatedDescendingProjection(StructureId.ReticularFormation,primary,branches);
        var cells=Enumerable.Range(0,294).Select(i=>Cell(i,[i%256])).ToArray();
        Assert.Throws<ArgumentException>(()=>new ReticulospinalMotorBranch(Session,Pool,cells));
        var branch=new ReticulospinalMotorBranch(Session,Pool,cells,maximumCells:294);branch.ValidateDeclaration(map,"isolated-arbor-upstream");
        using var circuit=new ReticulospinalCircuit("isolated-arbor-upstream","L",1000,.125,.125,.125,
            Path.Combine(Path.GetTempPath(),"recurrent-arbor",Guid.NewGuid().ToString("N")),
            ReticulospinalMotorBranchTests.Catalog(StructureId.VestibularNuclei),ReticulospinalMotorBranchTests.Catalog(StructureId.ReticularFormation),
            ReticulospinalMotorBranchTests.Catalog(StructureId.SpinalCordMotor),NeuralSubstrateSupply.ReferenceBath,
            declaredReticularOutput:map,motorBranch:branch);
        var state=circuit.Motor!.Capture();Assert.Equal(294,state.Cells.Count);Assert.Equal(294,circuit.Motor.OutputIdentities.Count);
        Assert.All(state.Cells,c=>{Assert.Equal(0,c.CompletedSamples);Assert.Empty(c.Emissions);Assert.Equal(0,c.Cell.AdmittedEvents);});
        Assert.Equal(294,circuit.Motor.OutputIdentities.Select(c=>c.Instance).Distinct().Count());
        Evidence("population",new{DeclaredContacts=map.Contacts,branch.Fingerprint,branch.MaximumCells,Motor=state,
            PopulationIsAnatomicallyCalibrated=false,NeuronalTrajectoryAdvanced=false,StandingQualified=false});
    }
}
