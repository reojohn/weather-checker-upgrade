"""Run with the project's venv Python. Install only when the dependency set changes."""
from pathlib import Path
import hashlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / 'frontend'
BACKEND = ROOT / 'backend'
# Minimum patched release on the existing Vite 6 line, per GHSA-8g5g-mxqh-grgj.
VITE_TARGET = '6.4.5'


def run(args, cwd):
    subprocess.run(args, cwd=cwd, check=True)


def fingerprint(paths, extra=''):
    h = hashlib.sha256(extra.encode())
    for path in paths:
        h.update(path.name.encode()); h.update(path.read_bytes())
    return h.hexdigest()


def matches(stamp, digest):
    return stamp.is_file() and stamp.read_text().strip() == digest


def backend_ready():
    try:
        for line in (BACKEND/'requirements.txt').read_text().splitlines():
            if not line.strip() or line.startswith('#'): continue
            package, version = line.split('==',1)
            if importlib.metadata.version(package.strip()) != version.strip(): return False
        return subprocess.run([sys.executable,'-m','pip','check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode == 0
    except (ValueError, importlib.metadata.PackageNotFoundError):
        return False


def npm_command():
    if os.name == 'nt':
        if not shutil.which('npm.cmd'): raise RuntimeError('npm.cmd not found')
        return ['cmd.exe','/d','/c','npm.cmd']
    return ['npm']


def frontend_ready():
    try:
        pkg = json.loads((FRONTEND/'package.json').read_text())
        lock = json.loads((FRONTEND/'package-lock.json').read_text())['packages']
        for name in {**pkg['dependencies'], **pkg['devDependencies']}:
            installed = json.loads((FRONTEND/'node_modules'/name/'package.json').read_text())
            if installed['version'] != lock['node_modules/'+name]['version']: return False
        return subprocess.run(['node','node_modules/vite/bin/vite.js','--version'],cwd=FRONTEND,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode == 0
    except (OSError,ValueError,KeyError):
        return False


def main():
    force = '--repair' in sys.argv
    req = BACKEND/'requirements.txt'
    bstamp = BACKEND/'.venv'/'.wc-dependencies.sha256'
    digest = fingerprint([req],sys.version)
    if force or not matches(bstamp,digest) or not backend_ready():
        print('Installing/checking Python dependencies...',flush=True)
        run([sys.executable,'-m','pip','install','--disable-pip-version-check','-r',str(req)],BACKEND)
        if not backend_ready(): raise RuntimeError('Python dependencies failed verification')
        bstamp.write_text(digest)
    else: print('Python dependencies unchanged; installation skipped.',flush=True)
    npm = npm_command()
    pkg,lock = FRONTEND/'package.json', FRONTEND/'package-lock.json'
    version = json.loads(pkg.read_text())['devDependencies']['vite']
    # Update only the known older pin, not a newer version manually installed by the user.
    upgraded = version == '6.3.6'
    if upgraded:
        print(f'One-time Vite security upgrade to {VITE_TARGET}...',flush=True)
        run(npm+['install','--save-dev','--save-exact','--no-audit','--no-fund',f'vite@{VITE_TARGET}'],FRONTEND)
    current = json.loads(pkg.read_text())['devDependencies']['vite']
    if current == '6.3.6': raise RuntimeError('Vite security upgrade not completed')
    node = subprocess.check_output(['node','--version'],text=True).strip()
    digest = fingerprint([pkg,lock],node+'|'+sys.platform)
    fstamp=FRONTEND/'node_modules'/'.wc-dependencies.sha256'
    if upgraded and not force and frontend_ready():
        fstamp.write_text(digest)
        print('Updated frontend dependencies verified.',flush=True)
    elif force or not matches(fstamp,digest) or not frontend_ready():
        print('Installing/checking locked frontend dependencies...',flush=True)
        run(npm+['ci','--no-audit','--no-fund'],FRONTEND)
        if not frontend_ready(): raise RuntimeError('Frontend dependencies failed verification')
        fstamp.write_text(digest)
    else: print('Frontend dependencies unchanged; installation skipped.',flush=True)

if __name__ == '__main__':
    try: main()
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.CalledProcessError) as exc:
        print('Dependency setup failed:',exc,file=sys.stderr)
        sys.exit(1)
