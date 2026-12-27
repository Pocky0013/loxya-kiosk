import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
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


    def test_login_et_mots_de_passe(self):
        self.assertEqual(users.suggestion(' Mélanie '), 'melanie')
        self.assertEqual(users.suggestion('ME\u0301LANIE'), 'melanie')
        for value in ['7', 'é:ç', '  a b  ', '1234567']:
            users.verifier(value, value)
            with patch.object(users.subprocess, 'run') as run:
                users.changer('melanie', value)
                self.assertEqual(run.call_args.kwargs['input'], 'melanie:' + value + '\n')
                self.assertEqual(run.call_args.args[0], ['/usr/sbin/chpasswd'])
        for value in ['', 'a\rb', 'x\nroot:other', 'ab\x00']:
            with self.assertRaises(ValueError):
                users.verifier(value, value)
        with self.assertRaises(ValueError):
            users.verifier('abc', 'abC')

    def test_affichage(self):
        case, first, second = Mock(), Mock(), Mock()
        for active in (True, False):
            case.get_active.return_value = active
            users.montrer(case, first, second)
            for field in (first, second):
                field.set_visibility.assert_called_with(active)
                field.set_text.assert_not_called()
        for value, hint in [('abc ', 'espace'), ('Abc', 'majuscule'), ('abc', 'clavier')]:
            with self.assertRaisesRegex(ValueError, hint):
                users.verifier(value, 'abc' if value != 'abc' else 'abx')
        with self.assertRaisesRegex(ValueError, 'accents'):
            users.verifier('é', 'e\u0301')

    def test_protections(self):
        with patch.object(users.grp, 'getgrnam', return_value=SimpleNamespace(gr_mem=['admin'], gr_gid=27)), \
                patch.object(users.pwd, 'getpwnam', return_value=SimpleNamespace(pw_name='admin', pw_uid=1002, pw_gid=1002)), \
                patch.object(users.os, 'getgrouplist', return_value=[1002, 27]) as groups, \
                patch.object(users.subprocess, 'run') as run:
            for login in ['root','admin','intrus']:
                with self.assertRaises(ValueError):
                    users.gerer('password', login, 1002, 'exemple')
            groups.return_value = [1002]
            with self.assertRaises(ValueError):
                users.gerer('password', 'admin', 1999, 'exemple')
            run.assert_not_called()

    def test_suspension(self):
        with TemporaryDirectory() as tmp, patch.object(users, 'STATE', Path(tmp)), \
                patch.object(users, 'collaborateur', return_value=1002), \
                patch.object(users.subprocess, 'check_output') as out, \
                patch.object(users.subprocess, 'run') as run:
            out.return_value = 'Account expires   : never\n'
            users.gerer('pause', 'alice', 1002)
            run.assert_called_once_with(['/usr/bin/chage','-E','1','alice'], check=True)
            self.assertTrue(users.marker('alice',1002).exists())
            with self.assertRaises(ValueError):
                users.gerer('password', 'alice', 1002, 'x')
            out.return_value = 'Account expires : 2027-01-01'
            with self.assertRaises(ValueError):
                users.gerer('resume', 'alice', 1002)
            out.return_value = 'Account expires : 1970-01-02'
            users.gerer('resume', 'alice', 1002)
            run.assert_called_with(['/usr/bin/chage','-E','-1','alice'], check=True)
            self.assertFalse(users.marker('alice',1002).exists())
            with self.assertRaises(ValueError):
                users.gerer('pause', 'alice', 1002)
            users.gerer('password','alice',1002,'new')
            self.assertEqual(run.call_args.kwargs['input'], 'alice:new\n')

    def test_suppression(self):
        with TemporaryDirectory() as tmp, patch.object(users, 'STATE', Path(tmp)), \
                patch.object(users, 'collaborateur', return_value=1002), \
                patch.object(users, 'verifier_dossier') as home, \
                patch.object(users.subprocess, 'check_output') as out, \
                patch.object(users.subprocess, 'run') as run:
            path = users.marker('alice', 1002)
            path.touch()
            out.return_value = '5 1002 alice - x'
            for uid, typed in [(1003, 'alice'), (1002, 'Alice'), (1002, 'alice')]:
                with self.assertRaises(ValueError):
                    users.gerer('delete', 'alice', uid, typed)
            out.return_value = ''
            home.side_effect = ValueError
            with self.assertRaises(ValueError):
                users.gerer('delete', 'alice', 1002, 'alice')
            run.assert_not_called()
            home.side_effect = None
            run.side_effect = users.subprocess.CalledProcessError(8, 'userdel')
            with self.assertRaises(ValueError):
                users.gerer('delete', 'alice', 1002, 'alice')
            self.assertTrue(path.exists())
            run.side_effect = None
            users.gerer('delete', 'alice', 1002, 'alice')
            run.assert_called_with(['/usr/sbin/userdel', '--remove', 'alice'], check=True)
            self.assertFalse(path.exists())

    def test_dossier_non_standard(self):
        with patch.object(users.pwd, 'getpwnam', return_value=SimpleNamespace(pw_dir='/home')):
            with self.assertRaises(ValueError):
                users.verifier_dossier('alice', 1002)

    @patch.object(users.subprocess, 'Popen')
    def test_autorisation(self, popen):
        auth = users.Autorisation()
        child = popen.return_value
        child.poll.return_value = None
        child.stdin.write.side_effect = len
        child.stdout.readline.return_value = b'""\n'
        for action in ['create', 'password']:
            self.assertEqual(auth.demander(action, 'bob', 1005, 'secret'), '')
        self.assertEqual(popen.call_count, 1)
        self.assertNotIn('secret', str(popen.call_args))
        child.poll.return_value = 0
        auth.demander('pause', 'bob', 1005, '')
        self.assertEqual(popen.call_count, 2)
        auth.fermer()
        self.assertIsNone(auth.process)
        self.assertEqual(child.stdin.close.call_count, 2)

    @patch.object(users, 'operation', return_value='')
    def test_canal(self, operation):
        import io
        import os
        r, w = os.pipe()
        with os.fdopen(r, 'rb', buffering=0) as source, os.fdopen(w, 'wb', buffering=0) as dest:
            result = io.BytesIO()
            users.servir(source, result, 0)
            operation.assert_not_called()
            dest.write(b'["create","bob",0,"xyz"]\n["pause","bob",1005,""]\n{}\n')
            users.servir(source, result, 0.01)
            self.assertEqual(operation.call_count, 2)
            self.assertEqual(result.getvalue(), b'""\n""\n')

    def test_admin_local(self):
        import io
        import os
        with patch.object(users, 'LOCAL') as local, patch.object(users.subprocess, 'run') as run:
            local.is_file.return_value = True
            local.__str__.return_value = '/opt/loxya-kiosk/manage-local'
            run.return_value = SimpleNamespace(returncode=0, stdout=b'""\n')
            auth = users.Autorisation()
            self.assertEqual(auth.demander('password', 'alice', 1002, 'abc'), '')
            self.assertEqual(run.call_args.args[0], ['/usr/bin/pkexec', '--disable-internal-agent',
                                                    '/opt/loxya-kiosk/manage-local'])
            self.assertIsNone(auth.process)
        r, w = os.pipe()
        with os.fdopen(r, 'rb', buffering=0) as src, os.fdopen(w, 'wb', buffering=0) as dest, \
                patch.object(users, 'operation', return_value='') as operation:
            dest.write(b'["pause","bob",1005,""]\n' * 2)
            users.servir(src, io.BytesIO(), timeout=0.1, once=True)
            operation.assert_called_once_with('pause', 'bob', 1005, '')

    def test_sessions(self):
        with patch.object(users.subprocess, 'check_output', return_value='4 1002 alice seat0 x\n5 1003 bob - x'):
            self.assertEqual(users.sessions(), {'1002'})


if __name__ == '__main__':
    unittest.main()
