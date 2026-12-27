#!/usr/bin/python3 -I
"""Gestion des utilisateurs Linux du terminal. Aucun accès au serveur Loxya."""
import grp
import os
import pwd
import re
import subprocess
import sys

PATH = '/opt/loxya-kiosk/users.py'


def valide(login):
    return bool(re.fullmatch('[a-z][a-z0-9_-]{0,30}', login)) and login not in ('root','loxya')


def creer(login, secret):
    if not valide(login) or len(secret) < 8 or any(c in secret for c in '\r\n\0:'):
        raise ValueError('Identifiant ou mot de passe incorrect.')
    try:
        pwd.getpwnam(login)
    except KeyError:
        pass
    else:
        raise ValueError('Ce compte existe déjà. Aucun changement.')
    grp.getgrnam('loxya')
    # Le compte reste sans mot de passe utilisable tant que la création est incomplète.
    subprocess.run(['/usr/sbin/adduser', '--disabled-password', '--comment', '', login],
                   stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['/usr/sbin/usermod', '-aG', 'loxya', login], check=True)
    subprocess.run(['/usr/sbin/chpasswd'], input=f'{login}:{secret}\n', text=True, check=True)


def interface():
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
    if grp.getgrnam('sudo').gr_gid not in os.getgroups():
        raise SystemExit('Compte de maintenance requis')
    win = Gtk.Window(title='Utilisateurs Loxya')
    win.set_border_width(26)
    win.set_default_size(480, 440)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    win.add(box)

    def label():
        lab = Gtk.Label(xalign=0)
        lab.set_line_wrap(True)
        lab.set_max_width_chars(54)
        box.pack_start(lab, False, False, 0)
        return lab

    label().set_markup('<big><b>Comptes du terminal</b></big>')
    liste = label()

    def actualiser():
        liste.set_text(' · '.join(sorted(grp.getgrnam('loxya').gr_mem)) or 'Aucun collaborateur')

    actualiser()
    label().set_text('Ajouter un accès Linux au kiosque. Les droits dans Loxya se gèrent séparément.')
    champs = []
    for titre in ('Identifiant Linux', 'Mot de passe Linux', 'Confirmer le mot de passe'):
        champ = Gtk.Entry(placeholder_text=titre)
        champ.set_visibility(not champs)
        box.pack_start(champ, False, False, 0)
        champs.append(champ)
    bouton = Gtk.Button(label='Créer le compte')
    bouton.get_style_context().add_class('suggested-action')
    box.pack_start(bouton, False, False, 0)
    info = label()

    def ajouter(*_):
        login, secret, confirmation = [c.get_text() for c in champs]
        if not valide(login):
            info.set_text('Commencer par une lettre minuscule. Utiliser a–z, 0–9, _ ou - (31 caractères maximum).')
            return
        if len(secret) < 8 or ':' in secret or secret != confirmation:
            info.set_text('Utiliser deux mots de passe identiques de 8 caractères minimum sans deux-points.')
            return
        for c in champs[1:]:
            c.set_text('')
        try:
            r = subprocess.run(['/usr/bin/pkexec', '--disable-internal-agent', '/usr/bin/python3',
                                '-I', PATH, '--create', login], input=secret, text=True,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError:
            info.set_text('Impossible de démarrer la demande d’autorisation.')
            return
        if r.returncode:
            info.set_text(r.stdout.strip() or 'Autorisation annulée ou indisponible. Utiliser la session de maintenance.')
            return
        actualiser()
        champs[0].set_text('')
        info.set_text(f'Compte {login} créé. Il peut maintenant se connecter depuis LightDM.')

    bouton.connect('clicked', ajouter)
    champs[-1].connect('activate', ajouter)
    win.connect('destroy', Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--create' and os.geteuid() == 0:
        try:
            creer(sys.argv[2], sys.stdin.read())
        except ValueError as exc:
            print(exc)
            sys.exit(1)
        except (KeyError, OSError, subprocess.CalledProcessError):
            print('Création incomplète. Vérifier le compte Linux et le groupe loxya avant de réessayer.')
            sys.exit(1)
    elif len(sys.argv) == 1 and os.geteuid() != 0:
        interface()
    else:
        sys.exit(1)
