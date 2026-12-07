"""Bounded local safeguards; deploy behind a trusted, rate-limited HTTPS proxy."""
import os
from collections import OrderedDict
from time import monotonic
from starlette.responses import JSONResponse


def allowed_origins():
    defaults = ['http://localhost:5173', 'http://127.0.0.1:5173']
    extra = [x.strip().rstrip('/') for x in os.getenv('WC_ALLOWED_ORIGINS', '').split(',') if x.strip()]
    # Explicit origins only. No wildcard or credentialed CORS.
    from urllib.parse import urlsplit
    for origin in extra:
        u = urlsplit(origin)
        if u.scheme not in ('http','https') or not u.hostname or u.path or u.query or u.fragment or u.username or u.password or '*' in origin:
            raise ValueError('WC_ALLOWED_ORIGINS must contain explicit HTTP(S) origins')
    return list(dict.fromkeys(defaults + extra))


class RequestProtection:
    def __init__(self, app, requests_per_minute=120, global_per_minute=600, max_clients=2048, max_body=65536):
        self.app = app
        self.limit = requests_per_minute
        self.global_limit = global_per_minute
        self.max_clients = max_clients
        self.max_body = max_body
        self.clients = OrderedDict()
        self.global_window = (0, 0)

    def allow(self, client, now):
        # Fixed 60-second windows, bounded memory. No trust in raw forwarded headers.
        minute = int(now // 60)
        epoch, count = self.global_window
        count = count if epoch == minute else 0
        if count >= self.global_limit:
            return False
        epoch, n = self.clients.get(client, (minute, 0))
        n = n if epoch == minute else 0
        if n >= self.limit:
            return False
        self.global_window = (minute, count + 1)
        self.clients[client] = (minute, n + 1)
        self.clients.move_to_end(client)
        while len(self.clients) > self.max_clients:
            self.clients.popitem(last=False)
        return True

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        path = scope.get('path', '')
        is_api = path.startswith('/api/')
        async def secured_send(message):
            if message['type'] == 'http.response.start':
                headers = list(message.get('headers', []))
                headers.extend([(b'x-content-type-options', b'nosniff'), (b'x-frame-options', b'DENY'), (b'referrer-policy', b'strict-origin-when-cross-origin')])
                if is_api:
                    headers = [(k,v) for k,v in headers if k.lower() != b'cache-control']
                    headers.append((b'cache-control', b'no-store'))
                message = {**message, 'headers': headers}
            await send(message)
        async def reject(status, text, headers=None):
            await JSONResponse({'detail': text}, status_code=status, headers=headers)(scope, receive, secured_send)
        if is_api and path != '/api/health' and scope['method'] != 'OPTIONS':
            client = (scope.get('client') or ('unknown', 0))[0]
            now = monotonic()
            if not self.allow(client, now):
                return await reject(429, 'Too many requests. Please retry shortly.', {'Retry-After': str(max(1, 60-int(now%60)))})
        if is_api and scope['method'] in ('POST','PUT','PATCH'):
            length = dict(scope.get('headers', [])).get(b'content-length')
            if length is not None:
                try:
                    size = int(length)
                    if size < 0: raise ValueError()
                except ValueError:
                    return await reject(400, 'Invalid content length.')
                if size > self.max_body:
                    return await reject(413, 'Request body is too large.')
            # Cap actual streamed bytes too, including chunked uploads.
            parts=[]; size=0
            while True:
                message = await receive()
                if message['type'] == 'http.disconnect': return
                chunk = message.get('body', b'')
                size += len(chunk)
                if size > self.max_body:
                    return await reject(413, 'Request body is too large.')
                parts.append(chunk)
                if not message.get('more_body', False): break
            body = b''.join(parts); sent = False
            original_receive = receive
            async def replay():
                nonlocal sent
                if not sent:
                    sent = True
                    return {'type':'http.request','body':body,'more_body':False}
                return await original_receive()
            receive = replay
        await self.app(scope, receive, secured_send)
