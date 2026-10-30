#!/usr/bin/env python3
"""A throwaway git smart-HTTP server for the tests.

    python3 tools/gitserve.py ROOT PORTFILE [TOKEN]

Serves the repositories under ROOT through `git http-backend`, and writes the
port it listens on to PORTFILE.  `GET /quit` stops it.  With TOKEN, the
repositories answer 401 unless `Authorization: TOKEN` is sent.  Under
`/v0/` the Git-Protocol header is dropped, so the backend speaks protocol 0.
Under `/canned/` the answers are fixed, to reach the faults a real backend
does not produce.
"""
import http.server, os, socketserver, subprocess, sys, threading

ROOT = os.path.abspath(sys.argv[1])
PORTFILE = sys.argv[2]
TOKEN = sys.argv[3] if len(sys.argv) > 3 else None

def pkt(s):
    b = s.encode() if isinstance(s, str) else s
    return b'%04x' % (len(b) + 4) + b

FLUSH = b'0000'
DELIM = b'0001'
ADVERT = 'application/x-git-upload-pack-advertisement'
RESULT = 'application/x-git-upload-pack-result'
OID = '1' * 40

def caps(*names):
    return pkt('version 2\n') + b''.join(pkt(n + '\n') for n in names) + FLUSH

CANNED = {
    'nofetch': (ADVERT, caps('agent=canned', 'ls-refs'), None),
    'nols': (ADVERT, caps('agent=canned', 'fetch=shallow'), None),
    'noshallow': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=wait-for-done'), (RESULT, pkt('packfile\n') + pkt(b'\x01PACK') + FLUSH)),
    'shallowserver': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'),
                      (RESULT, pkt('shallow-info\n') + pkt('shallow ' + OID + '\n') + DELIM + pkt('packfile\n') + pkt(b'\x01PACK') + FLUSH)),
    'sideband': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'),
                 (RESULT, pkt('packfile\n') + pkt(b'\x02counting objects\n') + pkt(b'\x01PAC') + pkt(b'\x02done\n') + pkt(b'\x01K') + FLUSH)),
    'fatal': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'),
              (RESULT, pkt('packfile\n') + pkt(b'\x03the repository went away\n') + FLUSH)),
    'fetcherr': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'), (RESULT, pkt('ERR not our ref\n') + FLUSH)),
    'lserr': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'), (RESULT, pkt('ERR access denied\n') + FLUSH)),
    'badref': (ADVERT, caps('agent=canned', 'ls-refs'), (RESULT, pkt('nothex refs/heads/x\n') + FLUSH)),
    'badpacket': (ADVERT, caps('agent=canned', 'ls-refs'), (RESULT, b'zzzz')),
    'cut': (ADVERT, caps('agent=canned', 'ls-refs'), (RESULT, b'0010abc')),
    'fetchcut': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'), (RESULT, b'0010abc')),
    'shallowbad': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch=shallow'), (RESULT, pkt('shallow-info\n') + pkt('shallow zz\n') + FLUSH)),
    'cutadvert': (ADVERT, b'0010abc', None),
    'delimadvert': (ADVERT, pkt('version 2\n') + pkt('agent=canned\n') + DELIM + pkt('ls-refs\n') + FLUSH, None),
    'v0plain': (ADVERT, pkt('# service=git-upload-pack\n') + FLUSH + pkt(OID + ' HEAD\n') + pkt(OID + ' refs/tags/a\n') + pkt(OID + ' refs/tags/a^{}\n') + FLUSH, None),
    'v0badhex': (ADVERT, pkt('zz HEAD\n') + FLUSH, None),
    'fetchbare': (ADVERT, caps('agent=canned', 'ls-refs', 'fetch'), None),
    'shortref': (ADVERT, caps('agent=canned', 'ls-refs'), (RESULT, pkt('justoneword\n') + FLUSH)),
    'err': (ADVERT, pkt('ERR repository not found\n'), None),
    'garbage': (ADVERT, b'zzzzzz', None),
    'empty': (ADVERT, FLUSH, None),
    'html': ('text/html', b'<html>login</html>', None),
}

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass

    def reply(self, status, ctype, body):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_any(self):
        path, _, query = self.path.partition('?')
        length = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(length) if length else b''
        if path == '/quit':
            self.reply(200, 'text/plain', b'bye')
            threading.Thread(target=self.server.shutdown).start()
            return
        if path.startswith('/canned/'):
            name = path[len('/canned/'):].split('/')[0]
            if name.startswith('status') and name[6:].isdigit():
                return self.reply(int(name[6:]), 'text/plain', b'no')
            if name not in CANNED:
                return self.reply(404, 'text/plain', b'no such canned answer')
            ctype, advert, post = CANNED[name]
            if self.command == 'GET':
                return self.reply(200, ctype, advert)
            if post is None:
                return self.reply(200, ctype, b'')
            return self.reply(200, post[0], post[1])
        if TOKEN and self.headers.get('Authorization') != TOKEN:
            return self.reply(401, 'text/plain', b'unauthorized')
        v0 = path.startswith('/v0/')
        if v0:
            path = path[3:]
        env = dict(os.environ, GIT_PROJECT_ROOT=ROOT, GIT_HTTP_EXPORT_ALL='1', PATH_INFO=path,
                   QUERY_STRING=query, REQUEST_METHOD=self.command,
                   CONTENT_TYPE=self.headers.get('Content-Type') or '', CONTENT_LENGTH=str(length),
                   REMOTE_USER='test', REMOTE_ADDR='127.0.0.1',
                   GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null')
        proto = self.headers.get('Git-Protocol')
        if proto and not v0:
            env['GIT_PROTOCOL'] = proto
        r = subprocess.run(['git', 'http-backend'], input=body, env=env, capture_output=True)
        head, _, out = r.stdout.partition(b'\r\n\r\n')
        status, ctype = 200, 'text/plain'
        for line in head.decode(errors='replace').split('\r\n'):
            k, _, v = line.partition(':')
            if k.lower() == 'status': status = int(v.strip().split()[0])
            if k.lower() == 'content-type': ctype = v.strip()
        self.reply(status, ctype, out)

    do_GET = handle_any
    do_POST = handle_any

class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

srv = Server(('127.0.0.1', 0), Handler)
open(PORTFILE + '.tmp', 'w').write(str(srv.server_address[1]))
os.replace(PORTFILE + '.tmp', PORTFILE)
threading.Timer(600, srv.shutdown).start()
srv.serve_forever()
