#!/usr/bin/env python3
from pathlib import Path
import shutil, time
root = Path('/opt/construction-opportunity-intelligence/deploy/s13/kiosk')
bin_dir = Path('/usr/local/bin')
dashboard = bin_dir / 's13_dashboard3.py'
source = dashboard.read_text()
backup = Path('/var/backups/s13-kiosk') / time.strftime('%Y%m%dT%H%M%S')
backup.mkdir(parents=True, exist_ok=True)
for name in ('s13_dashboard3.py', 's13_kiosk_main.html', 's13_kiosk_wip92_metrics.py'):
    shutil.copy2(bin_dir / name, backup / name)
imp = 'from s13_kiosk_wip92_metrics import collect_metrics'
if imp not in source:
    anchor = 'from s13_kiosk_truth import collect_today_truth'
    if anchor not in source:
        raise SystemExit('import anchor missing')
    source = source.replace(anchor, anchor + '\n' + imp, 1)
anchor = 'd.update({"runtime":runtime,"runtime_age_sec":'
if 'd["wip92"]=collect_metrics()' not in source:
    if anchor not in source:
        raise SystemExit('snapshot anchor missing')
    source = source.replace(anchor, 'd["wip92"]=collect_metrics()\n    ' + anchor, 1)
source = source.replace('PAGE=upgrade_kiosk_page(load_kiosk_page("s13_kiosk_main.html"))', 'PAGE=load_kiosk_page("s13_kiosk_main.html")')
dashboard.write_text(source)
shutil.copy2(root / 's13_kiosk_wip92_metrics.py', bin_dir / 's13_kiosk_wip92_metrics.py')
shutil.copy2(root / 's13_kiosk_main.html', bin_dir / 's13_kiosk_main.html')
print(backup)
