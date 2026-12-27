"""Tests hors matériel. Aucune commande système ni bibliothèque GPIO requise."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'hardware'))
import loxya_v6 as v


class Tests(unittest.TestCase):

    def test_arret_complet(self):
        # Une itération toutes les 20 ms, de l'armement au retour de boucle.
        for permission, duree, attendu in [(True, 4, True), (False, 4, False),
                                           (True, 2, False), (True, 9, False)]:
            with self.subTest(permission=permission, duree=duree):
                gpio = Mock()
                a, b = Mock(is_pressed=False), Mock(is_pressed=False)
                gpio.Button.side_effect = [contextlib.nullcontext(a), contextlib.nullcontext(b)]
                frames = []

                def horloge():
                    for i in range(600):
                        b.is_pressed = 50 <= i < 50 + duree * 50
                        yield i / 50
                        yield i / 50
                    raise KeyboardInterrupt

                flags = ['run', '--buttons', '--led'] + (['--poweroff'] if permission else [])
                with patch.dict(sys.modules, {'gpiozero': gpio}), patch.object(v, 'check_board'), \
                        patch.object(v, 'session', return_value=('4','user',1002)), \
                        patch.object(v, 'init_led', return_value=frames.append), \
                        patch('builtins.open', return_value=contextlib.nullcontext(1)), \
                        patch.object(v.fcntl, 'flock'), patch.object(v.time, 'sleep'), \
                        patch.object(v.time, 'monotonic', side_effect=horloge()), \
                        patch.object(v.subprocess, 'run') as system:
                    with contextlib.suppress(KeyboardInterrupt):
                        v.run(v.options(flags))
                    if duree >= 3:
                        self.assertIn([(0, 9, 0)] * 5, frames)
                    if attendu:
                        self.assertFalse(b.is_pressed)
                        system.assert_called_once_with(['systemctl', '--no-block', 'poweroff'], check=True)
                    else:
                        system.assert_not_called()

    def test_seuils(self):
        for d in [.2, 2.99, 3, 4, 7.99, 8, 10]:
            a = v.Actions()
            for t in [0, .6]:
                a.lire(t, False, False)
            a.lire(1, False, True)
            self.assertIsNone(a.lire(1+d, False, False))
            self.assertEqual(a.lire(1.2+d, False, False), 'off' if 3 <= d < 8 else None)

    def test_gestes(self):
        for seq in ['BBBBB--', '--AAB--', '--BBBBX--', '--X--', '--BBBA--']:
            a = v.Actions()
            for t, key in enumerate(seq):
                self.assertIsNone(a.lire(t, key in 'AX', key in 'BX'))
        a = v.Actions()
        for t in range(2):
            a.lire(t, False, False)
        self.assertIsNone(a.lire(2, True, False))
        self.assertEqual(a.lire(3, False, False), 'lock')

    def test_profils(self):
        for flags in [[], ['--led', '--poweroff'], ['--led', '--vnc']]:
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                v.options(['run', *flags])
        for buttons, led in [(True, False), (False, True), (True, True)]:
            flags = (['--buttons'] if buttons else []) + (['--led'] if led else [])
            args = v.options(['run', *flags])
            self.assertFalse(args.poweroff)
            gpio = Mock()
            gpio.Button.return_value = contextlib.nullcontext(Mock())
            with patch.dict(sys.modules, {'gpiozero': gpio if buttons else None}), \
                    patch.object(v, 'check_board'), patch.object(v, 'boucle', return_value=False), \
                    patch.object(v, 'init_led') as init, patch('builtins.open', return_value=contextlib.nullcontext(1)), \
                    patch.object(v.fcntl, 'flock'), patch.object(v.subprocess, 'run') as system:
                v.run(args)
                self.assertEqual(init.called, led)
                self.assertEqual(gpio.Button.call_count, 2 if buttons else 0)
                if buttons:
                    gpio.Button.assert_any_call(3, pull_up=True)
                    gpio.Button.assert_any_call(17, pull_up=False)
                system.assert_not_called()

    def test_conflits(self):
        with patch.object(v.Path, 'read_text', return_value='Raspberry Pi 4 Model B'), \
                patch.object(v, 'cmd', return_value='3: ip pu | hi') as cmd:
            for path, conflict, free in [('/dev/i2c-1', '--buttons', '--led'),
                                         ('/sys/module/snd_bcm2835', '--led', '--buttons')]:
                with patch.object(v.Path, 'exists', lambda p: str(p) == path):
                    with self.assertRaises(SystemExit):
                        v.check_board(v.options(['check', conflict]))
                    v.check_board(v.options(['check', free]))
            self.assertEqual(cmd.call_count, 2)

    def test_led(self):
        self.assertEqual(v.luminosite((0, 2, 12)), (0, 2, 12))
        with patch.object(v, 'INTENSITE', 200):
            self.assertEqual(v.luminosite((0, 2, 12)), (0, 4, 24))
        self.assertEqual(v.vague(10), [v.REPOS]*5)
        for i in range(201):
            self.assertEqual(v.vague(i/50), v.vague(4-i/50))
        self.assertEqual(v.barre(3)[1], [(0, 9, 0)]*5)
        self.assertEqual(v.barre(8)[1], [(10, 0, 0)]*5)

    def test_logout(self):
        target = ('4', 'user', 1002)
        with patch.object(v, 'session', side_effect=[target, target, ('c2','greeter',104)]), \
                patch.object(v, 'active', return_value='4'), patch.object(v.time, 'sleep'), \
                patch.object(v, 'cmd', return_value='staff loxya') as cmd:
            self.assertTrue(v.deconnecter(v.cible()))
            self.assertEqual(cmd.call_args.args, ('loginctl', 'terminate-session', '4'))

    def test_ignorer(self):
        for session, groups in [(('c2','greeter',104),'loxya'), (('4','user',1002),'sudo loxya'),
                                (('4','user',1002),'staff'), (('5','user',1003),'loxya')]:
            with patch.object(v, 'session', return_value=session), patch.object(v,'cmd',return_value=groups) as cmd:
                self.assertFalse(v.deconnecter(('4','user',1002)))
                self.assertTrue(all(call.args[0]=='id' for call in cmd.call_args_list))
        with patch.object(v,'cmd') as cmd:
            self.assertFalse(v.deconnecter(None))
            cmd.assert_not_called()

    def test_ssh(self):
        with patch.object(v,'active',return_value='2'), patch.object(v,'cmd',
                return_value='Seat=seat0\nActive=yes\nRemote=yes\nType=tty\nUser=1000\nClass=user'):
            with self.assertRaises(ValueError):
                v.cible()


if __name__ == '__main__':
    unittest.main()
