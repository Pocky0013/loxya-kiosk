#!/usr/bin/python3 -I
"""Comptes locaux du kiosque. Aucun accès au serveur Loxya."""
import grp
import os
from pathlib import Path
import pwd
import re
import subprocess
import sys
import unicodedata

PATH = '/opt/loxya-kiosk/users.py'
STATE = Path('/var/lib/loxya-kiosk/suspended')
INVALID = 'Identifiant Linux invalide. Commencer par une lettre, puis utiliser a–z, 0–9, _ ou - (31 caractères maximum).'


def suggestion(name):
    plain = unicodedata.normalize('NFD', name.strip().lower())
    return ''.join(c for c in plain if not unicodedata.combining(c))


def valide(login):
    return bool(re.fullmatch('[a-z][a-z0-9_-]{0,30}', login)) and login not in ('root', 'loxya')


def verifier(secret, confirmation):
    if not secret or any(c in secret for c in '\r\n\0'):
        raise ValueError('Saisir un mot de passe non vide sur une ligne.')
    if secret != confirmation:
        if unicodedata.normalize('NFC', secret) == unicodedata.normalize('NFC', confirmation):
            raise ValueError('Les accents sont encodés différemment. Retaper les deux champs avec le même clavier.')
        if secret.strip() == confirmation.strip():
            raise ValueError('Un espace en début ou fin diffère. Vérifier les deux saisies.')
        if secret.casefold() == confirmation.casefold():
            raise ValueError('Vérifier les majuscules et minuscules dans les deux saisies.')
        raise ValueError('Les deux saisies diffèrent. Vérifier les caractères et la disposition du clavier.')


def montrer(case, first, second):
    for field in (first, second):
        field.set_visibility(case.get_active())


def collaborateur(login):
    if not valide(login) or login not in grp.getgrnam('loxya').gr_mem:
        raise ValueError('Compte hors kiosque.')
    user = pwd.getpwnam(login)
    groups = os.getgrouplist(login, user.pw_gid)
    if (not 1000 <= user.pw_uid < 60000 or user.pw_name != login
            or str(user.pw_uid) == os.getenv('PKEXEC_UID')
            or grp.getgrnam('sudo').gr_gid in groups or 0 in groups):
        raise ValueError('Compte protégé.')
    return user.pw_uid


def marker(login, uid):
    return STATE / f'{login}-{uid}'


def changer(login, secret):
    # chpasswd sépare au premier deux-points. Ne jamais passer le secret en argument.
    verifier(secret, secret)
    subprocess.run(['/usr/sbin/chpasswd'], input=f'{login}:{secret}\n',
                   text=True, encoding='utf-8', check=True)


def creer(login, secret):
    if not valide(login):
        raise ValueError(INVALID)
    verifier(secret, secret)
    try:
        pwd.getpwnam(login)
    except KeyError:
        pass
    else:
        raise ValueError('Ce compte existe déjà. Utiliser la liste pour le modifier.')
    grp.getgrnam('loxya')
    subprocess.run(['/usr/sbin/adduser', '--disabled-password', '--comment', '', login],
                   stdin=subprocess.DEVNULL, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(['/usr/sbin/usermod', '-aG', 'loxya', login], check=True)
    changer(login, secret)


def expiration(login):
    out = subprocess.check_output(['/usr/bin/chage', '-i', '-l', login],
                                  text=True, env=dict(os.environ, LC_ALL='C'))
    for line in out.splitlines():
        key, _, value = line.partition(':')
        if key.strip() == 'Account expires':
            return value.strip()
    raise ValueError('Date d’expiration indisponible.')


def gerer(action, login, uid, secret=''):
    if collaborateur(login) != uid:
        raise ValueError('Compte modifié. Actualiser la liste.')
    path = marker(login, uid)
    if action == 'password':
        if path.exists():
            raise ValueError('Réactiver le compte avant de modifier son mot de passe.')
        changer(login, secret)
    elif action == 'pause':
        if path.exists() or expiration(login) != 'never':
            raise ValueError('Ce compte possède déjà une échéance. Aucun changement.')
        STATE.mkdir(mode=0o755, exist_ok=True)
        path.touch(exist_ok=False)
        try:
            subprocess.run(['/usr/bin/chage', '-E', '1', login], check=True)
        except (OSError, subprocess.CalledProcessError):
            path.unlink()
            raise
    elif action == 'resume':
        if not path.is_file() or expiration(login) != '1970-01-02':
            raise ValueError('Suspension absente ou modifiée en dehors du terminal.')
        subprocess.run(['/usr/bin/chage', '-E', '-1', login], check=True)
        path.unlink()
    else:
        raise ValueError('Action inconnue.')


def sessions():
    try:
        output = subprocess.check_output(['/usr/bin/loginctl', 'list-sessions', '--no-legend',
                                          '--no-pager'], text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return {fields[1] for line in output.splitlines()
            if len(fields := line.split()) >= 4 and fields[3] == 'seat0'}


def interface():
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
    if grp.getgrnam('sudo').gr_gid not in os.getgroups():
        raise SystemExit('Compte de maintenance requis')
    win = Gtk.Window(title='Utilisateurs Loxya')
    win.set_border_width(20)
    win.set_default_size(610, 400)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    win.add(box)

    def label(parent, text=''):
        lab = Gtk.Label(label=text, xalign=0)
        lab.set_line_wrap(True)
        lab.set_max_width_chars(62)
        parent.pack_start(lab, False, False, 0)
        return lab

    def button(parent, title, fn):
        btn = Gtk.Button(label=title)
        btn.connect('clicked', fn)
        parent.pack_start(btn, False, False, 0)
        return btn

    def row():
        line = Gtk.Box(spacing=8)
        box.pack_start(line, False, False, 0)
        return line

    header = row()
    label(header).set_markup('<big><b>Comptes du terminal</b></big>')
    header.pack_start(Gtk.Label(), True, True, 0)
    store = Gtk.ListStore(str, str, str, int, bool)
    view = Gtk.TreeView(model=store)
    for i, title in enumerate(['Identifiant', 'Accès au terminal', 'Session locale']):
        col = Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=i)
        col.set_expand(True)
        view.append_column(col)
    scroll = Gtk.ScrolledWindow()
    scroll.add(view)
    box.pack_start(scroll, True, True, 0)
    actions = row()
    info = label(box, 'Les comptes Linux et les accès au site Loxya se gèrent séparément.')

    def selected():
        model, it = view.get_selection().get_selected()
        return list(model[it]) if it is not None else None

    def selection(*_):
        item = selected()
        reset.set_sensitive(bool(item and not item[4]))
        status.set_sensitive(bool(item))
        status.set_label('Réactiver' if item and item[4] else 'Suspendre')

    def refresh(*_):
        store.clear()
        connected = sessions()
        for name in sorted(grp.getgrnam('loxya').gr_mem):
            try:
                uid = collaborateur(name)
            except (KeyError, ValueError):
                continue
            paused = marker(name, uid).exists()
            state = 'Indéterminée' if connected is None else ('Ouverte' if str(uid) in connected else 'Fermée')
            store.append([name, 'Suspendu' if paused else 'Autorisé', state, uid, paused])
        selection()

    def execute(action, login, uid, secret=''):
        try:
            res = subprocess.run(['/usr/bin/pkexec', '--disable-internal-agent', '/usr/bin/python3',
                                  '-I', PATH, action, login, str(uid)], input=secret, encoding='utf-8',
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except OSError:
            info.set_text('Autorisation système indisponible.')
            return
        refresh()
        if res.returncode:
            info.set_text(res.stdout.strip() or 'Autorisation annulée ou indisponible.')
            return
        messages = {'create': 'Compte créé', 'password': 'Mot de passe modifié',
                    'pause': 'Nouvelles connexions suspendues', 'resume': 'Accès rétabli'}
        info.set_text(f'{login} — {messages[action]}.')

    def form(create):
        item = selected()
        title = 'Ajouter un collaborateur' if create else 'Mot de passe de ' + item[0]
        dialog = Gtk.Dialog(title=title, transient_for=win, modal=True)
        dialog.set_default_size(420, -1)
        dialog.add_button('Annuler', Gtk.ResponseType.CANCEL)
        dialog.add_button('Créer' if create else 'Enregistrer', Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.OK)
        body = dialog.get_content_area()
        body.set_border_width(16)
        body.set_spacing(10)
        if create:
            name = Gtk.Entry(placeholder_text='Identifiant Linux')
            body.add(name)
            preview = label(body)
            name.connect('changed', lambda e: preview.set_text('Identifiant de connexion → ' + suggestion(e.get_text())))
        first, second = Gtk.Entry(), Gtk.Entry()
        for field, title in [(first, 'Mot de passe Linux'), (second, 'Confirmer le mot de passe')]:
            field.set_placeholder_text(title)
            field.set_visibility(False)
            field.set_activates_default(True)
            body.add(field)
        reveal = Gtk.CheckButton(label='Afficher les deux saisies')
        reveal.connect('toggled', montrer, first, second)
        body.add(reveal)
        error = label(body)
        second.connect('changed', lambda _: error.set_text(''))
        first.connect('changed', lambda _: error.set_text(''))
        dialog.show_all()
        while dialog.run() == Gtk.ResponseType.OK:
            login = suggestion(name.get_text()) if create else item[0]
            if not valide(login):
                error.set_text(INVALID)
                continue
            try:
                verifier(first.get_text(), second.get_text())
            except ValueError as exc:
                error.set_text(str(exc))
                continue
            secret = first.get_text()
            dialog.destroy()
            execute('create' if create else 'password', login, 0 if create else item[3], secret)
            return
        dialog.destroy()

    def toggle(*_):
        name, _, _, uid, paused = selected()
        question = ('Réactiver' if paused else 'Suspendre') + f' le compte Linux {name} ?'
        dialog = Gtk.MessageDialog(transient_for=win, modal=True, message_type=Gtk.MessageType.QUESTION,
                                   buttons=Gtk.ButtonsType.OK_CANCEL, text=question)
        dialog.format_secondary_text('Les données sont conservées. Une suspension bloque les nouvelles connexions Linux et laisse les sessions ouvertes.')
        answer = dialog.run()
        dialog.destroy()
        if answer == Gtk.ResponseType.OK:
            execute('resume' if paused else 'pause', name, uid)

    button(header, 'Actualiser', refresh)
    button(header, 'Ajouter', lambda _: form(True)).get_style_context().add_class('suggested-action')
    reset = button(actions, 'Changer le mot de passe', lambda _: form(False))
    status = button(actions, 'Suspendre', toggle)
    view.get_selection().connect('changed', selection)
    refresh()
    win.connect('destroy', Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == '__main__':
    if len(sys.argv) == 4 and os.geteuid() == 0:
        try:
            action, login, uid = sys.argv[1:]
            secret = sys.stdin.buffer.read().decode('utf-8')
            if action == 'create':
                creer(login, secret)
            else:
                gerer(action, login, int(uid), secret)
        except ValueError as exc:
            print(exc)
            sys.exit(1)
        except (KeyError, OSError, subprocess.SubprocessError) as exc:
            if isinstance(exc, subprocess.CalledProcessError) and exc.cmd[0] == '/usr/sbin/chpasswd':
                print('Mot de passe refusé par Linux. Sélectionner le compte et réessayer avec un autre mot de passe.')
            else:
                print('Opération incomplète. Actualiser et vérifier le compte Linux.')
            sys.exit(1)
    elif len(sys.argv) == 1 and os.geteuid() != 0:
        interface()
    else:
        sys.exit(1)
