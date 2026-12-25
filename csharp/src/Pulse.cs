namespace Pulse;

/// <summary>
/// Pulse: real-time collaboration primitives — per-channel message ordering (sequence
/// assignment and a reorder buffer) and per-user unread counters. Integer sequence
/// arithmetic, so every language port agrees byte-for-byte (see conformance/).
/// </summary>
public sealed class Channel
{
    private int _nextSeq = 1;
    public int Append() => _nextSeq++;
    public int HeadSeq => _nextSeq - 1;
}

public sealed class ReorderBuffer
{
    private int _expected;
    private readonly HashSet<int> _pending = new();
    private readonly HashSet<int> _delivered = new();

    public ReorderBuffer(int startSeq = 1) => _expected = startSeq;

    public List<int> Receive(int seq)
    {
        var delivered = new List<int>();
        if (seq < _expected || _delivered.Contains(seq)) return delivered;
        _pending.Add(seq);
        while (_pending.Remove(_expected))
        {
            _delivered.Add(_expected);
            delivered.Add(_expected);
            _expected++;
        }
        return delivered;
    }

    public int Expected => _expected;
    public bool Gap => _pending.Count > 0;
}

public sealed class UnreadTracker
{
    private readonly Dictionary<(string, string), int> _lastRead = new();

    public int Unread(string user, string channel, int headSeq)
    {
        var last = _lastRead.GetValueOrDefault((user, channel), 0);
        return Math.Max(0, headSeq - last);
    }

    public void MarkRead(string user, string channel, int upToSeq)
    {
        var key = (user, channel);
        _lastRead[key] = Math.Max(_lastRead.GetValueOrDefault(key, 0), upToSeq);
    }

    public int TotalUnread(string user, IReadOnlyDictionary<string, int> heads) =>
        heads.Sum(kv => Unread(user, kv.Key, kv.Value));
}
