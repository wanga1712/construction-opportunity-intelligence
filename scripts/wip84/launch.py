"""Run an experiment phase in the existing background resource slice."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/opt/construction-opportunity-intelligence')
ART = Path('/data/tender-documents/wip84-20261215')
phase = sys.argv[1]
assert phase in ('prepare', 'worker', 'canary')
for name in ('WIP', 'WIP.md', 'docs/WIP', 'docs/WIP.md'):
    p = ROOT / name
    if p.exists() and 'STOP' in [line.strip() for line in p.read_text().splitlines()]:
        raise SystemExit('STOP')
if phase == 'worker' and (ART / 'network-blocker.json').exists():
    raise SystemExit('WIP84_NETWORK_SAFETY_BLOCKER_UNRESOLVED')
props = json.loads((ART / 'service-properties.json').read_text())
cmd = ['sudo', '-n', 'systemd-run', '--unit=wip84-' + phase,
       '--property=User=' + props['User'],
       '--property=Slice=' + props['Slice'],
       '--property=MemoryMax=' + props['MemoryMax'],
       '--property=TasksMax=' + props['TasksMax'],
       '--property=WorkingDirectory=' + str(ART),
       '/opt/tender_documents_research/.venv/bin/python', '-u', str(ROOT / 'scripts/wip84' / (('worker' if phase == 'canary' else phase) + '.py'))]
if phase == 'canary':
    cmd.append('--canary')
subprocess.run(cmd, check=True)
