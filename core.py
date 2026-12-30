"""Logique Oracle Cloud (aucune interface ici)."""
import base64, configparser, ctypes, hashlib, ipaddress, json, os, random, sys, threading, time, uuid
from datetime import datetime
from pathlib import Path

import oci
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa

from i18n import tr

DATA = Path(os.environ.get("OCGM_DATA") or Path(os.environ.get("APPDATA", Path.home())) / "OracleCloudManager")
A1, MICRO = "VM.Standard.A1.Flex", "VM.Standard.E2.1.Micro"
MAX_OCPU, MAX_RAM, MAX_MICRO, MAX_DISK = 2, 12, 2, 200
NO_CAPACITY = "Sorry, it looks like there is no capacity left."


# ---------- stockage chiffré (DPAPI de Windows : lisible seulement par ta session) ----------
def _dpapi(data: bytes, protect: bool) -> bytes:
    if sys.platform != "win32":
        return data
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("n", wintypes.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(data, len(data))
    src, out = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src), None, None, None, None, 0, ctypes.byref(out)):
        raise OSError("Chiffrement Windows impossible")
    try:
        return ctypes.string_at(out.p, out.n)
    finally:
        ctypes.windll.kernel32.LocalFree(out.p)


def save(name, obj):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = DATA / (name + ".tmp")
    tmp.write_bytes(_dpapi(json.dumps(obj).encode(), True))
    if sys.platform != "win32":
        tmp.chmod(0o600)
    tmp.replace(DATA / name)


def load(name, default):
    f = DATA / name
    return json.loads(_dpapi(f.read_bytes(), False)) if f.exists() else default


# ---------- clés SSH ----------
def new_key(name):
    keys = load("keys.bin", [])
    k = ed25519.Ed25519PrivateKey.generate()
    entry = {
        "id": uuid.uuid4().hex,
        "name": name or f"key-{len(keys) + 1}",
        "created": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "public": k.public_key().public_bytes(serialization.Encoding.OpenSSH,
                                              serialization.PublicFormat.OpenSSH).decode(),
        "private": k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH,
                                   serialization.NoEncryption()).decode(),
    }
    save("keys.bin", keys + [entry])
    return entry


def api_key():
    """Clé d'API Oracle créée par l'application (réutilisée tant qu'elle existe)."""
    saved = load("apikey.bin", None)
    if not saved:
        k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        saved = {"private": k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                            serialization.NoEncryption()).decode(),
                 "public": k.public_key().public_bytes(serialization.Encoding.PEM,
                                                       serialization.PublicFormat.SubjectPublicKeyInfo).decode()}
        save("apikey.bin", saved)
    return saved


def fingerprint(pem):
    pub = serialization.load_pem_private_key(pem.encode(), None).public_key()
    der = pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    return hashlib.md5(der, usedforsecurity=False).hexdigest()


def parse_config(text, pem):
    """Lit l'aperçu de configuration affiché par la console Oracle."""
    text = text.strip()
    if not text.startswith("["):
        text = "[DEFAULT]\n" + text
    cp = configparser.ConfigParser(interpolation=None)
    cp.read_string(text)
    sec = cp[cp.sections()[0]] if cp.sections() else cp["DEFAULT"]
    missing = [k for k in ("user", "fingerprint", "tenancy", "region") if not sec.get(k)]
    if missing:
        raise ValueError(tr("Missing from the configuration: {x}", x=", ".join(missing)))
    if "PRIVATE KEY" not in pem:
        raise ValueError(tr("The selected .pem file is not a private key"))
    cfg = {k: sec[k].split("#")[0].strip() for k in ("user", "fingerprint", "tenancy", "region")}
    if fingerprint(pem) != cfg["fingerprint"].replace(":", "").lower():
        raise ValueError(tr("This configuration belongs to another key. Paste the public key shown here into Oracle, then copy the new preview."))
    cfg["key_content"] = pem
    return cfg


class Cloud:
    def __init__(self, cfg):
        self.cfg, self.root = cfg, cfg["tenancy"]
        kw = {"retry_strategy": oci.retry.NoneRetryStrategy(), "timeout": (10, 60)}
        self.compute = oci.core.ComputeClient(cfg, **kw)
        self.net = oci.core.VirtualNetworkClient(cfg, **kw)
        self.disk = oci.core.BlockstorageClient(cfg, **kw)
        self.iam = oci.identity.IdentityClient(cfg, **kw)

    def _all(self, fn, *a, **kw):
        return oci.pagination.list_call_get_all_results(fn, *a, **kw).data

    def ads(self):
        return [a.name for a in self._all(self.iam.list_availability_domains, self.root)]

    def places(self):
        """Tous les emplacements : chaque domaine de disponibilité, puis ses fault domains."""
        out = []
        for ad in self.ads():
            out.append((ad, None))
            out += [(ad, f.name) for f in self.iam.list_fault_domains(self.root, ad).data]
        return out

    def images(self, shape):
        imgs = self._all(self.compute.list_images, self.root, shape=shape,
                         sort_by="TIMECREATED", sort_order="DESC")
        seen, out = set(), []
        for i in imgs:  # seulement la plus récente de chaque version
            key = (i.operating_system, i.operating_system_version)
            if key not in seen:
                seen.add(key)
                out.append({"id": i.id, "label": f"{key[0]} {key[1]}"})
        return sorted(out, key=lambda x: (not x["label"].startswith("Canonical"), x["label"]))

    def raw_instances(self):
        return [i for i in self._all(self.compute.list_instances, self.root)
                if i.lifecycle_state != "TERMINATED"]

    def public_ip(self, instance_id):
        for a in self.compute.list_vnic_attachments(self.root, instance_id=instance_id).data:
            if a.lifecycle_state == "ATTACHED":
                v = self.net.get_vnic(a.vnic_id).data
                if v.public_ip:
                    return v.public_ip
        return None

    def instances(self):
        out = []
        for i in self.raw_instances():
            try:
                ip = self.public_ip(i.id)
            except oci.exceptions.ServiceError:
                ip = None
            out.append({"id": i.id, "name": i.display_name, "state": i.lifecycle_state, "shape": i.shape,
                        "ocpus": i.shape_config.ocpus, "ram": i.shape_config.memory_in_gbs, "ip": ip,
                        "user": "ubuntu"})
        return out

    def usage(self):
        inst = self.raw_instances()
        a1 = [i for i in inst if i.shape == A1]
        disks = self._all(self.disk.list_volumes, compartment_id=self.root)
        for ad in self.ads():
            disks += self._all(self.disk.list_boot_volumes, availability_domain=ad, compartment_id=self.root)
        return {"ocpus": sum(i.shape_config.ocpus for i in a1),
                "ram": sum(i.shape_config.memory_in_gbs for i in a1),
                "micro": sum(i.shape == MICRO for i in inst),
                "disk": sum(d.size_in_gbs for d in disks if d.lifecycle_state != "TERMINATED")}

    def check_free(self, spec):
        u = self.usage()
        if spec["shape"] == A1 and (u["ocpus"] + spec["ocpus"] > MAX_OCPU or u["ram"] + spec["ram"] > MAX_RAM):
            raise ValueError(tr("Over the free limit: you already use {o} OCPU / {r} GB out of 2 / 12.",
                                o=f"{u['ocpus']:g}", r=f"{u['ram']:g}"))
        if spec["shape"] == MICRO and u["micro"] >= MAX_MICRO:
            raise ValueError(tr("You already have your 2 free micro instances."))
        if u["disk"] + spec["disk"] > MAX_DISK:
            raise ValueError(tr("Disk: {d} GB already used out of 200 free GB.", d=u['disk']))

    def subnet(self):
        """Réseau avec accès Internet. Réutilise celui du compte si la limite de réseaux est atteinte."""
        m = oci.core.models
        vcns = self._all(self.net.list_vcns, self.root)
        vcn = next((v for v in vcns if v.display_name == "ocm-vcn"), None)
        if not vcn:
            try:
                vcn = self.net.create_vcn(m.CreateVcnDetails(
                    compartment_id=self.root, display_name="ocm-vcn", cidr_blocks=["10.77.0.0/16"])).data
            except oci.exceptions.ServiceError as e:
                if "vcn-count" not in str(e.message):
                    raise
                if not vcns:
                    raise ValueError(tr("Network limit reached and no network found in the main compartment. "
                                        "Delete an unused VCN in the Oracle console."))
                # de préférence un réseau qui a déjà un sous-réseau public
                vcn = next((v for v in vcns if self._public_subnet(v.id)), vcns[0])
        self._wait(self.net.get_vcn, vcn.id)
        sub = self._public_subnet(vcn.id)
        if not sub:
            block = list(ipaddress.ip_network(vcn.cidr_blocks[0]).subnets(new_prefix=24))[-1]
            sub = self.net.create_subnet(m.CreateSubnetDetails(
                compartment_id=self.root, vcn_id=vcn.id, cidr_block=str(block), display_name="ocm-subnet")).data
        self._wait(self.net.get_subnet, sub.id)
        gws = self.net.list_internet_gateways(self.root, vcn_id=vcn.id).data
        gw = gws[0] if gws else self.net.create_internet_gateway(m.CreateInternetGatewayDetails(
            compartment_id=self.root, vcn_id=vcn.id, is_enabled=True, display_name="ocm-gw")).data
        self._wait(self.net.get_internet_gateway, gw.id)
        rt = self.net.get_route_table(sub.route_table_id).data
        if not any(r.destination == "0.0.0.0/0" for r in rt.route_rules):
            rule = m.RouteRule(destination="0.0.0.0/0", destination_type="CIDR_BLOCK", network_entity_id=gw.id)
            self.net.update_route_table(rt.id, m.UpdateRouteTableDetails(route_rules=rt.route_rules + [rule]))
        return sub.id

    def _public_subnet(self, vcn_id):
        return next((s for s in self.net.list_subnets(self.root, vcn_id=vcn_id).data
                     if not s.prohibit_public_ip_on_vnic and not s.availability_domain), None)

    def _wait(self, get, ocid):
        for _ in range(60):
            if get(ocid).data.lifecycle_state == "AVAILABLE":
                return
            time.sleep(2)
        raise ValueError(tr("The network is taking too long to be created, try again."))

    def launch(self, spec, place, subnet_id, token):
        m, (ad, fd) = oci.core.models, place
        d = m.LaunchInstanceDetails(
            compartment_id=self.root, availability_domain=ad, fault_domain=fd,
            display_name=spec["name"], shape=spec["shape"],
            source_details=m.InstanceSourceViaImageDetails(image_id=spec["image"],
                                                           boot_volume_size_in_gbs=spec["disk"]),
            create_vnic_details=m.CreateVnicDetails(subnet_id=subnet_id, assign_public_ip=True),
            metadata={"ssh_authorized_keys": spec["public_key"]})
        if spec["shape"] == A1:
            d.shape_config = m.LaunchInstanceShapeConfigDetails(ocpus=spec["ocpus"], memory_in_gbs=spec["ram"])
        return self.compute.launch_instance(d, opc_retry_token=token).data

    def action(self, instance_id, what):
        if what == "TERMINATE":
            self.compute.terminate_instance(instance_id, preserve_boot_volume=False)
        elif what in ("START", "SOFTSTOP", "SOFTRESET"):
            self.compute.instance_action(instance_id, what)


def classify(e):
    """'full' = plus de place, 'slow' = à réessayer plus tard, 'fatal' = à corriger."""
    if isinstance(e, oci.exceptions.ServiceError):
        msg = str(e.message).lower()
        if "out of host capacity" in msg or "out of capacity" in msg:
            return "full"
        if e.status == 429 or e.status >= 500:
            return "slow"
        return "fatal"
    if isinstance(e, (oci.exceptions.RequestException, oci.exceptions.ConnectTimeout)):
        return "slow"
    return "fatal"


class Grabber:
    """Essaie l'emplacement 1, puis 2, puis 3... puis recommence, jusqu'à réussir."""

    def __init__(self):
        self.stop_event = threading.Event()
        self.thread = None
        self.state = {"running": False, "tries": 0, "log": [], "result": None}

    def log(self, text):
        self.state["log"] = (self.state["log"] + [f"{datetime.now():%H:%M:%S}  {text}"])[-200:]

    def start(self, cloud, spec, delay, loop):
        if self.thread and self.thread.is_alive():
            raise ValueError(tr("A search is already running. Stop it first."))
        self.stop_event = threading.Event()
        self.state = {"running": True, "tries": 0, "log": [], "result": None}
        self.thread = threading.Thread(target=self.run, args=(cloud, spec, max(60, delay), loop), daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()

    def run(self, cloud, spec, delay, loop):
        awake = sys.platform == "win32"
        if awake:  # empêche la mise en veille pendant la recherche
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
        try:
            cloud.check_free(spec)
            self.log(tr("Preparing the network…"))
            subnet, places = cloud.subnet(), cloud.places()
            i, backoff, token = 0, 0, uuid.uuid4().hex
            before = {x.id for x in self._safe_list(cloud)}  # machines déjà là avant la recherche
            while not self.stop_event.is_set():
                ad, fd = places[i % len(places)]
                self.state["tries"] += 1
                self.log(tr("Attempt {n}: {a} / {f}", n=self.state['tries'], a=ad.split(':')[-1], f=fd or tr("automatic")))
                try:
                    inst = cloud.launch(spec, (ad, fd), subnet, token)
                    self.state["result"] = {"ok": True, "text": tr('Success! "{x}" is being created.', x=inst.display_name)}
                    self.log(tr("Success. The IP address will appear in Instances within a minute."))
                    return
                except Exception as e:
                    kind = classify(e)
                    if kind == "fatal":
                        raise
                    if kind == "full":
                        self.log(tr(NO_CAPACITY))
                        i, backoff, token = i + 1, 0, uuid.uuid4().hex
                    else:  # même emplacement et même jeton : évite les doublons
                        backoff = min(900, max(delay, backoff * 2))
                        self.log(tr("Oracle asks us to wait (or the network is down)."))
                        if any(x.display_name == spec["name"] and x.id not in before for x in self._safe_list(cloud)):
                            self.state["result"] = {"ok": True, "text": tr("The instance has been created.")}
                            return
                if not loop:
                    self.state["result"] = {"ok": False, "text": tr(NO_CAPACITY if kind == "full" else "Try again later.")}
                    return
                self.stop_event.wait((backoff or delay) + random.uniform(0, 10))
        except Exception as e:
            text = getattr(e, "message", None) or str(e)
            self.state["result"] = {"ok": False, "text": text}
            self.log(tr("Stopped: {x}", x=text))
        finally:
            self.state["running"] = False
            if awake:
                ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)

    def _safe_list(self, cloud):
        try:
            return cloud.raw_instances()
        except Exception:
            return []
