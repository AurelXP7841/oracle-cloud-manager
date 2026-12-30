"""Messages affichés par la partie Python (anglais = clé)."""
LANGS = ("en", "fr", "es", "de")
current = "en"

TEXT = {
 "Network limit reached and no network found in the main compartment. Delete an unused VCN in the Oracle console.": ("Limite de réseaux atteinte et aucun réseau trouvé dans le compartiment principal. Supprimez un VCN inutilisé dans la console Oracle.", "Límite de redes alcanzado y no hay ninguna en el compartimento principal. Elimina una VCN sin uso en la consola de Oracle.", "Netzwerklimit erreicht und kein Netzwerk im Hauptbereich gefunden. Lösche ein ungenutztes VCN in der Oracle-Konsole."),
 "This configuration belongs to another key. Paste the public key shown here into Oracle, then copy the new preview.": ("Cette configuration correspond à une autre clé. Collez dans Oracle la clé publique affichée ici, puis recopiez le nouvel aperçu.", "Esta configuración pertenece a otra clave. Pega en Oracle la clave pública que ves aquí y copia la nueva vista previa.", "Diese Konfiguration gehört zu einem anderen Schlüssel. Füge den hier angezeigten öffentlichen Schlüssel bei Oracle ein und kopiere die neue Vorschau."),
 "Sorry, it looks like there is no capacity left.": (
  "Désolé, mais il nous semble qu'il n'y en a plus.",
  "Lo sentimos, parece que ya no queda capacidad.",
  "Leider scheint keine Kapazität mehr frei zu sein."
 ),
 "Missing from the configuration: {x}": (
  "Il manque dans la configuration : {x}",
  "Falta en la configuración: {x}",
  "In der Konfiguration fehlt: {x}"
 ),
 "The selected .pem file is not a private key": (
  "Le fichier .pem choisi n'est pas une clé privée",
  "El archivo .pem elegido no es una clave privada",
  "Die gewählte .pem-Datei ist kein privater Schlüssel"
 ),
 "Over the free limit: you already use {o} OCPU / {r} GB out of 2 / 12.": (
  "Ça dépasse le gratuit : tu utilises déjà {o} OCPU / {r} Go sur 2 / 12.",
  "Supera el límite gratuito: ya usas {o} OCPU / {r} GB de 2 / 12.",
  "Über dem Gratislimit: Du nutzt bereits {o} OCPU / {r} GB von 2 / 12."
 ),
 "You already have your 2 free micro instances.": (
  "Tu as déjà tes 2 micro-instances gratuites.",
  "Ya tienes tus 2 microinstancias gratuitas.",
  "Du hast bereits beide kostenlosen Micro-Instanzen."
 ),
 "Disk: {d} GB already used out of 200 free GB.": (
  "Disque : {d} Go déjà utilisés sur 200 Go gratuits.",
  "Disco: {d} GB ya usados de 200 GB gratuitos.",
  "Speicher: {d} von 200 kostenlosen GB bereits belegt."
 ),
 "The network is taking too long to be created, try again.": (
  "Le réseau met trop de temps à se créer, réessaie.",
  "La red tarda demasiado en crearse, inténtalo de nuevo.",
  "Das Netzwerk braucht zu lange, bitte erneut versuchen."
 ),
 "A search is already running. Stop it first.": (
  "Une recherche tourne déjà. Arrête-la d'abord.",
  "Ya hay una búsqueda en curso. Detenla primero.",
  "Eine Suche läuft bereits. Bitte zuerst stoppen."
 ),
 "Preparing the network…": (
  "Préparation du réseau…",
  "Preparando la red…",
  "Netzwerk wird vorbereitet…"
 ),
 "Attempt {n}: {a} / {f}": (
  "Essai {n} : {a} / {f}",
  "Intento {n}: {a} / {f}",
  "Versuch {n}: {a} / {f}"
 ),
 "automatic": (
  "automatique",
  "automático",
  "automatisch"
 ),
 "Success! \"{x}\" is being created.": (
  "C'est bon ! « {x} » est en création.",
  "¡Conseguido! Se está creando «{x}».",
  "Geschafft! „{x}“ wird erstellt."
 ),
 "Success. The IP address will appear in Instances within a minute.": (
  "Réussi. L'adresse IP apparaît dans Instances d'ici une minute.",
  "Conseguido. La IP aparecerá en Instancias en un minuto.",
  "Erfolg. Die IP erscheint in einer Minute unter Instanzen."
 ),
 "Oracle asks us to wait (or the network is down).": (
  "Oracle demande de patienter (ou réseau coupé).",
  "Oracle pide esperar (o no hay red).",
  "Oracle bittet zu warten (oder kein Netz)."
 ),
 "The instance has been created.": (
  "L'instance a bien été créée.",
  "La instancia se ha creado.",
  "Die Instanz wurde erstellt."
 ),
 "Try again later.": (
  "Réessaie plus tard.",
  "Inténtalo más tarde.",
  "Bitte später erneut versuchen."
 ),
 "Stopped: {x}": (
  "Arrêt : {x}",
  "Detenido: {x}",
  "Gestoppt: {x}"
 ),
 "Connect your Oracle account first.": (
  "Connecte d'abord ton compte Oracle.",
  "Conecta primero tu cuenta de Oracle.",
  "Verbinde zuerst dein Oracle-Konto."
 ),
 "Choose an operating system.": (
  "Choisis un système.",
  "Elige un sistema.",
  "Wähle ein System."
 ),
 "The disk must be between 50 and 200 GB.": (
  "Le disque doit faire entre 50 et 200 Go.",
  "El disco debe tener entre 50 y 200 GB.",
  "Der Speicher muss zwischen 50 und 200 GB groß sein."
 )
}


def tr(text, **values):
    if current != "en":
        text = TEXT[text][LANGS.index(current) - 1]
    return text.format(**values)
