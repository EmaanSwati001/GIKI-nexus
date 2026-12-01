"""Tests for the in-memory rate limiter."""

import unittest

from backend.app.core.config import settings
from backend.app.core.rate_limit import SlidingWindowLimiter, bucket_for


class TestSlidingWindowLimiter(unittest.TestCase):
    def test_allows_up_to_limit_then_blocks(self):
        limiter = SlidingWindowLimiter(window_seconds=60)
        for i in range(3):
            self.assertIsNone(limiter.hit("b", "1.2.3.4", limit=3, now=100.0 + i))
        retry = limiter.hit("b", "1.2.3.4", limit=3, now=103.0)
        self.assertIsNotNone(retry)
        self.assertGreaterEqual(retry, 1)

    def test_window_slides(self):
        limiter = SlidingWindowLimiter(window_seconds=60)
        limiter.hit("b", "c", limit=1, now=0.0)
        self.assertIsNotNone(limiter.hit("b", "c", limit=1, now=30.0))
        self.assertIsNone(limiter.hit("b", "c", limit=1, now=61.0))

    def test_clients_and_buckets_are_independent(self):
        limiter = SlidingWindowLimiter(window_seconds=60)
        limiter.hit("b", "client-a", limit=1, now=0.0)
        self.assertIsNone(limiter.hit("b", "client-b", limit=1, now=0.0))
        self.assertIsNone(limiter.hit("other", "client-a", limit=1, now=0.0))


class TestBucketFor(unittest.TestCase):
    def test_bucket_mapping(self):
        p = settings.API_V1_PREFIX
        self.assertEqual(bucket_for("POST", f"{p}/assistant/ask")[0], "assistant")
        self.assertEqual(bucket_for("POST", f"{p}/auth/google")[0], "auth")
        self.assertEqual(bucket_for("POST", f"{p}/teammates/profiles")[0], "write")
        self.assertEqual(bucket_for("DELETE", f"{p}/teammates/projects/x")[0], "write")
        self.assertIsNone(bucket_for("GET", f"{p}/teammates/projects"))
        self.assertIsNone(bucket_for("GET", f"{p}/courses"))


if __name__ == "__main__":
    unittest.main()
