"""Fixture dùng chung: App chạy trong bộ nhớ với Bedrock và S3 giả."""

import pytest

from app.ai import AI
from app.handler import App
from app.store import MemoryStore
from tests.fakes import FakeBedrock, FakeFiles


@pytest.fixture
def ctx():
    store = MemoryStore()
    bedrock = FakeBedrock()
    app = App(store, AI(store, client=bedrock), files_mod=FakeFiles())
    return app, bedrock
