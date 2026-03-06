"""
Print bot performance stats from the memory DB.
Usage: python stats.py
"""

from bot.memory import init_db, get_stats, _conn

init_db()

print("\n=== TWEET HISTORY (last 20) ===")
with _conn() as con:
    rows = con.execute(
        "SELECT posted_at, likes, retweets, replies, score, text FROM tweets ORDER BY posted_at DESC LIMIT 20"
    ).fetchall()

for r in rows:
    print(f"\n[{r['posted_at'][:16]}] ❤️ {r['likes']} 🔁 {r['retweets']} 💬 {r['replies']} score={r['score']:.0f}")
    print(f"  {r['text'][:100]}")

print("\n\n=== PROMPT PERFORMANCE (best first) ===")
for s in get_stats():
    print(f"  avg={s['avg_score']:5.1f}  uses={s['uses']:3d}  {s['prompt'][:80]}")
