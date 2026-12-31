"""Fail-closed non-local access. No credentials or user claims are logged."""
import os
import re
import ipaddress


def local_host(host):
    if host=='localhost': return True
    try: return ipaddress.ip_address(host or '').is_loopback
    except ValueError: return False


def access_policy(host,app):
    mode=os.getenv('ROBOVAANI_AUTH_MODE','local')
    if local_host(host) and mode=='local': return False
    if mode!='oidc' or not local_host(host) and os.getenv('ROBOVAANI_ALLOW_NONLOCAL')!='1':
        raise ValueError('Non-local access requires explicit opt-in, OIDC authentication and a per-application subject allowlist.')
    if not allowed_subjects(app): raise ValueError('An application access allowlist is required for authenticated access.')
    return True


def allowed_subjects(app):
    return {value.strip() for value in os.getenv('ROBOVAANI_'+app.upper()+'_SUBJECTS','').split(',') if value.strip()}


def auth_ready(host):
    import streamlit as st
    import importlib.util
    if importlib.util.find_spec('authlib') is None: return False
    try:
        config=st.secrets['auth']
        ready=all(isinstance(config.get(k),str) and config[k] for k in ('cookie_secret','redirect_uri','client_id','client_secret','server_metadata_url'))
        return ready and len(config['cookie_secret'])>=32 and (local_host(host) or config['redirect_uri'].startswith('https://') and config['server_metadata_url'].startswith('https://'))
    except (KeyError,ValueError,FileNotFoundError): return False


def require_access(app):
    import streamlit as st
    try: required=access_policy(st.get_option('server.address'),app)
    except ValueError as exc: st.error(str(exc));st.stop()
    if not required: return None
    if not auth_ready(st.get_option('server.address')):
        st.error('Authentication is required but has not been configured.');st.stop()
    if not st.user.is_logged_in:
        st.info('Sign in to access this application.')
        if st.button('Sign in',key='oidc_login'): st.login()
        st.stop()
    subject=st.user.get('sub')
    if not subject or subject not in allowed_subjects(app):
        st.error('This account is not permitted to access this application.');st.stop()
    return subject


def safe_error(error):
    text=str(error)
    text=re.sub(r'https?://\S+','[service endpoint]',text)
    text=re.sub(r'[A-Za-z]:[\\/][^\r\n,;]+|(?<![\w:])/[^\s,;]+','[local path]',text)
    return text[:800]
