#!/usr/bin/python3 -I
"""Comptes locaux du kiosque. Aucun accès au serveur Loxya."""
import grp
import json
import select
import os
from pathlib import Path
import pwd
import re
import subprocess
import sys
import unicodedata

PATH = '/opt/loxya-kiosk/users.py'
LOCAL = Path('/opt/loxya-kiosk/manage-local')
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


def verifier_dossier(login, uid):
    home = Path('/home') / login
    user = pwd.getpwnam(login)
    if (user.pw_dir != str(home) or user.pw_uid != uid or home.resolve() != home
            or not home.is_dir() or home.stat().st_uid != uid):
        raise ValueError('Dossier personnel inhabituel ou absent. Suppression refusée.')
    for other in pwd.getpwall():
        if other.pw_name != login and (other.pw_uid == uid or
                                      Path(other.pw_dir).is_relative_to(home)):
            raise ValueError('Dossier ou identifiant numérique partagé. Suppression refusée.')
    mounts = Path('/proc/self/mountinfo').read_text(errors='replace')
    if any(Path(line.split()[4]).is_relative_to(home) for line in mounts.splitlines()):
        raise ValueError('Démonter les volumes du dossier personnel avant de supprimer le compte.')


def gerer(action, login, uid, secret=''):
    if collaborateur(login) != uid:
        raise ValueError('Compte modifié. Actualiser la liste.')
    path = marker(login, uid)
    if action == 'delete':
        if secret != login:
            raise ValueError('Confirmation incorrecte.')
        connected = sessions(local=False)
        if connected is None or str(uid) in connected:
            raise ValueError('Fermer toutes les sessions du compte et vérifier son état avant la suppression.')
        verifier_dossier(login, uid)
        try:
            subprocess.run(['/usr/sbin/userdel', '--remove', login], check=True)
        except subprocess.CalledProcessError as exc:
            if exc.returncode == 8:
                raise ValueError('Ce compte est encore utilisé. Fermer ses applications puis réessayer.') from exc
            raise
        path.unlink(missing_ok=True)
    elif action == 'password':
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


def sessions(local=True):
    try:
        output = subprocess.check_output(['/usr/bin/loginctl', 'list-sessions', '--no-legend',
                                          '--no-pager'], text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return {fields[1] for line in output.splitlines()
            if len(fields := line.split()) >= 4 and (not local or fields[3] == 'seat0')}


def operation(action, login, uid, value):
    try:
        if action == 'create':
            creer(login, value)
        else:
            gerer(action, login, uid, value)
    except ValueError as exc:
        return str(exc)
    except (KeyError, OSError, subprocess.SubprocessError) as exc:
        if isinstance(exc, subprocess.CalledProcessError) and exc.cmd[0] == '/usr/sbin/chpasswd':
            return 'Mot de passe refusé par Linux. Sélectionner le compte et réessayer avec un autre mot de passe.'
        return 'Opération incomplète. Actualiser et vérifier le compte Linux.'
    return ''


def servir(source, destination, timeout=300, once=False):
    # Seuls les deux tubes privés de la fenêtre sont utilisés.
    while select.select([source], [], [], timeout)[0]:
        raw = source.readline(65537)
        if not raw or len(raw) > 65536 or not raw.endswith(b'\n'):
            return
        try:
            request = json.loads(raw)
        except ValueError:
            return
        if (not isinstance(request, list) or len(request) != 4
                or not all(isinstance(request[i], str) for i in (0, 1, 3))
                or type(request[2]) is not int):
            return
        result = operation(*request)
        del raw, request
        destination.write(json.dumps(result).encode() + b'\n')
        destination.flush()
        if once:
            return


class Autorisation:
    process = None

    def fermer(self):
        child, self.process = self.process, None
        if child is not None:
            child.stdin.close()
            child.stdout.close()
            child.wait()

    def demander(self, action, login, uid, value):
        data = json.dumps([action, login, uid, value]).encode() + b'\n'
        if len(data) > 65536:
            return 'Saisie trop longue.'
        try:
            if LOCAL.is_file():
                result = subprocess.run(['/usr/bin/pkexec', '--disable-internal-agent', str(LOCAL)],
                                        input=data, stdout=subprocess.PIPE)
                if result.returncode or not result.stdout:
                    return 'Autorisation refusée ou opération interrompue. Actualiser la liste.'
                return json.loads(result.stdout)
            if self.process is None or self.process.poll() is not None:
                self.fermer()
                self.process = subprocess.Popen(
                    ['/usr/bin/pkexec', '--disable-internal-agent', '/usr/bin/python3',
                     '-I', PATH, '--manage'], stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, bufsize=0)
            child = self.process
            if child.stdin.write(data) != len(data):
                raise OSError
            reply = child.stdout.readline()
            if reply:
                return json.loads(reply)
            code = child.wait()
            if code in (126, 127):
                return 'Autorisation annulée ou refusée.'
        except (OSError, ValueError):
            pass
        self.fermer()
        return 'Autorisation expirée ou interrompue. Vérifier la liste avant de réessayer.'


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
    label(box, 'Mode administrateur local. Verrouiller le bureau avant de quitter le poste.' if LOCAL.is_file() else 'Autorisation administrateur valable dans cette fenêtre jusqu’à 5 minutes sans modification. Fermer pour terminer.')
    info = label(box, 'Les comptes Linux et les accès au site Loxya se gèrent séparément.')

    def selected():
        model, it = view.get_selection().get_selected()
        return list(model[it]) if it is not None else None

    def selection(*_):
        item = selected()
        reset.set_sensitive(bool(item and not item[4]))
        remove.set_sensitive(bool(item and item[2] == 'Fermée'))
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

    auth = Autorisation()

    def execute(action, login, uid, secret=''):
        error = auth.demander(action, login, uid, secret)
        refresh()
        if error:
            info.set_text(error)
            return
        messages = {'delete': 'Compte et dossier personnel supprimés', 'create': 'Compte créé', 'password': 'Mot de passe modifié',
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
        if not LOCAL.is_file():
            label(body, 'Linux demande le mot de passe administrateur au premier changement et après 5 minutes d’inactivité.')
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

    def supprimer(*_):
        name, _, _, uid, _ = selected()
        dialog = Gtk.Dialog(title='Suppression définitive', transient_for=win, modal=True)
        dialog.add_button('Annuler', Gtk.ResponseType.CANCEL)
        confirm = dialog.add_button('Supprimer définitivement', Gtk.ResponseType.OK)
        confirm.get_style_context().add_class('destructive-action')
        confirm.set_sensitive(False)
        body = dialog.get_content_area()
        body.set_border_width(16)
        body.set_spacing(10)
        label(body, f'Le compte Linux {name}, ses fichiers dans /home/{name}, son profil Chromium et sa boîte mail locale seront effacés. Cette action est irréversible. Le compte sur le site Loxya reste intact.')
        label(body, f'Pour confirmer, retaper exactement « {name} ».')
        entry = Gtk.Entry()
        entry.connect('changed', lambda e: confirm.set_sensitive(e.get_text() == name))
        body.add(entry)
        dialog.show_all()
        answer = dialog.run()
        typed = entry.get_text()
        dialog.destroy()
        if answer == Gtk.ResponseType.OK and typed == name:
            execute('delete', name, uid, typed)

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
    remove = button(actions, 'Supprimer…', supprimer)
    remove.set_tooltip_text('La session doit être fermée. Actualiser après la déconnexion.')
    view.get_selection().connect('changed', selection)
    refresh()
    win.connect('destroy', Gtk.main_quit)
    win.show_all()
    try:
        Gtk.main()
    finally:
        auth.fermer()


if __name__ == '__main__':
    if sys.argv[1:] in (['--manage'], ['--once']) and os.geteuid() == 0:
        caller = pwd.getpwuid(int(os.environ['PKEXEC_UID']))
        if grp.getgrnam('sudo').gr_gid not in os.getgrouplist(caller.pw_name, caller.pw_gid):
            sys.exit(1)
        # Réserver le protocole au gestionnaire, sans le transmettre aux outils système.
        with os.fdopen(os.dup(0), 'rb', buffering=0) as source, os.fdopen(os.dup(1), 'wb') as destination:
            with open(os.devnull, 'r+b') as null:
                os.dup2(null.fileno(), 0)
                os.dup2(null.fileno(), 1)
            servir(source, destination, once=sys.argv[1] == '--once')
    elif len(sys.argv) == 1 and os.geteuid() != 0:
        interface()
    else:
        sys.exit(1)
