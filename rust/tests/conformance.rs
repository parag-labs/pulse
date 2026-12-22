use pulse::{ReorderBuffer, UnreadTracker};
use serde_json::Value;
use std::fs;
use std::path::Path;

#[test]
fn conformance() {
    let p = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("..")
        .join("conformance")
        .join("vectors.json");
    let v: Value = serde_json::from_str(&fs::read_to_string(p).unwrap()).unwrap();

    let mut buf = ReorderBuffer::new(1);
    let arrivals = v["arrivals"].as_array().unwrap();
    let delivered = v["delivered_per_arrival"].as_array().unwrap();
    for (i, seq) in arrivals.iter().enumerate() {
        let got = buf.receive(seq.as_i64().unwrap());
        let want: Vec<i64> = delivered[i]
            .as_array()
            .unwrap()
            .iter()
            .map(|x| x.as_i64().unwrap())
            .collect();
        assert_eq!(got, want, "arrival {i}");
    }

    let mut ut = UnreadTracker::new();
    let mut idx = 0;
    let results = v["unread_results"].as_array().unwrap();
    for op in v["unread_ops"].as_array().unwrap() {
        let kind = op["op"].as_str().unwrap();
        let user = op["user"].as_str().unwrap();
        let channel = op["channel"].as_str().unwrap();
        if kind == "mark_read" {
            ut.mark_read(user, channel, op["seq"].as_i64().unwrap());
        } else {
            let got = ut.unread(user, channel, op["head"].as_i64().unwrap());
            assert_eq!(got, results[idx].as_i64().unwrap(), "unread {idx}");
            idx += 1;
        }
    }
}
