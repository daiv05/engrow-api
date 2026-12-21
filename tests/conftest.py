import os

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-the-suite-0123456789")
os.environ.setdefault("ADMIN_SECRET_KEY", "test-admin-secret-key-0123456789")
os.environ.setdefault("SUPERADMIN_PASSWORD", "test-superadmin-password")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.dependencies import get_db
from app.database import Base
from app.core.rate_limit import limiter
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_engrow.db"


@pytest.fixture()
def client():
    limiter.reset()
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    testing_session_local = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()
