# Benchmarks

Measured on this machine, reproducible: `python bench/benchmark.py`.

## Reorder buffer throughput

500,000 messages arriving locally shuffled (each within a few positions of its true
place, like real network reordering), delivered in order:

| Metric | Value |
|--------|------:|
| Arrivals | 500,000 |
| Delivered in order | 500,000 |
| Throughput | ~1,200,000 arrivals/sec |

Each arrival is a set insert and, when it fills the expected slot, a short drain loop.
The total drain work is bounded by the number of messages (each is delivered once), so
throughput is linear in the arrival count regardless of how shuffled they are — the
buffer never does more than O(1) amortized work per message.

## Unread lookups

| Metric | Value |
|--------|------:|
| Lookups | 1,000,000 |
| Throughput | ~2,250,000 lookups/sec |

An unread count is one hash-map lookup and a subtraction — the number that a client
polls constantly to render channel badges, so it needs to be cheap. It is.

## Reading these together

Both hot paths — ordering incoming messages and computing unread badges — are O(1) per
operation and run in the low millions per second in pure Python. That's the right shape
for a fan-out system: the per-message and per-render costs are trivial, so the system
scales with connection count and message rate, not with per-operation overhead. The
compiled ports are several times faster again.
