"""Set the local account on the private staging copy, outside the OCI build."""
from getpass import getpass
from pathlib import Path
import os
import re
import subprocess
import sys


def prompt():
    if not sys.stdin.isatty():
        raise SystemExit('Run interactively or supply SUGAR_PASSWORD_HASH_FILE')
    password = getpass('New local password for armada: ')
    if not password or password != getpass('Repeat password: '):
        raise SystemExit('Passwords empty or different')
    data = password.encode()
    if len(data) > 256 or any(c in data for c in b'\r\n\0'):
        raise SystemExit('Invalid password length or character')
    return subprocess.run(['openssl', 'passwd', '-6', '-stdin'], input=data + b'\n',
                          stdout=subprocess.PIPE, check=True).stdout.strip()


def get_hash():
    if not os.environ.get('SUGAR_PASSWORD_HASH_FILE'):
        return prompt()
    path = Path(os.environ['SUGAR_PASSWORD_HASH_FILE'])
    if not path.is_absolute() or not path.is_file() or path.stat().st_mode & 0o077:
        raise SystemExit('Use an absolute path to a private mode 0600 hash file')
    value = path.read_bytes().strip()
    if not re.fullmatch(rb'\$6\$[a-zA-Z0-9./]{1,16}\$[a-zA-Z0-9./]{86}', value):
        raise SystemExit('Expected one SHA-512 crypt hash from openssl passwd -6')
    return value


def set_password(shadow, hashed):
    if shadow.is_symlink() or not shadow.is_file():
        raise ValueError('Expected a regular shadow file')
    lines = shadow.read_bytes().splitlines()
    i, = [n for n, line in enumerate(lines) if line.startswith(b'armada:')]
    fields = lines[i].split(b':')
    fields[1] = hashed
    lines[i] = b':'.join(fields)
    shadow.write_bytes(b'\n'.join(lines) + b'\n')


if __name__ == '__main__':
    if sys.argv[1] == '--create':
        print(prompt().decode())
    elif sys.argv[1] == '--check':
        get_hash()
    else:
        set_password(Path(sys.argv[1]), get_hash())
