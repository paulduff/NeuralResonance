#nullable enable
using System.Diagnostics;

// The diagnostic bridge is single-threaded. This optional recorder owns no
// model references. Timers and allocation counters never provide a time step.
internal enum FeedbackPhase
{
    Other, BodyAdvance, CommandPublish, ReplyWaitAndDecode, ReplyValidation,
    HeadInput, FootInput, VestibularMechanics, VestibularAdvance, SensorySnapshot,
    NucleusAndRouting, NucleusStep, DescendingAdmission, RecurrentAndRouting,
    ReticularStep, SpinalStep, MotorPool, DetailedMotorSample, MotorTransport,
    MuscleClosure, StatusRead, Evidence, Archive, Keepalive
}

internal sealed record FeedbackCostRow(string Phase,long Entries,long Ticks,long ManagedBytes);
internal sealed record FeedbackCostReport(long Frequency,long WallTicks,long ThreadManagedBytes,
    int Gen0Collections,int Gen1Collections,int Gen2Collections,IReadOnlyList<FeedbackCostRow> Phases);

// Partition the wall interval into exclusive slices. A child operation pauses
// the parent bucket. Totals can be reconciled without summing overlapping spans.
internal sealed class NativeFeedbackCost:IDisposable
{
    [ThreadStatic] private static NativeFeedbackCost? _current;
    internal static bool Enabled=>_current is not null;
    internal readonly record struct Reading(long Ticks,long Bytes);
    private readonly Func<Reading> _read;
    private readonly Reading _start;
    private Reading _prior;
    private readonly long[] _entries=new long[Enum.GetValues<FeedbackPhase>().Length];
    private readonly long[] _ticks=new long[Enum.GetValues<FeedbackPhase>().Length];
    private readonly long[] _bytes=new long[Enum.GetValues<FeedbackPhase>().Length];
    private readonly int _gen0=GC.CollectionCount(0),_gen1=GC.CollectionCount(1),_gen2=GC.CollectionCount(2);
    private FeedbackPhase _active=FeedbackPhase.Other;
    private long _next,_token;
    private bool _disposed;
    internal NativeFeedbackCost():this(Read){}
    internal NativeFeedbackCost(Func<Reading> read)
    {
        if(_current is not null)throw new InvalidOperationException("Finish the previous physical interval first.");
        _read=read;_entries[0]=1;
        _start=_prior=read();
        _current=this;
    }
    private static Reading Read()=>new(Stopwatch.GetTimestamp(),GC.GetAllocatedBytesForCurrentThread());

    internal readonly struct Slice:IDisposable
    {
        private readonly NativeFeedbackCost? _owner;
        private readonly FeedbackPhase _parent;
        private readonly long _token,_previous;
        internal Slice(NativeFeedbackCost owner,FeedbackPhase parent,long token,long previous)
        {_owner=owner;_parent=parent;_token=token;_previous=previous;}
        public void Dispose()=>_owner?.Leave(_parent,_token,_previous);
    }
    internal static Slice Enter(FeedbackPhase phase)
    {
        var owner=_current;
        if(owner is null)return default;
        if((uint)phase>=(uint)owner._ticks.Length)throw new ArgumentOutOfRangeException(nameof(phase));
        owner.Account();
        var slice=new Slice(owner,owner._active,checked(++owner._next),owner._token);
        owner._entries[(int)phase]++;
        owner._active=phase;owner._token=owner._next;
        return slice;
    }
    private void Leave(FeedbackPhase parent,long token,long previous)
    {
        if(_current!=this||token!=_token)throw new InvalidOperationException("Out-of-order feedback timing boundary.");
        Account();_active=parent;_token=previous;
    }
    private void Account()
    {
        var now=_read();
        if(now.Ticks<_prior.Ticks||now.Bytes<_prior.Bytes)
            throw new InvalidOperationException("Feedback wall time or owner allocation counter regressed.");
        _ticks[(int)_active]+=now.Ticks-_prior.Ticks;
        _bytes[(int)_active]+=now.Bytes-_prior.Bytes;
        _prior=now;
    }
    internal FeedbackCostReport Finish()
    {
        if(_current!=this||_token!=0)throw new InvalidOperationException("A timing phase is open or this is not the active owner.");
        Account();
        int gen0=GC.CollectionCount(0),gen1=GC.CollectionCount(1),gen2=GC.CollectionCount(2);
        Dispose();
        var rows=Enum.GetValues<FeedbackPhase>().Select(p=>
            new FeedbackCostRow(p.ToString(),_entries[(int)p],_ticks[(int)p],_bytes[(int)p])).ToArray();
        long elapsed=_prior.Ticks-_start.Ticks,allocated=_prior.Bytes-_start.Bytes;
        if(rows.Sum(r=>r.Ticks)!=elapsed||rows.Sum(r=>r.ManagedBytes)!=allocated)
            throw new InvalidOperationException("Incomplete cost accounting.");
        return new(Stopwatch.Frequency,elapsed,allocated,gen0-_gen0,gen1-_gen1,gen2-_gen2,Array.AsReadOnly(rows));
    }
    public void Dispose()
    {
        if(_disposed)return;
        if(_current!=this)throw new InvalidOperationException("The original thread owns this timing interval.");
        _current=null;_disposed=true;
    }
}
