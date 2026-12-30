"""Hash-pinned HTTP boundary apply/rollback; requires drained consumers."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
ROOT = Path('/opt/construction-opportunity-intelligence')
RUNTIME = Path('/opt/tender_documents_research/document_processor')
BACKUP = Path('/data/tender-documents/wip84-20261215/http-boundary-backup')
def sha(data): return hashlib.sha256(data).hexdigest()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['apply', 'rollback'])
    parser.add_argument('--backup-dir', default=str(BACKUP),
                        help='Existing helper transaction directory under /data/tender-documents')
    args = parser.parse_args()
    backup = Path(args.backup_dir).resolve()
    approved_root = Path('/data/tender-documents').resolve()
    if approved_root not in backup.parents:
        raise SystemExit('backup directory must remain under /data/tender-documents')
    for name in ('WIP','WIP.md','docs/WIP','docs/WIP.md'):
        p = ROOT/name
        if p.exists() and 'STOP' in map(str.strip,p.read_text().splitlines()): raise SystemExit('STOP')
    snapshot = json.loads((backup/'consumers-before.json').read_text())
    for unit in snapshot:
        state = subprocess.run(['systemctl','is-active',unit],capture_output=True,text=True).stdout.strip()
        assert state == 'inactive', (unit,state)
    manifest = json.loads((backup/'manifest.json').read_text())
    for name, m in manifest.items():
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts or relative == Path('.'):
            raise SystemExit(f'unsafe runtime path in manifest: {name}')
        target = RUNTIME/relative
        expected = m['before'] if args.action == 'apply' else m['after']
        assert sha(target.read_bytes() if target.exists() else b'') == expected, name
    for name, m in manifest.items():
        target = RUNTIME/name
        if args.action == 'rollback' and not m['existed']:
            target.unlink()
            continue
        data = (backup/(name+('.candidate' if args.action == 'apply' else '.original'))).read_bytes()
        assert sha(data) == m['after' if args.action == 'apply' else 'before']
        temporary = target.with_name(target.name+'.wip84-staging')
        with temporary.open('xb') as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.chmod(temporary,m['mode']); os.chown(temporary,m['uid'],m['gid'])
        os.replace(temporary,target)
    result = {name:sha((RUNTIME/name).read_bytes()) for name in manifest if (RUNTIME/name).exists()}
    (backup/(args.action+'-result.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__ == '__main__': main()
