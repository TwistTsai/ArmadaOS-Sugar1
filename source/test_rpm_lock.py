import contextlib
import io
from pathlib import Path
import tempfile
import tomllib
import unittest

import rpm_lock


class RpmLockTests(unittest.TestCase):
    def setUp(self):
        self.rows = [line.replace(' * ', ' 99-1 ') for line in rpm_lock.expected]

    def test_dnf_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'versionlock.toml'
            rpm_lock.write_lock(path)
            packages = tomllib.loads(path.read_text())['packages']
        names = {pkg['name'] for pkg in packages}
        self.assertTrue({'kwin', 'pipewire', 'qcom-firmware'} <= names)
        self.assertFalse({'terra-release', 'terra-gpg-keys', 'btop'} & names)
        self.assertFalse(any('*' in str(pkg) for pkg in packages))

    def test_dependency_changes(self):
        rpm_lock.check_inventory(self.rows)
        rpm_lock.check_inventory(self.rows + ['btop 99-1 aarch64', 'new-dep 1-1 noarch'])

    def test_reject_incompatible_inventory(self):
        for name, replacement in [
            ('terra-release', []),
            ('terra-gpg-keys', ['terra-gpg-keys 99-1 aarch64']),
            ('qcom-firmware', ['qcom-firmware 99-1 noarch']),
            ('kwin', []),
            ('btop', ['btop 99-1 x86_64']),
        ]:
            rows = [row for row in self.rows if row.split()[0] != name]
            with self.subTest(name=name), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    rpm_lock.check_inventory(rows + replacement)


if __name__ == '__main__':
    unittest.main()
