"""Exécution contrôlée des outils externes.

- jamais de shell : la commande est une liste d'arguments ;
- délai obligatoire ; à expiration, tout le groupe de processus est arrêté (POSIX : session dédiée,
  SIGTERM puis SIGKILL ; Windows : taskkill /T) ;
- entrée standard fermée (aucune attente interactive) ;
- sorties capturées dans des fichiers temporaires (pas de blocage de tube), puis masquées avant écriture
  du journal ;
- sous Windows, les scripts .bat/.cmd sont interprétés par cmd.exe : les arguments contenant des
  métacaractères cmd sont refusés pour éviter toute injection.
"""

import os
import shutil
import signal
import subprocess
import tempfile
import time

WINDOWS = os.name == "nt"
MAX_CAPTURE_BYTES = 64 * 1024 * 1024
_BATCH_UNSAFE = set('&|<>^"%!\r\n')


def resolve_executable(names, workdir):
    """Premier exécutable disponible. Retourne (chemin ou None, notes)."""
    notes = []
    for name in names:
        if name.startswith("./"):
            base = os.path.normpath(os.path.join(workdir, name[2:]))
            candidates = ([base + ext for ext in (".cmd", ".bat", ".exe")] + [base]) if WINDOWS else [base]
            for candidate in candidates:
                if not os.path.isfile(candidate):
                    continue
                if WINDOWS or os.access(candidate, os.X_OK):
                    return candidate, notes
                notes.append("%s présent mais non exécutable (chmod +x)" % name)
        else:
            found = shutil.which(name)
            if found:
                return found, notes
    return None, notes


def unsafe_batch_argument(executable, args):
    """Argument refusé si l'exécutable est un script batch Windows ; None si tout est sûr."""
    if not (WINDOWS and executable.lower().endswith((".bat", ".cmd"))):
        return None
    for arg in args:
        if any(char in _BATCH_UNSAFE for char in arg):
            return arg
    return None


def _kill_tree(process):
    if WINDOWS:
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False)
        except (OSError, subprocess.SubprocessError):
            process.kill()
        return
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except OSError:
            return
        try:
            process.wait(timeout=10)
            return
        except subprocess.TimeoutExpired:
            continue


def _read_capture(handle):
    handle.seek(0)
    data = handle.read(MAX_CAPTURE_BYTES + 1)
    truncated = len(data) > MAX_CAPTURE_BYTES
    return data[:MAX_CAPTURE_BYTES].decode("utf-8", "replace"), truncated


def run(argv, cwd, timeout, env=None):
    """Exécute argv ; retourne {exit_code, timed_out, duration_seconds, error, stdout, stderr, truncated}."""
    started = time.monotonic()
    result = {"exit_code": None, "timed_out": False, "duration_seconds": 0.0, "error": None,
              "stdout": "", "stderr": "", "truncated": False}
    kwargs = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, **kwargs)
        except OSError as exc:
            result["error"] = "lancement impossible : %s" % exc
            return result
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            result["timed_out"] = True
            _kill_tree(process)
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                result["error"] = "processus impossible à arrêter (pid %d)" % process.pid
        except KeyboardInterrupt:
            _kill_tree(process)
            raise
        result["exit_code"] = None if result["timed_out"] else process.returncode
        result["duration_seconds"] = round(time.monotonic() - started, 2)
        result["stdout"], truncated_out = _read_capture(out)
        result["stderr"], truncated_err = _read_capture(err)
        result["truncated"] = truncated_out or truncated_err
    return result


def tool_environment():
    """Environnement transmis aux outils : celui de l'appelant, sans couleurs ANSI."""
    env = dict(os.environ)
    env.setdefault("NO_COLOR", "1")
    env.setdefault("FORCE_COLOR", "0")
    return env


def write_log(path, header, result, redactor):
    lines = list(header)
    lines.append("exit_code: %s" % result.get("exit_code"))
    lines.append("timed_out: %s" % result.get("timed_out"))
    lines.append("duration_seconds: %s" % result.get("duration_seconds"))
    if result.get("error"):
        lines.append("error: %s" % result["error"])
    if result.get("truncated"):
        lines.append("note: sortie tronquée à %d octets" % MAX_CAPTURE_BYTES)
    lines.append("")
    lines.append("----- stdout -----")
    lines.append(result.get("stdout") or "")
    lines.append("----- stderr -----")
    lines.append(result.get("stderr") or "")
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(redactor("\n".join(lines)))
