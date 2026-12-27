import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'files'))
import users


class Comptes(unittest.TestCase):
    @patch.object(users.subprocess, 'run')
    def test_refus(self, run):
        for name in ['root', 'loxya', '-f', 'a b', 'a:b', 'bob\n']:
            with self.assertRaises(ValueError):
                users.creer(name, 'Exemple1234')
        with self.assertRaises(ValueError):
            users.creer('alice', 'motdepasse\nroot:autre')
        with patch.object(users.pwd, 'getpwnam', return_value=object()):
            with self.assertRaises(ValueError):
                users.creer('alice', 'Exemple1234')
        run.assert_not_called()

    @patch.object(users.pwd, 'getpwnam', side_effect=KeyError)
    @patch.object(users.grp, 'getgrnam')
    @patch.object(users.subprocess, 'run')
    def test_creation(self, run, group, lookup):
        users.creer('alice', 'Exemple1234')
        group.assert_called_once_with('loxya')
        create, membership, password = run.call_args_list
        self.assertIn('--disabled-password', create.args[0])
        self.assertEqual(membership.args[0], ['/usr/sbin/usermod','-aG','loxya','alice'])
        self.assertEqual(password.args[0], ['/usr/sbin/chpasswd'])
        self.assertEqual(password.kwargs['input'], 'alice:Exemple1234\n')


if __name__ == '__main__':
    unittest.main()
