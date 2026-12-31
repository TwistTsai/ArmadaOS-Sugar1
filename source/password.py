"""Set the local account on the private staging copy, outside the OCI build."""
from getpass import getpass
from pathlib import Path
import os
import subprocess
import sys


def set_password(shadow, password):
    lines = shadow.read_bytes().splitlines()
    i, = [n for n, line in enumerate(lines) if line.startswith(b'armada:')]
    fields = lines[i].split(b':')
    if not password or len(password) > 256 or any(c in password for c in b'\r\n\0'):
        raise ValueError('Invalid password length or character')
    result = subprocess.run(['openssl', 'passwd', '-6', '-stdin'], input=password + b'\n',
                            stdout=subprocess.PIPE, check=True)
    fields[1] = result.stdout.strip()
    if not fields[1].startswith(b'$6$'):
        raise ValueError('Missing password hash')
    lines[i] = b':'.join(fields)
    shadow.write_bytes(b'\n'.join(lines) + b'\n')


if __name__ == '__main__':
    if not os.isatty(0):
        raise SystemExit('Run interactively to set the local account password')
    password = getpass('New local password for armada: ')
    if password != getpass('Repeat password: '):
        raise SystemExit('Passwords differ')
    set_password(Path(sys.argv[1]), password.encode())
