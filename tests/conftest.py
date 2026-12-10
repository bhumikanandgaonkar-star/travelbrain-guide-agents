"""Shared pytest fixtures for mocked API and graph tests."""

import pytest
from fastapi.testclient import TestClient

from app import app
from src.graph.state import initial_state


@pytest.fixture
def client():
    """FastAPI TestClient for HTTP endpoint tests."""

    return TestClient(app)


@pytest.fixture
def sample_state():
    """Fresh TravelState for testing individual graph nodes."""

    return initial_state("Mumbai to Goa, 3 days, budget 30000 INR")
