"""Build minimal patches against the installed, hash-pinned S13 runtime.
No runtime write: candidates, backup, exact diff and rollback metadata only.
"""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path('/opt/construction-opportunity-intelligence')
RUNTIME = Path('/opt/tender_documents_research/document_processor')
BACKUP = Path('/data/tender-documents/wip84-20261215/http-boundary-backup')
METHOD = '    @contextmanager\n    def http_start_slot(self):\n        """Serialize real HTTP starts through headers using the existing row.\n\n        Always wait a full stagger after obtaining the row lock. Thus even a\n        killed predecessor (whose transaction rolls back) cannot compress starts.\n        Bodies stream outside this context; no second limiter or state is used.\n        """\n        conn = self._get_connection()\n        try:\n            conn.autocommit = False\n            with conn.cursor() as cur:\n                cur.execute("SELECT last_start_at FROM download_throttle WHERE id = 1 FOR UPDATE")\n                locked_at = time.monotonic()\n                row = cur.fetchone()\n                if not row or row[0] is None:\n                    raise RuntimeError("Shared download_throttle row unavailable")\n                cur.execute("SELECT EXTRACT(EPOCH FROM (clock_timestamp() - %s))", (row[0],))\n                elapsed = float(cur.fetchone()[0])\n                wait = max(self.stagger_interval, self.stagger_interval - elapsed)\n                deadline = locked_at + wait\n                while time.monotonic() < deadline:\n                    time.sleep(deadline - time.monotonic())\n                # Fail closed if PostgreSQL was lost while sleeping.\n                cur.execute("SELECT 1")\n                try:\n                    yield\n                finally:\n                    cur.execute("UPDATE download_throttle SET last_start_at = clock_timestamp() WHERE id = 1")\n                    conn.commit()\n        finally:\n            conn.close()\n'


def prepare():
    for name in ('WIP', 'WIP.md', 'docs/WIP', 'docs/WIP.md'):
        p = ROOT / name
        if p.exists() and 'STOP' in map(str.strip, p.read_text().splitlines()):
            raise SystemExit('STOP')
    BACKUP.mkdir(mode=0o700, exist_ok=True)
    manifest = {}
    diffs = []
    for name in ('concurrency_manager.py', 'http_client.py', 'http_start_boundary.py'):
        path = RUNTIME / name
        old = path.read_text() if path.exists() else ''
        if name == 'concurrency_manager.py':
            assert hashlib.sha256(old.encode()).hexdigest() == 'ab6083040b8dcbb6a86a86d2d99890e5d154fa724f9ed570554cdcf9b4bf5f46'
            assert old.count('                self._throttle(cur)') == 1
            new = old.replace('                self._throttle(cur)\n', '')
            new = new[:new.index('    def _throttle(self, cur):')] + METHOD
        elif name == 'http_client.py':
            assert old.count('    def _request(') == 1
            new = old.replace('        return session\n',
                '        from .http_start_boundary import install_transport_boundary\n'
                '        install_transport_boundary(self, session)\n        return session\n', 1)
            start = new.index('        """Execute one HTTP request; 429 raises immediately without retry."""')
            end = new.index('    def request_head(', start)
            new = new[:start] + (
                '        """All HTTP hops are guarded at HTTPAdapter.send, including redirects."""\n'
                '        from .http_start_boundary import request_context\n'
                '        with request_context(request_type, eis_url or url):\n'
                '            return self.session.request(method, url, **kwargs)\n\n') + new[end:]
        else:
            assert not path.exists(), 'Refuse to replace an existing helper'
            new = (ROOT / 'tender_documents_research/document_processor' / name).read_text()
        compile(new, str(path), 'exec')
        for suffix, data in [('original', old), ('candidate', new)]:
            target = BACKUP / (name + '.' + suffix)
            if target.exists(): assert target.read_text() == data
            else:
                target.write_text(data)
                target.chmod(0o600)
        stat = path.stat() if path.exists() else (RUNTIME / 'http_client.py').stat()
        manifest[name] = dict(existed=path.exists(), uid=stat.st_uid, gid=stat.st_gid,
            mode=stat.st_mode & 0o777, before=hashlib.sha256(old.encode()).hexdigest(),
            after=hashlib.sha256(new.encode()).hexdigest())
        diffs.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                        'a/document_processor/'+name, 'b/document_processor/'+name))
    (BACKUP / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    (ROOT / 'docs/diagnostics/wip8_4/http_boundary_runtime.patch').write_text(''.join(diffs))
    (ROOT / 'docs/diagnostics/wip8_4/http_boundary_manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(manifest))


if __name__ == '__main__':
    prepare()
