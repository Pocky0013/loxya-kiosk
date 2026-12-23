"""Tests hors matériel. Aucune commande système ni bibliothèque GPIO requise."""
import contextlib
import io
import signal
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'hardware'))
import loxya_v6 as v


class Tests(unittest.TestCase):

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

    def test_lightdm(self):
        for ready in [True, False]:
            with patch.object(v, 'session', return_value=('4', 'user', 1002)), \
                    patch.object(v, 'environnement', return_value=['XDG_RUNTIME_DIR=/run/user/1002',
                                 'WAYLAND_DISPLAY=wayland-0', 'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1002/bus']), \
                    patch.object(v, 'is_active', side_effect=[False, ready]), \
                    patch.object(v, 'active', side_effect=['4', 'c2']), patch.object(v.time, 'sleep'), \
                    patch.object(v.subprocess, 'run'), patch.object(v, 'cmd') as cmd:
                if ready:
                    v.verrouiller()
                    self.assertEqual(cmd.call_args.args[-1], 'switch-to-greeter')
                else:
                    with self.assertRaises(RuntimeError):
                        v.verrouiller()
                    cmd.assert_not_called()

    def test_unlock(self):
        bus, child = Mock(), Mock()
        path = '/org/freedesktop/login1/session/_34'
        bus.call_sync.return_value.unpack.side_effect = [(path,), (':1.44',)]
        child.poll.return_value = None
        with patch.dict(sys.modules, {'gi.repository': SimpleNamespace(Gio=Mock(), GLib=Mock())}):
            v.listen_unlock(bus, '4', child)
        callback = bus.signal_subscribe.call_args.args[6]
        for sender, obj, method in [(':1.44', path, 'Lock'), (':1.44', path+'7', 'Unlock'),
                                    (':1.45', path, 'Unlock')]:
            callback(bus, sender, obj, v.LOGIN+'.Session', method, None, None)
        child.send_signal.assert_not_called()
        callback(bus, ':1.44', path, v.LOGIN+'.Session', 'Unlock', None, None)
        child.send_signal.assert_called_once_with(signal.SIGUSR1)


if __name__ == '__main__':
    unittest.main()
