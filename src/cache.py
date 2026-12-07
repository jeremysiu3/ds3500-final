import json
import logging

import fakeredis

logger = logging.getLogger(__name__)


class AnalysisCache:
    def __init__(self, ttl=300):
        self.client = fakeredis.FakeRedis(decode_responses=True)
        self.ttl = ttl

    def make_key(self, feature, params):
        """Build a key from the feature and every non-None param, sorted by name."""
        parts = []
        for name in sorted(params):
            value = params[name]
            if value is None:
                continue
            if isinstance(value, list):
                value = ",".join(sorted(str(v) for v in value))
            parts.append(f"{name}={value}")
        return f"{feature}:" + ":".join(parts)

    def get(self, feature, params):
        """Return the cached response dictionary, or None."""
        key = self.make_key(feature, params)
        value = self.client.get(key)
        if value is None:
            logger.info(f"Cache MISS: {key}")
            return None
        logger.info(f"Cache HIT: {key}")
        return json.loads(value)

    def set(self, feature, params, response):
        """Cache the response dictionary for ttl seconds."""
        key = self.make_key(feature, params)
        self.client.set(key, json.dumps(response), ex=self.ttl)
        logger.debug(f"Cached result: {key}")

    def invalidate(self):
        """Remove every cached analysis result."""
        self.client.flushdb()
        logger.info("Invalidated analysis cache")
