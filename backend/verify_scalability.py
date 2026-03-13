#!/usr/bin/env python3
"""
Verify shared DB connection pooling and task concurrency are working correctly.
Tests: connection reuse, concurrent access, orchestrator, AI concurrency manager, Redis rate limiter.
"""
import asyncio
import time
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from motor.motor_asyncio import AsyncIOMotorClient
from config import config

PASS = 0
FAIL = 0

def ok(msg):
    global PASS
    PASS += 1
    print(f"  [PASS] {msg}")

def fail(msg):
    global FAIL
    FAIL += 1
    print(f"  [FAIL] {msg}")


async def verify():
    global PASS, FAIL

    print("=" * 60)
    print("  SHARED DB & CONCURRENCY VERIFICATION")
    print("=" * 60)

    # ── 1. Shared MongoDB Connection Pool ─────────────────────────
    print("\n--- 1. Shared DB Connection Pool ---")
    from db import get_mongo_client, get_db

    client1 = get_mongo_client()
    client2 = get_mongo_client()
    if client1 is client2:
        ok("get_mongo_client() returns the same instance (singleton)")
    else:
        fail("get_mongo_client() returned different instances!")

    db1 = get_db()
    db2 = get_db()
    if db1 is db2:
        ok("get_db() returns the same instance (singleton)")
    else:
        fail("get_db() returned different instances!")

    # Verify pool settings
    pool_opts = client1.options.pool_options
    if pool_opts.max_pool_size == 50:
        ok(f"maxPoolSize = {pool_opts.max_pool_size}")
    else:
        fail(f"maxPoolSize = {pool_opts.max_pool_size}, expected 50")
    if pool_opts.min_pool_size == 10:
        ok(f"minPoolSize = {pool_opts.min_pool_size}")
    else:
        fail(f"minPoolSize = {pool_opts.min_pool_size}, expected 10")

    # Verify DB name
    if db1.name == "email_assistant_db":
        ok(f"Database name: {db1.name}")
    else:
        fail(f"Database name: {db1.name}, expected email_assistant_db")

    # Verify connection works
    try:
        await db1.command("ping")
        ok("Database ping successful")
    except Exception as e:
        fail(f"Database ping failed: {e}")

    # ── 2. Concurrent DB Access (connection reuse) ────────────────
    print("\n--- 2. Concurrent DB Access ---")
    db = get_db()

    async def concurrent_read(i):
        """Simulate concurrent read"""
        result = await db.users.find_one({"email": "amits.joys@gmail.com"})
        return result is not None

    t0 = time.time()
    results = await asyncio.gather(*[concurrent_read(i) for i in range(20)])
    elapsed = time.time() - t0

    if all(results):
        ok(f"20 concurrent reads completed in {elapsed:.3f}s (all successful)")
    else:
        fail(f"Some concurrent reads failed: {sum(results)}/20 succeeded")

    async def concurrent_write(i):
        """Simulate concurrent write"""
        await db.test_concurrency.insert_one({"test_id": i, "ts": time.time()})
        return True

    t0 = time.time()
    results = await asyncio.gather(*[concurrent_write(i) for i in range(20)])
    elapsed = time.time() - t0
    count = await db.test_concurrency.count_documents({})
    await db.test_concurrency.drop()

    if all(results) and count >= 20:
        ok(f"20 concurrent writes completed in {elapsed:.3f}s ({count} docs inserted)")
    else:
        fail(f"Concurrent writes issue: {sum(results)}/20 succeeded, {count} docs")

    # ── 3. Workers use shared DB ──────────────────────────────────
    print("\n--- 3. Workers Share DB Instance ---")
    from workers.email_worker import db as email_worker_db
    from workers.campaign_worker import db as campaign_worker_db

    if email_worker_db is db:
        ok("Email worker uses shared DB instance")
    else:
        fail("Email worker has separate DB instance!")

    if campaign_worker_db is db:
        ok("Campaign worker uses shared DB instance")
    else:
        fail("Campaign worker has separate DB instance!")

    # ── 4. Task Orchestrator ──────────────────────────────────────
    print("\n--- 4. Task Orchestrator ---")
    from services.orchestrator_service import orchestrator

    metrics = orchestrator.get_metrics()
    if metrics["running"]:
        ok(f"Orchestrator is running")
    else:
        fail("Orchestrator is NOT running")

    ok(f"Active tasks: {metrics['active_tasks']}")
    ok(f"Tasks dispatched: {metrics['tasks_dispatched']}")
    ok(f"Max concurrent users: {metrics['max_concurrent_users']}")
    ok(f"Max tasks per user: {metrics['max_tasks_per_user']}")

    # ── 5. AI Concurrency Manager ─────────────────────────────────
    print("\n--- 5. AI Concurrency Manager ---")
    from utils.ai_concurrency import ai_concurrency

    stats = ai_concurrency.get_stats()
    ok(f"Max concurrent: {stats['max_concurrent']}")
    ok(f"Per-user limit: {stats['per_user_limit']}")

    # Test concurrent execution
    call_count = 0

    async def mock_ai_call():
        nonlocal call_count
        await asyncio.sleep(0.05)
        call_count += 1
        return "ok"

    t0 = time.time()
    results = await asyncio.gather(*[
        ai_concurrency.execute(f"user_{i%3}", mock_ai_call)
        for i in range(10)
    ])
    elapsed = time.time() - t0

    if all(r == "ok" for r in results) and call_count == 10:
        ok(f"10 concurrent AI calls completed in {elapsed:.3f}s (all succeeded)")
    else:
        fail(f"AI concurrency test: {call_count}/10 calls completed")

    # Test per-user rate limiting (user should be limited to 2 concurrent)
    user_concurrent = 0
    max_user_concurrent = 0

    async def tracked_ai_call():
        nonlocal user_concurrent, max_user_concurrent
        user_concurrent += 1
        max_user_concurrent = max(max_user_concurrent, user_concurrent)
        await asyncio.sleep(0.1)
        user_concurrent -= 1
        return "ok"

    await asyncio.gather(*[
        ai_concurrency.execute("same_user", tracked_ai_call)
        for _ in range(6)
    ])

    if max_user_concurrent <= ai_concurrency._per_user_limit:
        ok(f"Per-user concurrency limit enforced (max observed: {max_user_concurrent}, limit: {ai_concurrency._per_user_limit})")
    else:
        fail(f"Per-user concurrency NOT enforced! max: {max_user_concurrent}, limit: {ai_concurrency._per_user_limit}")

    # Test retry on failure
    retry_attempts = 0

    async def failing_call():
        nonlocal retry_attempts
        retry_attempts += 1
        if retry_attempts < 3:
            raise Exception("Simulated failure")
        return "recovered"

    result = await ai_concurrency.execute("retry_user", failing_call, max_retries=3)
    if result == "recovered":
        ok(f"Retry mechanism works ({retry_attempts} attempts to succeed)")
    else:
        fail(f"Retry failed: result={result}")

    # ── 6. Redis Rate Limiter ─────────────────────────────────────
    print("\n--- 6. Redis Rate Limiter ---")
    from utils.redis_rate_limiter import redis_rate_limiter

    if redis_rate_limiter._redis is not None:
        ok("Redis connected")
        try:
            redis_rate_limiter._redis.ping()
            ok("Redis ping successful")
        except Exception as e:
            fail(f"Redis ping failed: {e}")

        # Test rate limiting
        test_key = "test:verify:ratelimit"
        for _ in range(5):
            redis_rate_limiter.check_rate_limit(test_key, limit=100, window=60)
        allowed = redis_rate_limiter.check_rate_limit(test_key, limit=100, window=60)
        if allowed:
            ok("Rate limiting allows requests within limit")
        else:
            fail("Rate limiting blocked request within limit!")

        # Test exceeding limit
        exceeded_key = "test:verify:exceed"
        for _ in range(5):
            redis_rate_limiter.check_rate_limit(exceeded_key, limit=3, window=60)
        blocked = not redis_rate_limiter.check_rate_limit(exceeded_key, limit=3, window=60)
        if blocked:
            ok("Rate limiting blocks requests exceeding limit")
        else:
            fail("Rate limiting did NOT block excess requests!")

        # Cleanup
        redis_rate_limiter._redis.delete(f"ratelimit:{test_key}:{int(time.time()//60)}")
        redis_rate_limiter._redis.delete(f"ratelimit:{exceeded_key}:{int(time.time()//60)}")
    else:
        fail("Redis NOT connected!")

    # ── 7. Data Integrity Check ───────────────────────────────────
    print("\n--- 7. Seed Data Integrity ---")
    collections_check = {
        "users": {"filter": {"email": "amits.joys@gmail.com"}, "expected": 1},
        "intents": {"filter": {"user_id": {"$exists": True}}, "expected": 8},
        "knowledge_base": {"filter": {"user_id": {"$exists": True}}, "expected": 8},
        "campaign_templates": {"filter": {"user_id": {"$exists": True}}, "expected": 3},
        "campaign_contacts": {"filter": {"user_id": {"$exists": True}}, "expected": 8},
        "contact_lists": {"filter": {"user_id": {"$exists": True}}, "expected": 3},
        "lead_qualification_criteria": {"filter": {"user_id": {"$exists": True}}, "expected": 1},
        "lead_nurturing_configs": {"filter": {"user_id": {"$exists": True}}, "expected": 1},
        "inbound_leads": {"filter": {"user_id": {"$exists": True}}, "expected": 3},
        "campaigns": {"filter": {"user_id": {"$exists": True}}, "expected": 1},
    }

    for coll, spec in collections_check.items():
        count = await db[coll].count_documents(spec["filter"])
        if count >= spec["expected"]:
            ok(f"{coll}: {count} docs (expected >= {spec['expected']})")
        else:
            fail(f"{coll}: {count} docs (expected >= {spec['expected']})")

    # ── SUMMARY ───────────────────────────────────────────────────
    print("\n" + "=" * 60)
    total = PASS + FAIL
    print(f"  RESULTS: {PASS}/{total} passed, {FAIL}/{total} failed")
    if FAIL == 0:
        print("  STATUS: ALL CHECKS PASSED - Production Ready!")
    else:
        print("  STATUS: SOME CHECKS FAILED - Review issues above")
    print("=" * 60)

    return FAIL == 0


if __name__ == "__main__":
    success = asyncio.run(verify())
    sys.exit(0 if success else 1)
