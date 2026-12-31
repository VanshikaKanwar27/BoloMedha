"""Offline setup tests only: no tunnel creation, identity-provider calls or publishing."""
from pathlib import Path
import sys
import pytest
from app_security import access_policy
from beta_security import SecurityError

@pytest.fixture
def beta_env(monkeypatch):
    for key,value in dict(ROBOVAANI_DEPLOYMENT_MODE='beta',ROBOVAANI_AUTH_MODE='oidc',ROBOVAANI_ALLOW_NONLOCAL='1',ROBOVAANI_STUDENT_SUBJECTS='approved-test-subject').items():
        monkeypatch.setenv(key,value)

@pytest.mark.parametrize('host',['0.0.0.0','::','192.168.1.5',None])
def test_cloudflare_beta_rejects_nonloopback_streamlit(beta_env,host):
    with pytest.raises(SecurityError,match='loopback'):access_policy(host,'student')

@pytest.mark.parametrize('host',['127.0.0.1','::1','localhost'])
def test_cloudflare_beta_loopback_still_requires_auth(beta_env,host):
    assert access_policy(host,'student') is True

def test_auth_dependency_is_installed_in_existing_isolated_runtime():
    import authlib,joserfc,streamlit
    from authlib.integrations.starlette_client import OAuth
    import streamlit.web.server.starlette.starlette_auth_routes
    assert OAuth and joserfc
    assert streamlit.__version__=='1.65.0'
    assert Path(authlib.__file__).is_relative_to(Path(sys.prefix))
