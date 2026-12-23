#!/usr/bin/python3
"""Commandes et éclairage facultatifs du terminal. Voir docs/boitier.md."""
import argparse
import fcntl
import math
import os
from pathlib import Path
import pwd
import re
import select
import signal
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack

SCRIPT = Path(__file__).resolve()
PYTHON = '/usr/bin/python3'
LOGIN = 'org.freedesktop.login1'
BASE = '/org/freedesktop/login1'
LIGHTDM = '/org/freedesktop/DisplayManager/Seat0'
DUREE = 4.0


def setting(key, default, low, high):
    value = int(os.environ.get(key, default))
    if not low <= value <= high:
        raise SystemExit(f'{key} doit être compris entre {low} et {high}')
    return value


PAUSE = setting('LOXYA_PAUSE', 30, 0, 3600)
INTENSITE = setting('LOXYA_INTENSITE', 100, 10, 200)
SEUIL = 3.0
ANNULATION = 8.0
REPOS = (0, 0, 2)
NOIR = (0, 0, 0)


def vague(t):
    phase = (t % (DUREE + PAUSE)) / DUREE
    if phase >= 1:
        return [REPOS] * 5
    x = 2 - 4 * math.cos(2 * math.pi * phase)
    valeurs = [math.exp(-((i - x) / 1.05) ** 2) for i in range(5)]
    return [(0, round(2 * v), 2 + round(10 * v)) for v in valeurs]


def barre(d):
    if d >= ANNULATION:
        return 'Annulation', [(10, 0, 0)] * 5
    if d >= SEUIL:
        return 'Seuil atteint • relâcher', [(0, 9, 0)] * 5
    p = d * 5 / SEUIL
    leds = []
    for i in range(5):
        if p < i:
            leds.append(NOIR)
        else:
            v = min(1, p - i)
            leds.append((3 + round(9 * v), 1 + round(3 * v), 0))
    return 'Marche • progression', leds


def log(*args):
    print(*args, flush=True)


def cmd(*args):
    return subprocess.check_output(args, text=True, timeout=5).strip()


def active():
    return cmd('loginctl', 'show-seat', 'seat0', '-p', 'ActiveSession', '--value')


def session():
    sid = active()
    if not sid:
        raise ValueError("Aucune session sur seat0")
    fields = cmd('loginctl', 'show-session', sid, '-p', 'Seat', '-p', 'Active', '-p', 'User',
               '-p', 'Class', '-p', 'Type', '-p', 'Remote')
    p = dict(x.split('=', 1) for x in fields.splitlines() if '=' in x)
    if (p['Seat'], p['Active'], p['Remote'], p['Type']) != ('seat0', 'yes', 'no', 'wayland'):
        raise ValueError("Session locale Wayland indisponible")
    uid = int(p['User'])
    if uid <= 0 or p['Class'] not in ('user', 'greeter'):
        raise ValueError("Session incompatible")
    return sid, p['Class'], uid


def environnement(uid):
    runtime = Path('/run/user')/str(uid)
    sockets = [s for s in runtime.glob('wayland-*') if s.is_socket() and s.stat().st_uid == uid]
    if len(sockets) != 1:
        raise ValueError("Socket Wayland absent ou ambigu")
    return [
        'XDG_RUNTIME_DIR='+str(runtime), 'WAYLAND_DISPLAY='+sockets[0].name,
        'DBUS_SESSION_BUS_ADDRESS=unix:path='+str(runtime)+'/bus',
    ]


def lock_unit(sid):
    if not re.fullmatch('[A-Za-z0-9]+', sid):
        raise ValueError("Identifiant de session invalide")
    return f'loxya-verrou-{sid}.service'


def listen_unlock(bus, sid, child):
    """Le bus authentifie l'émetteur. Accepter uniquement Unlock sur l'objet de cette session."""
    from gi.repository import Gio, GLib
    path, = bus.call_sync(LOGIN, BASE, LOGIN+'.Manager', 'GetSession',
                          GLib.Variant('(s)', (sid,)), GLib.VariantType.new('(o)'),
                          Gio.DBusCallFlags.NONE, 3000, None).unpack()
    owner, = bus.call_sync('org.freedesktop.DBus', '/org/freedesktop/DBus',
                           'org.freedesktop.DBus', 'GetNameOwner', GLib.Variant('(s)', (LOGIN,)),
                           GLib.VariantType.new('(s)'), Gio.DBusCallFlags.NONE, 3000, None).unpack()

    def unlock(connection, sender, obj, interface, member, parameters, data):
        if sender != owner or interface != LOGIN+'.Session':
            return
        if obj != path or member != 'Unlock' or child.poll() is not None:
            return
        log('Demande Unlock de logind pour la session', sid)
        child.send_signal(signal.SIGUSR1)
    return bus.signal_subscribe(owner, LOGIN+'.Session', 'Unlock', path, None,
                                Gio.DBusSignalFlags.NONE, unlock, None)


def guard(sid):
    # Instance indépendante et non privilégiée, y compris si le service GPIO redémarre.
    from gi.repository import Gio, GLib
    if not os.geteuid() or session() != (sid, 'user', os.geteuid()):
        raise RuntimeError('Session locale modifiée')
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    notify = os.environ.pop('NOTIFY_SOCKET')
    if notify.startswith('@'):
        notify = chr(0)+notify[1:]
    args = ['/usr/bin/swaylock', '--config', '/dev/null', '--ready-fd', '1',
          '--color', '0B1628', '--indicator-idle-visible', '--ring-color', '008CFF']
    child = subprocess.Popen(args, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    with child.stdout as pipe:
        if not select.select([pipe], [], [], 7)[0] or pipe.read(1) != b'\n':
            raise RuntimeError('Verrou non confirmé')
    subscription = listen_unlock(bus, sid, child)
    log('Protection active pour la session', sid)
    loop = GLib.MainLoop()

    def check():
        if child.poll() is None:
            return True
        loop.quit()
        return False
    GLib.timeout_add(150, check)
    if child.poll() is None:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as c:
            c.sendto(b'READY=1', notify)
        loop.run()
    bus.signal_unsubscribe(subscription)
    return child.wait()


def is_active(unit):
    return subprocess.run(['systemctl', 'is-active', '--quiet', unit], timeout=4).returncode == 0


def verrouiller():
    sid, classe, uid = session()
    if classe == 'greeter':
        return
    unit = lock_unit(sid)
    if not is_active(unit):
        env = environnement(uid)
        # Type=notify attend READY=1 envoyé seulement après le verrouillage Wayland.
        subprocess.run(['systemd-run', '--quiet', '--collect', '--service-type=notify',
                        '--unit='+unit, '--uid='+str(uid), '--property=TimeoutStartSec=12s',
                        '--property=TimeoutStopSec=4s', '--expand-environment=no',
                        *['--setenv='+v for v in env], PYTHON, '-I', str(SCRIPT), 'guard', sid],
                       check=True, timeout=16)
    if active() != sid or not is_active(unit):
        raise RuntimeError('Session modifiée ou verrou non confirmé')
    log('Verrou confirmé', sid, '• demande LightDM')
    cmd('env', 'XDG_SEAT_PATH='+LIGHTDM, 'dm-tool', 'switch-to-greeter')
    for _ in range(24):
        time.sleep(.25)
        if active() != sid:
            return
    raise RuntimeError('Accueil non confirmé. Déverrouiller sur le fond bleu.')


def status():
    sid, classe, uid = session()
    if classe == 'user' and is_active(lock_unit(sid)):
        classe = 'greeter'
    return sid, classe, uid


def suivre_vnc(stop):
    # Même temporisation que l’essai. Ne jamais redimensionner un écran HDMI.
    last = None
    while not stop.wait(.7):
        try:
            sid = active()
            if not sid or sid == last:
                continue
            if last is None:
                last = sid
                continue
            if stop.wait(1) or active() != sid:
                continue
            # Le contrôleur natif peut avoir déjà détaché le compositeur.
            try:
                cmd('wayvncctl', '--socket=/run/wayvnc/wayvncctl.sock', 'detach')
            except subprocess.CalledProcessError as exc:
                log('WayVNC • détachement non confirmé', exc.returncode)
            last = sid
            if stop.wait(2) or active() != sid:
                continue
            current, classe, uid = session()
            if classe != 'user' or current != sid:
                continue
            env = ['sudo', '-n', '-H', '-u', pwd.getpwuid(uid).pw_name, 'env', *environnement(uid)]
            info = cmd(*env, 'wlr-randr')
            if [l.split()[0] for l in info.splitlines() if l and not l[0].isspace()] != ['NOOP-1']:
                continue
            if 'Scale: 1.000000' not in info or active() != sid:
                continue
            base = env+['wlr-randr', '--output', 'NOOP-1', '--scale']
            try:
                cmd(*base, '2')
                stop.wait(2)
            finally:
                cmd(*base, '1')
            log('VNC • sortie virtuelle rafraîchie')
        except Exception as exc:
            log('VNC', exc)


class Actions:

    def __init__(self):
        self.libre = None
        self.pret = False
        self.cadenas = False
        self.appui = None
        self.relache = None

    def lire(self, t, a, b):
        if not self.pret:
            if a or b:
                self.libre = None
            elif self.libre is None:
                self.libre = t
            elif t-self.libre >= .5:
                self.pret = True
            return
        # Un appui simultané ne doit lancer aucune des deux actions.
        if (a and b) or (a and self.appui is not None) or (b and self.cadenas):
            self.__init__()
            return
        if a:
            self.cadenas = True
            return
        if self.cadenas:
            self.__init__()
            return 'lock'
        if b:
            if self.relache is not None:
                self.__init__()
            elif self.appui is None:
                self.appui = t
            return
        if self.appui is not None:
            if self.relache is None:
                self.relache = t
            if t-self.relache >= .12:
                d = self.relache-self.appui
                self.__init__()
                if SEUIL <= d < ANNULATION:
                    return 'off'


def fond(t, etat, origine, confirmation):
    if etat == 'greeter':
        v = round(5-3*math.cos(2*math.pi*t/4))
        return [(v, round(v/3), 0)]*5
    if etat != 'user':
        return [(round(4+3*math.sin(3*t)), 0, 0)]*5
    if t < confirmation:
        return [(0, 8, 0)]*5
    return vague(max(0, t-origine))


def boucle(a, b, afficher, arret):
    actions = Actions()
    etat = None
    depart = origine = time.monotonic()
    confirmation = erreur = prochain = 0
    verification = demande = None
    with ThreadPoolExecutor(max_workers=2) as pool:
        while True:
            t = time.monotonic()
            if afficher and verification is None and t >= prochain:
                verification = pool.submit(status)
                prochain = t+1
            if verification is not None and verification.done():
                try:
                    sid, nouveau, uid = verification.result()
                except Exception as exc:
                    if etat != 'inconnu':
                        log('Session', exc)
                    nouveau = 'inconnu'
                verification = None
                if nouveau != etat:
                    if nouveau == 'user' and etat == 'greeter':
                        confirmation = t+.85
                        origine = confirmation
                    etat = nouveau
                    log('État', etat)
            if demande is not None and demande.done():
                try:
                    demande.result()
                except Exception as exc:
                    log('Cadenas', exc)
                    erreur = t+2
                demande = None
                prochain = 0
            x, y = (a.is_pressed, b.is_pressed) if a is not None else (False, False)
            action = actions.lire(t, x, y)
            if action == 'lock' and demande is None:
                demande = pool.submit(verrouiller)
            elif action == 'off':
                if arret and demande is None:
                    log('Arrêt confirmé au relâchement')
                    return True
                log('Arrêt simulé ou verrouillage en cours')
            if not afficher:
                time.sleep(.02)
                continue
            if x or y:
                origine = t+.4
            if x and y:
                leds = [(5, 0, 5)]*5
            elif actions.appui is not None:
                d = (actions.relache if actions.relache is not None else t)-actions.appui
                leds = barre(d)[1]
            elif t < erreur:
                leds = [(9, 0, 0)]*5
            elif demande is not None or x:
                leds = [(8, 3, 0)]*5
            else:
                if t-depart < 3*DUREE and origine == depart:
                    leds = vague((t-depart)%DUREE)
                else:
                    leds = fond(t, etat, origine, confirmation)
            afficher(leds)
            time.sleep(max(0, t+.02-time.monotonic()))


def check_board(args):
    if 'Raspberry Pi 4 Model B' not in Path('/proc/device-tree/model').read_text():
        raise SystemExit('Le module V6 cible le Raspberry Pi 4B.')
    if args.buttons:
        info = cmd('pinctrl', 'get', '3')
        if not re.search(r'\bip\b', info) or Path('/dev/i2c-1').exists():
            raise SystemExit('GPIO3 doit rester en entrée, I2C1 désactivé • ' + info)
    if args.led and Path('/sys/module/snd_bcm2835').exists():
        raise SystemExit('Conflit PWM avec le pilote audio analogique. Voir docs/boitier.md.')


def luminosite(rgb):
    # Pourcentage des faibles valeurs du prototype, avec un minimum visible.
    return tuple(max(1, round(c * INTENSITE / 100)) if c else 0 for c in rgb)


def init_led(stack):
    import rpi_ws281x as lib
    strip = lib.PixelStrip(5, 18, 800000, 10, False, 255, 0,
                           strip_type=lib.ws.WS2811_STRIP_GRB)
    strip.begin()

    def afficher(leds):
        for i, rgb in enumerate(leds):
            strip.setPixelColor(i, lib.Color(*luminosite(rgb)))
        strip.show()

    def eteindre():
        for _ in range(5):
            afficher([NOIR]*5)
            time.sleep(.05)

    stack.callback(eteindre)
    return afficher


def run(args):
    check_board(args)
    with ExitStack() as stack:
        # Même verrou que les essais V5 et V6 sur carte SD.
        verrou = stack.enter_context(open('/run/loxya-v5.lock', 'a'))
        fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
        a = b = None
        if args.buttons:
            os.environ['GPIOZERO_PIN_FACTORY'] = 'lgpio'
            from gpiozero import Button
            a = stack.enter_context(Button(17, pull_up=False))
            b = stack.enter_context(Button(3, pull_up=True))
        afficher = init_led(stack) if args.led else None
        if args.vnc and not is_active('loxya-vnc-follow.service'):
            stop = threading.Event()
            stack.callback(stop.set)
            threading.Thread(target=suivre_vnc, args=(stop,)).start()
            log('Suivi VNC intégré')
        log('V6 • boutons', args.buttons, '• ruban', args.led, '• arrêt réel', args.poweroff)
        off = boucle(a, b, afficher, args.poweroff)
    if off:
        subprocess.run(['systemctl', '--no-block', 'poweroff'], check=True)


def options(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['run', 'guard', 'check'])
    parser.add_argument('sid', nargs='?')
    for flag in ('buttons', 'led', 'poweroff', 'vnc'):
        parser.add_argument('--'+flag, action='store_true')
    args = parser.parse_args(argv)
    if args.mode == 'guard':
        if not args.sid:
            parser.error('Identifiant de session requis')
        lock_unit(args.sid)
    elif args.sid or not (args.buttons or args.led):
        parser.error('Choisir --buttons et/ou --led')
    elif (args.poweroff or args.vnc) and not args.buttons:
        parser.error('Arrêt et suivi VNC réservés au profil avec boutons')
    return args


def quitter(*_):
    raise KeyboardInterrupt


if __name__ == '__main__':
    args = options()
    if args.mode == 'guard':
        raise SystemExit(guard(args.sid))
    if args.mode == 'check':
        check_board(args)
        raise SystemExit(0)
    if os.geteuid():
        raise SystemExit('Lancer via le service loxya-v6')
    signal.signal(signal.SIGTERM, quitter)
    try:
        run(args)
    except KeyboardInterrupt:
        pass
