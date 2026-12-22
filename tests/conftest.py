import os

os.environ.setdefault(
    "SECRET_KEY",
    "test-only-secret-key-for-ci-not-for-production"
)
