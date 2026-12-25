package com.pulse;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.pulse.Pulse.ReorderBuffer;
import com.pulse.Pulse.UnreadTracker;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.jupiter.api.Test;

class ConformanceTest {

    private static JSONObject vectors() throws IOException {
        Path dir = Paths.get("").toAbsolutePath();
        while (dir != null && !Files.exists(dir.resolve("conformance/vectors.json"))) {
            dir = dir.getParent();
        }
        if (dir == null) throw new IOException("conformance/vectors.json not found");
        return new JSONObject(Files.readString(dir.resolve("conformance/vectors.json")));
    }

    @Test
    void reorderMatches() throws IOException {
        JSONObject v = vectors();
        ReorderBuffer buf = new ReorderBuffer(1);
        JSONArray arrivals = v.getJSONArray("arrivals");
        JSONArray delivered = v.getJSONArray("delivered_per_arrival");
        for (int i = 0; i < arrivals.length(); i++) {
            List<Integer> got = buf.receive(arrivals.getInt(i));
            JSONArray want = delivered.getJSONArray(i);
            List<Integer> wantList = new ArrayList<>();
            for (int j = 0; j < want.length(); j++) wantList.add(want.getInt(j));
            assertEquals(wantList, got, "arrival " + i);
        }
    }

    @Test
    void unreadMatches() throws IOException {
        JSONObject v = vectors();
        UnreadTracker ut = new UnreadTracker();
        JSONArray results = v.getJSONArray("unread_results");
        JSONArray ops = v.getJSONArray("unread_ops");
        int idx = 0;
        for (int i = 0; i < ops.length(); i++) {
            JSONObject op = ops.getJSONObject(i);
            if (op.getString("op").equals("mark_read")) {
                ut.markRead(op.getString("user"), op.getString("channel"), op.getInt("seq"));
            } else {
                int got = ut.unread(op.getString("user"), op.getString("channel"), op.getInt("head"));
                assertEquals(results.getInt(idx++), got, "unread " + (idx - 1));
            }
        }
    }
}
