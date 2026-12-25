using System.Text.Json;
using Xunit;

namespace Pulse.Tests;

public class ConformanceTests
{
    private static readonly JsonElement V = Load();

    private static JsonElement Load()
    {
        var dir = AppContext.BaseDirectory;
        while (dir is not null && !File.Exists(Path.Combine(dir, "conformance", "vectors.json")))
            dir = Directory.GetParent(dir)?.FullName;
        if (dir is null) throw new FileNotFoundException("conformance/vectors.json");
        return JsonDocument.Parse(File.ReadAllText(Path.Combine(dir, "conformance", "vectors.json")))
            .RootElement.Clone();
    }

    [Fact]
    public void ReorderMatches()
    {
        var buf = new ReorderBuffer(1);
        var arrivals = V.GetProperty("arrivals").EnumerateArray().Select(x => x.GetInt32()).ToArray();
        var delivered = V.GetProperty("delivered_per_arrival").EnumerateArray().ToArray();
        for (var i = 0; i < arrivals.Length; i++)
        {
            var got = buf.Receive(arrivals[i]);
            var want = delivered[i].EnumerateArray().Select(x => x.GetInt32()).ToList();
            Assert.Equal(want, got);
        }
    }

    [Fact]
    public void UnreadMatches()
    {
        var ut = new UnreadTracker();
        var results = V.GetProperty("unread_results").EnumerateArray().Select(x => x.GetInt32()).ToArray();
        var idx = 0;
        foreach (var op in V.GetProperty("unread_ops").EnumerateArray())
        {
            var user = op.GetProperty("user").GetString()!;
            var channel = op.GetProperty("channel").GetString()!;
            if (op.GetProperty("op").GetString() == "mark_read")
                ut.MarkRead(user, channel, op.GetProperty("seq").GetInt32());
            else
                Assert.Equal(results[idx++], ut.Unread(user, channel, op.GetProperty("head").GetInt32()));
        }
    }
}
