"""Prepare/verify/apply/rollback ONLY the approved installed throttle patch.

Apply and rollback require operator approval and externally drained consumers.
This tool never manages services, queues, limiter state, or database schemas.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

RUNTIME = Path('/opt/tender_documents_research/document_processor/concurrency_manager.py')
ROOT = Path('/opt/construction-opportunity-intelligence')
BACKUP = Path('/data/tender-documents/wip84-20261215/throttle-backup')
OLD = 'e0c9a56aee219509843ac0e8720d43384ec51de4bddd06a66e91c6ef4af78534'
NEW = 'ab6083040b8dcbb6a86a86d2d99890e5d154fa724f9ed570554cdcf9b4bf5f46'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'verify', 'apply', 'rollback'])
    parser.add_argument('--operator-approved', action='store_true')
    parser.add_argument('--consumers-drained', action='store_true')
    args = parser.parse_args()
    for name in ('WIP', 'WIP.md', 'docs/WIP', 'docs/WIP.md'):
        control = ROOT / name
        if control.exists() and 'STOP' in map(str.strip, control.read_text().splitlines()):
            raise SystemExit('STOP')
    if args.action == 'prepare':
        data = RUNTIME.read_bytes()
        assert digest(data) == OLD
        assert data.count(b'NOW()') == 2
        candidate = data.replace(b'NOW()', b'clock_timestamp()')
        assert digest(candidate) == NEW
        compile(candidate, str(RUNTIME), 'exec')
        BACKUP.mkdir(mode=0o700, exist_ok=True)
        for name, content in [('original.py', data), ('candidate.py', candidate)]:
            target = BACKUP / name
            if target.exists():
                assert target.read_bytes() == content
            else:
                target.write_bytes(content)
                target.chmod(0o600)
        metadata = dict(runtime=str(RUNTIME), original_sha256=OLD, candidate_sha256=NEW,
                        uid=RUNTIME.stat().st_uid, gid=RUNTIME.stat().st_gid,
                        mode=RUNTIME.stat().st_mode & 0o777)
        (BACKUP / 'manifest.json').write_text(json.dumps(metadata, indent=2)+'\n')
    elif args.action in ('apply', 'rollback'):
        assert args.operator_approved and args.consumers_drained, 'Explicit approval and drained consumers required'
        manifest = json.loads((BACKUP / 'manifest.json').read_text())
        before, after, name = (OLD, NEW, 'candidate.py') if args.action == 'apply' else (NEW, OLD, 'original.py')
        assert digest(RUNTIME.read_bytes()) == before
        data = (BACKUP / name).read_bytes()
        assert digest(data) == after
        staging = RUNTIME.with_name(RUNTIME.name + '.wip84-staging')
        assert not staging.exists()
        try:
            with staging.open('xb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(staging, manifest['mode'])
            os.chown(staging, manifest['uid'], manifest['gid'])
            os.replace(staging, RUNTIME)
        finally:
            if staging.exists(): staging.unlink()
        assert digest(RUNTIME.read_bytes()) == after
    print(json.dumps(dict(action=args.action, runtime_sha256=digest(RUNTIME.read_bytes()), backup=str(BACKUP))))


if __name__ == '__main__':
    main()
