import sys
import webbrowser
from pathlib import Path

import webview

import core
import i18n

VERSION = "dev"
try:
    from version import VERSION  # écrit par GitHub à chaque build
except ImportError:
    pass

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))


def safe(fn):
    def wrapper(*a):
        try:
            return {"ok": True, "data": fn(*a)}
        except Exception as e:
            return {"ok": False, "error": getattr(e, "message", None) or str(e)}
    wrapper.__name__ = fn.__name__
    return wrapper


class Api:
    def __init__(self):
        self._window, self._cloud, self._grabber = None, None, core.Grabber()
        i18n.current = core.load("settings.bin", {}).get("lang", "en")

    def _c(self):
        if not self._cloud:
            cfg = core.load("account.bin", None)
            if not cfg:
                raise ValueError(i18n.tr("Connect your Oracle account first."))
            self._cloud = core.Cloud(cfg)
        return self._cloud

    @safe
    def info(self):
        cfg = core.load("account.bin", None)
        return {"version": VERSION, "region": cfg["region"] if cfg else None,
                "lang": core.load("settings.bin", {}).get("lang")}

    @safe
    def set_language(self, lang):
        if lang not in i18n.LANGS:
            raise ValueError(lang)
        i18n.current = lang
        core.save("settings.bin", {"lang": lang})

    @safe
    def pick_pem(self):
        r = self._window.create_file_dialog(webview.OPEN_DIALOG)
        return Path(r[0]).read_text() if r else None

    @safe
    def open_oracle(self):
        webbrowser.open("https://cloud.oracle.com/identity/domains/my-profile/api-keys")

    @safe
    def api_public_key(self):
        return core.api_key()["public"]

    @safe
    def export_api_key(self):
        cfg = core.load("account.bin", None)
        private = cfg["key_content"] if cfg else core.api_key()["private"]
        r = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="oracle_api_key.pem")
        if not r:
            return None
        path = Path(r if isinstance(r, str) else r[0])
        path.write_bytes(private.encode())
        return str(path)

    @safe
    def connect(self, text, pem):
        cfg = core.parse_config(text, pem or core.api_key()["private"])
        cloud = core.Cloud(cfg)
        cloud.ads()  # vérifie que la connexion marche
        core.save("account.bin", cfg)
        self._cloud = cloud
        return cfg["region"]

    @safe
    def disconnect(self):
        self._grabber.stop()
        (core.DATA / "account.bin").unlink(missing_ok=True)
        self._cloud = None

    @safe
    def machines(self):
        return {"list": self._c().instances(), "usage": self._c().usage()}

    @safe
    def action(self, instance_id, what):
        self._c().action(instance_id, what)

    @safe
    def images(self, shape):
        return self._c().images(shape)

    @safe
    def keys(self):
        return core.load("keys.bin", [])

    @safe
    def add_key(self, name):
        return core.new_key(name)

    @safe
    def delete_key(self, key_id):
        core.save("keys.bin", [k for k in core.load("keys.bin", []) if k["id"] != key_id])

    @safe
    def export_key(self, key_id):
        k = next(k for k in core.load("keys.bin", []) if k["id"] == key_id)
        r = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename="id_ed25519")
        if not r:
            return None
        path = Path(r if isinstance(r, str) else r[0])
        path.write_bytes(k["private"].encode())
        return str(path)

    @safe
    def start(self, form):
        keys = core.load("keys.bin", [])
        key = next((k for k in keys if k["id"] == form["key"]), None) or core.new_key("key-" + form["name"])
        a1 = form["shape"] == core.A1
        spec = {"name": form["name"].strip() or "my-server", "shape": form["shape"], "image": form["image"],
                "ocpus": int(form["ocpus"]) if a1 else 1, "ram": int(form["ram"]) if a1 else 1,
                "disk": int(form["disk"]), "public_key": key["public"]}
        if not spec["image"]:
            raise ValueError(i18n.tr("Choose an operating system."))
        if not 50 <= spec["disk"] <= core.MAX_DISK:
            raise ValueError(i18n.tr("The disk must be between 50 and 200 GB."))
        self._grabber.start(self._c(), spec, int(form["delay"]), bool(form["loop"]))

    @safe
    def stop(self):
        self._grabber.stop()

    @safe
    def status(self):
        return self._grabber.state


def main():
    if "--selftest" in sys.argv:  # utilisé par GitHub pour vérifier l'exe
        core.oci.core.ComputeClient, core.oci.identity.IdentityClient
        assert (BASE / "ui" / "index.html").exists()
        return
    api = Api()
    api._window = webview.create_window("Oracle Cloud Manager (unofficial)",
                                        str(BASE / "ui" / "index.html"), js_api=api,
                                        width=1060, height=760, min_size=(820, 600))
    webview.start()


if __name__ == "__main__":
    main()
