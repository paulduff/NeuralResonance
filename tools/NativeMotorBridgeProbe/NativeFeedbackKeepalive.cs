#nullable enable
using System.Text;
using System.Text.Json;
using NeuralResonanceEngine.Shared.Contracts;

// Wall time maintains only the isolated native file connection. An inspection
// must preserve the exact physical/head endpoint; it never advances model time.
internal sealed class NativeFeedbackKeepalive : IDisposable
{
    internal const string Version="native-feedback-read-only-keepalive-v1";
    private readonly NativeArticulatedBody _body;
    private readonly NativeArticulatedHeadInput _head;
    private readonly PhysicalSampleClock _clock;
    private readonly TimeProvider _wall;
    private readonly TimeSpan _interval;
    private readonly StreamWriter _journal;
    private readonly int _owner=Environment.CurrentManagedThreadId;
    private long _last;
    private bool _disposed;
    internal long InspectionCount { get; private set; }
    internal string? Failure { get; private set; }
    internal string Fingerprint { get; }

    internal NativeFeedbackKeepalive(NativeArticulatedBody body,NativeArticulatedHeadInput head,PhysicalSampleClock clock,
        TimeSpan interval,string journalPath,TimeProvider? wall=null)
    {
        ArgumentNullException.ThrowIfNull(body);ArgumentNullException.ThrowIfNull(head);ArgumentNullException.ThrowIfNull(clock);
        if(!head.Owns(body,clock)||body.Faulted||head.Failure is not null||head.Last is null||
            head.Last.PhysicsStep!=body.CompletedPhysicsStep||interval<=TimeSpan.Zero||interval>TimeSpan.FromMinutes(1)||
            !Path.IsPathFullyQualified(journalPath))
            throw new ArgumentException("Bind a read-only keepalive to the same acknowledged native/head owners, with a positive interval no longer than one minute.");
        _body=body;_head=head;_clock=clock;_interval=interval;_wall=wall??TimeProvider.System;_last=_wall.GetTimestamp();
        Fingerprint=VestibularProjectionOutbox.Hash(JsonSerializer.Serialize(new{Version,Body=body.Fingerprint,Head=head.Fingerprint,
            Clock=clock.Fingerprint,IntervalTicks=interval.Ticks}));
        _journal=new(new FileStream(journalPath,FileMode.CreateNew,FileAccess.Write,FileShare.Read),new UTF8Encoding(false,true)){AutoFlush=true};
    }
    internal bool Owns(NativeArticulatedBody body,NativeArticulatedHeadInput head,PhysicalSampleClock clock)=>
        !_disposed&&ReferenceEquals(body,_body)&&ReferenceEquals(head,_head)&&clock.Fingerprint==_clock.Fingerprint;

    internal bool InspectIfDue()
    {
        Healthy();long now=_wall.GetTimestamp();var elapsed=_wall.GetElapsedTime(_last,now);
        if(elapsed<TimeSpan.Zero)throw new InvalidOperationException("The keepalive wall clock went backwards.");
        if(elapsed<_interval)return false;
        using var inspection=NativeFeedbackCost.Enter(FeedbackPhase.Keepalive);
        var before=_body.Last;var observed=_head.Last;
        try
        {
            if(observed is null||observed.PhysicsStep!=before.physicsStep)throw new InvalidOperationException("Acknowledge the actual head endpoint before inspecting it.");
            _body.CaptureGeometry();var after=_body.Last;
            if(after.operation!="inspect"||after.sequence!=checked(before.sequence+1)||after.physicsStep!=before.physicsStep||
                after.physicalTimeMs!=before.physicalTimeMs||after.physicsStepMs!=before.physicsStepMs||
                after.bodyFingerprint!=before.bodyFingerprint||after.plantFingerprint!=before.plantFingerprint||
                after.geometryJson!=before.geometryJson||after.stateHash!=before.stateHash||after.stateJson!=before.stateJson||
                after.observationsHash!=before.observationsHash||after.observationsJson!=before.observationsJson||
                after.lastAppliedEffortId!=before.lastAppliedEffortId||after.applicationsJson!=before.applicationsJson||
                after.mechanicsDiagnosticJson!=before.mechanicsDiagnosticJson||after.paused!=before.paused||
                after.isolated!=before.isolated||after.connected!=before.connected||
                JsonSerializer.Serialize(after.paths,NativeArticulatedBody.Json)!=JsonSerializer.Serialize(before.paths,NativeArticulatedBody.Json)||
                !ReferenceEquals(observed,_head.ReadAcknowledgedEndpoint()))
                throw new InvalidOperationException("Read-only keepalive changed the original native/head endpoint.");
            long ordinal=checked(InspectionCount+1);
            _journal.WriteLine(JsonSerializer.Serialize(new{Version,Fingerprint,Ordinal=ordinal,ElapsedWallSeconds=elapsed.TotalSeconds,
                BeforeJson=JsonSerializer.Serialize(before,NativeArticulatedBody.Json),AfterJson=JsonSerializer.Serialize(after,NativeArticulatedBody.Json),
                Head=observed,EndpointUnchanged=true,CommandResent=false}));
            InspectionCount=ordinal;_last=_wall.GetTimestamp();return true;
        }
        catch(Exception error)
        {
            Failure=error.ToString();
            _journal.WriteLine(JsonSerializer.Serialize(new{Version,Fingerprint,Failure,InspectionCount,
                BeforeJson=JsonSerializer.Serialize(before,NativeArticulatedBody.Json),
                LastAcknowledgedJson=JsonSerializer.Serialize(_body.Last,NativeArticulatedBody.Json),CommandResent=false}));
            throw;
        }
    }
    private void Healthy()
    {
        if(Environment.CurrentManagedThreadId!=_owner)throw new InvalidOperationException("The original body thread owns its keepalive.");
        ObjectDisposedException.ThrowIf(_disposed,this);
        if(Failure is not null)throw new InvalidOperationException("Keepalive failed; preserve the original prefix without retrying a native request.");
    }
    public void Dispose(){if(_disposed)return;_journal.Dispose();_disposed=true;}
}
