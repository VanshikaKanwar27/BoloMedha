"""Single-process restricted-beta boundaries. Never stores prompts or recordings."""
from collections import deque
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import ipaddress
import os
from threading import RLock
import time
from urllib.parse import urlparse


class SecurityError(RuntimeError):
    """Messages are fixed, public-safe operator/user guidance."""


_principal=ContextVar('bolomedha_verified_principal',default=None)
_expiry=ContextVar('bolomedha_principal_expiry',default=None)


def beta_enabled():
    mode=os.getenv('ROBOVAANI_DEPLOYMENT_MODE','local')
    if mode not in ('local','beta'):raise SecurityError('Unknown deployment mode; startup refused.')
    return mode=='beta'


def integer_setting(name,default,maximum):
    raw=os.getenv(name,str(default))
    if not raw.isdecimal() or not 1<=int(raw)<=maximum:
        raise SecurityError('Invalid bounded beta security setting; startup refused.')
    return int(raw)


def https_url(value):
    try:
        parsed=urlparse(value)
        return bool(parsed.scheme=='https' and parsed.hostname and not parsed.username and not parsed.password
                    and not parsed.query and not parsed.fragment)
    except ValueError:return False


def validate_beta_runtime(settings,options):
    if not beta_enabled():return
    public=os.getenv('ROBOVAANI_BETA_PUBLIC_URL','')
    if not https_url(public) or urlparse(public).path not in ('','/'):
        raise SecurityError('Beta requires an HTTPS public origin.')
    if not https_url(os.getenv('ROBOVAANI_OIDC_ISSUER','')):
        raise SecurityError('Beta requires the exact HTTPS OIDC issuer.')
    if os.getenv('ROBOVAANI_BETA_INGRESS_AUTHENTICATED')!='1':
        raise SecurityError('Configure authenticated HTTPS ingress for every HTTP/WebSocket/media route before beta startup.')
    if os.getenv('WEB_CONCURRENCY','1')!='1':
        raise SecurityError('This beta limiter supports one application process only.')
    if any(options.get(k) is not True for k in ('server.enableCORS','server.enableXsrfProtection')) or options.get('server.enableStaticServing') is not False:
        raise SecurityError('Beta requires CORS/XSRF protection and disabled static-file serving.')
    if not 0<int(options.get('server.maxUploadSize',0))<=10 or not 0<int(options.get('server.disconnectedSessionTTL',0))<=60:
        raise SecurityError('Beta requires bounded uploads and disconnected-session retention.')
    if urlparse(settings.ollama_url).hostname not in ('localhost','127.0.0.1','::1'):
        raise SecurityError('Beta Ollama must remain on loopback.')
    if max(settings.answer_timeout,settings.chapter_timeout,settings.ollama_queue_timeout)>180:
        raise SecurityError('Beta inference timeouts must not exceed 180 seconds.')
    if os.getenv('OLLAMA_DEBUG','').casefold() in ('1','true'):
        raise SecurityError('Disable inference debug logging before beta startup.')
    configured=os.getenv('OLLAMA_HOST','').strip()
    if configured:
        host=urlparse(configured if '://' in configured else 'http://'+configured).hostname
        if host not in ('localhost','127.0.0.1','::1'):
            raise SecurityError('OLLAMA_HOST must bind only to loopback.')
    integer_setting('ROBOVAANI_BETA_REQUESTS_PER_MINUTE',6,60)
    integer_setting('ROBOVAANI_BETA_CALLS_PER_MINUTE',20,120)
    integer_setting('ROBOVAANI_BETA_IDLE_SECONDS',1800,3600)


def verify_ollama_listener(settings):
    """Refuse an observed wildcard/LAN listener; ingress/firewall review is separate."""
    if not beta_enabled():return
    import psutil
    port=urlparse(settings.ollama_url).port or 11434
    try:
        connections=psutil.net_connections(kind='tcp')
    except (psutil.Error,OSError):
        raise SecurityError('Cannot verify inference listener isolation; beta startup refused.') from None
    for item in connections:
        if item.status==psutil.CONN_LISTEN and item.laddr and item.laddr.port==port:
            try:private=ipaddress.ip_address(item.laddr.ip).is_loopback
            except ValueError:private=False
            if not private:raise SecurityError('An inference port is listening outside loopback; beta startup refused.')


def clear_identity():
    _principal.set(None);_expiry.set(None)


def bind_session(state,subject,issuer='',expires=None,now=None):
    now=time.time() if now is None else now
    owner=hashlib.sha256((issuer+'\0'+subject).encode()).hexdigest()
    previous=state.get('_security_binding',{})
    idle=integer_setting('ROBOVAANI_BETA_IDLE_SECONDS',1800,3600) if beta_enabled() else 1800
    if previous.get('owner')!=owner or now-previous.get('touched',0)>=idle:
        state.clear()
    state['_security_owner']=owner
    state['_security_binding']=dict(owner=owner,touched=now,expires=expires)
    _principal.set(owner);_expiry.set(expires)
    return owner


def session_expired(state,now=None):
    now=time.time() if now is None else now
    binding=state.get('_security_binding')
    return bool(binding and (now-binding['touched']>=integer_setting('ROBOVAANI_BETA_IDLE_SECONDS',1800,3600)
                or binding.get('expires') is not None and now>=binding['expires']))


def session_watchdog(surface):
    if not beta_enabled():return
    @surface.fragment(run_every=60)
    def check():
        if session_expired(surface.session_state):
            surface.session_state.clear();clear_identity();surface.rerun()
    check()


class Budget:
    def __init__(self,clock=time.monotonic):
        self.clock=clock;self.lock=RLock();self.windows={};self.active=set()

    def consume(self,owner,kind,limit):
        now=self.clock()
        with self.lock:
            for key,window in list(self.windows.items()):
                while window and window[0]<=now-60:window.popleft()
                if not window:del self.windows[key]
            key=(owner,kind)
            if key not in self.windows and len(self.windows)>=512:
                raise SecurityError('Beta capacity reached. Retry later.')
            window=self.windows.setdefault(key,deque())
            if len(window)>=limit:raise SecurityError('Your beta request limit was reached. Wait one minute before retrying.')
            window.append(now)

    @contextmanager
    def request(self,owner,limit):
        with self.lock:
            if owner in self.active:raise SecurityError('Your previous request is still processing.')
            if len(self.active)>=2:raise SecurityError('The beta tutor is busy. Retry shortly.')
            self.consume(owner,'requests',limit);self.active.add(owner)
        try:yield
        finally:
            with self.lock:self.active.discard(owner)


_budget=Budget()


def require_principal():
    owner=_principal.get()
    if not owner:raise SecurityError('Authenticated beta access is required.')
    expiry=_expiry.get()
    if expiry is not None and time.time()>=expiry:raise SecurityError('Your authenticated session expired. Sign in again.')
    return owner


@contextmanager
def request_scope():
    if not beta_enabled():yield;return
    with _budget.request(require_principal(),integer_setting('ROBOVAANI_BETA_REQUESTS_PER_MINUTE',6,60)):
        yield


def charge_inference():
    if beta_enabled():
        _budget.consume(require_principal(),'inference',integer_setting('ROBOVAANI_BETA_CALLS_PER_MINUTE',20,120))
