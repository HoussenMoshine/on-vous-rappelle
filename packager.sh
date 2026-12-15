#!/usr/bin/env bash
# =====================================================================
# PACKAGER — ON VOUS RAPPELLE
# =====================================================================
#
# Construit deux archives autonomes, prêtes pour itch.io : le joueur
# télécharge, décompresse, lance. Aucune installation de Python ni de
# pygame n'est nécessaire.
#
#   dist/on-vous-rappelle-<version>-linux-x86_64.zip     (~28 Mo)
#   dist/on-vous-rappelle-<version>-windows-x86_64.zip    (~16 Mo)
#   dist/SHA256SUMS.txt
#
# Contenu d'un paquet : le jeu (.py), un interpréteur Python 3.11
# embarqué, la roue pygame 2.6.1 décompressée, un lanceur, un LISEZ-MOI.
# Rien d'autre (ni tests, ni captures, ni documentation, ni sauvegarde).
#
# Linux  : Python 3.11 autonome (python-build-standalone, build
#          install_only_stripped) + roue manylinux.
# Windows: Python 3.11 « embeddable » officiel + roue win_amd64.
#
# Les téléchargements (~65 Mo au total) sont mis en cache dans
# build/cache/ et ne sont faits qu'une fois. Relancer ce script après
# une modification du jeu ne re-télécharge rien.
#
#   ./packager.sh                 # construit les deux paquets
#   ONLY=linux ./packager.sh      # un seul paquet
#   VERSION=1.0.1 ./packager.sh   # numéro de version dans les noms
#
# Le paquet Linux est testé automatiquement à la fin (SDL factice,
# options --liste-campagnes). Le paquet Windows ne peut pas être testé
# sur Linux : voir la note affichée en fin de script.
# =====================================================================

set -euo pipefail
cd "$(dirname "$0")"
RACINE="$(pwd)"

VERSION="${VERSION:-1.0.0}"
ONLY="${ONLY:-tous}"

BUILD="$RACINE/build"
CACHE="$BUILD/cache"
DIST="$RACINE/dist"

PBS_TAG="20261211"
PBS_PY="3.11.18"
PBS_ARCHIVE="cpython-${PBS_PY}+${PBS_TAG}-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
PBS_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_TAG}/cpython-${PBS_PY}%2B${PBS_TAG}-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
WIN_PY_ARCHIVE="python-3.11.9-embed-amd64.zip"
WIN_PY_URL="https://www.python.org/ftp/python/3.11.9/${WIN_PY_ARCHIVE}"
PYGAME_VERSION="2.6.1"

NOM="on-vous-rappelle-${VERSION}"

# ---------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------

dire() { printf '\n\033[1m%s\033[0m\n' "$*"; }

telecharger() {  # url, fichier de destination
    local url="$1" dest="$2"
    if [ -s "$dest" ]; then
        printf '  cache      %s\n' "$(basename "$dest")"
        return
    fi
    printf '  téléchargt %s\n' "$(basename "$dest")"
    curl -fL --retry 3 --progress-bar -o "$dest.part" "$url"
    mv "$dest.part" "$dest"
}

roue() {  # plateforme pip, nom de fichier attendu (motif)
    local plateforme="$1" motif="$2"
    local trouvee
    trouvee=$(ls "$CACHE"/$motif 2>/dev/null | head -1 || true)
    if [ -n "$trouvee" ]; then
        printf '  cache      %s\n' "$(basename "$trouvee")" >&2
        printf '%s' "$trouvee"
        return
    fi
    printf '  téléchargt roue pygame %s\n' "$plateforme" >&2
    python3 -m pip download "pygame==${PYGAME_VERSION}" \
        --only-binary=:all: --no-deps \
        --platform "$plateforme" --python-version 311 --abi cp311 \
        -d "$CACHE" >/dev/null
    ls "$CACHE"/$motif | head -1
}

copier_jeu() {  # dossier de destination
    local dest="$1" f
    mkdir -p "$dest"
    for f in *.py; do
        case "$f" in
            test_headless.py|captures.py) continue ;;
        esac
        cp "$f" "$dest/"
    done
    cp LICENSE "$dest/"
}

allegement_pygame() {  # dossier pygame, dossier site-packages
    local p="$1" site="$2"
    rm -rf "$p/docs" "$p/tests" "$p/examples" "$p/__pycache__" \
           "$site/pygame-${PYGAME_VERSION}.data"
    rm -f "$p/pygame_icon_mac.bmp" "$p/pygame_icon.icns"
}

lisez_moi() {  # dossier de destination, plateforme
    local dest="$1" plateforme="$2" lancement
    if [ "$plateforme" = "linux" ]; then
        lancement="Double-cliquez sur « lancer.sh » (ou : ./lancer.sh dans un terminal)."
    else
        lancement="Double-cliquez sur « Lancer le jeu.bat »."
    fi
    cat > "$dest/LISEZ-MOI.txt" <<TXT
ON VOUS RAPPELLE — version ${VERSION}
Plateformer de la galère (Python + pygame, aucun asset externe)

LANCEMENT
${lancement}
Rien à installer : Python et pygame sont inclus dans ce dossier.

OÙ EXTRAIRE LE JEU
Dans un dossier où vous avez le droit d'écrire (Bureau, Documents,
dossier personnel…). La progression est enregistrée dans
« sauvegarde.json », créé à côté de ces fichiers.

COMMANDES
  Bouger ............. flèches ou ZQSD / WASD (manette : stick gauche)
  Sauter ............. Espace, Z ou W (manette : A) — relâcher = petit saut
  Glisser / s'accroupir  Bas ou S (manette : stick vers le bas)
  Dash (acte III) .... Maj, X ou K (manette : B)
  Lire un panneau .... E (manette : Y)
  Pause .............. Échap ou P (manette : Start)
  Son on/off ......... M
  Plein écran ........ F11 ou Alt+Entrée

Tout est aussi rappelé en jeu : Réglages → Commandes et combat.

BON À SAVOIR
- 20 niveaux en 5 actes, ~75 minutes, 118 CVs-or, 2 boss.
- Mode assisté dans les Réglages si la difficulté est trop rude.
- Code source (licence MIT) : https://github.com/HoussenMoshine/on-vous-rappelle
TXT
}

# ---------------------------------------------------------------------
# Préparation
# ---------------------------------------------------------------------

dire "Préparation"
mkdir -p "$CACHE" "$DIST"
rm -rf "$BUILD/linux" "$BUILD/windows"
if [ "$ONLY" != "windows" ]; then
    telecharger "$PBS_URL" "$CACHE/$PBS_ARCHIVE"
fi
if [ "$ONLY" != "linux" ]; then
    telecharger "$WIN_PY_URL" "$CACHE/$WIN_PY_ARCHIVE"
fi

# ---------------------------------------------------------------------
# Linux
# ---------------------------------------------------------------------

if [ "$ONLY" != "windows" ]; then
    dire "Paquet Linux"
    L="$BUILD/linux/$NOM"
    mkdir -p "$L"
    copier_jeu "$L"
    lisez_moi "$L" linux

    printf '  extraction Python %s\n' "$PBS_PY"
    tar -xzf "$CACHE/$PBS_ARCHIVE" -C "$L"

    SITE="$L/python/lib/python3.11/site-packages"
    mkdir -p "$SITE"
    ROUE_LINUX="$(roue manylinux2014_x86_64 'pygame-*.whl')"
    unzip -q -o "$ROUE_LINUX" -d "$SITE"
    allegement_pygame "$SITE/pygame" "$SITE"

    # allègement : tout ce qui ne sert pas à un jeu pygame
    printf '  allègement (tests, tkinter, pip, en-têtes…)\n'
    rm -rf "$L/python/lib/python3.11/test" \
           "$L/python/lib/python3.11/idlelib" \
           "$L/python/lib/python3.11/tkinter" \
           "$L/python/lib/python3.11/lib2to3" \
           "$L/python/lib/python3.11/ensurepip" \
           "$L/python/lib/python3.11/site-packages/pip" \
           "$L/python/lib/python3.11/site-packages/pip-"* \
           "$L/python/lib/python3.11/site-packages/setuptools" \
           "$L/python/lib/python3.11/site-packages/setuptools-"* \
           "$L/python/lib/python3.11/site-packages/_distutils_hack" \
           "$L/python/lib/python3.11/site-packages/pkg_resources" \
           "$L/python/lib/python3.11/site-packages/distutils-precedence.pth" \
           "$L/python/lib/tcl9.0" "$L/python/lib/tk9.0" "$L/python/lib/tcl9" \
           "$L/python/lib/itcl4.3.9" "$L/python/lib/thread3.0.7" \
           "$L/python/lib/pkgconfig" "$L/python/lib/python3.11/config-"* \
           "$L/python/include" "$L/python/share"
    rm -f "$L"/python/lib/libtcl* "$L"/python/lib/libtk* \
          "$L"/python/lib/libTcl* "$L"/python/lib/libTk* \
          "$L"/python/lib/libitcl* "$L"/python/lib/libthread*
    # binaires et modules natifs inutiles au jeu
    rm -f "$L"/python/bin/2to3* "$L"/python/bin/idle3* "$L"/python/bin/pip* \
          "$L"/python/bin/pydoc3* "$L"/python/bin/python3*-config \
          "$L"/python/bin/python3-config
    rm -f "$L"/python/lib/python3.11/lib-dynload/_sqlite3* \
          "$L"/python/lib/python3.11/lib-dynload/_dbm* \
          "$L"/python/lib/python3.11/lib-dynload/_gdbm* \
          "$L"/python/lib/python3.11/lib-dynload/readline* \
          "$L"/python/lib/python3.11/lib-dynload/_curses* \
          "$L"/python/lib/python3.11/lib-dynload/_ssl* \
          "$L"/python/lib/python3.11/lib-dynload/_hashlib* \
          "$L"/python/lib/python3.11/lib-dynload/_lzma* \
          "$L"/python/lib/python3.11/lib-dynload/_bz2* \
          "$L"/python/lib/python3.11/lib-dynload/_decimal* \
          "$L"/python/lib/python3.11/lib-dynload/_test*
    # le binaire python3 est lié statiquement : la .so partagée ne sert à rien
    rm -f "$L"/python/lib/libpython3.11.so* "$L"/python/lib/libpython3.so

    cat > "$L/lancer.sh" <<'SH'
#!/usr/bin/env bash
# Lance ON VOUS RAPPELLE avec le Python embarqué (aucune installation).
cd "$(dirname "$0")" || exit 1
exec ./python/bin/python3 main.py "$@"
SH
    chmod +x "$L/lancer.sh"

    find "$L" -name '__pycache__' -type d -prune -exec rm -rf {} +

    printf '  test rapide (SDL factice, --liste-campagnes)\n'
    if ! ( cd "$L" && PYTHONDONTWRITEBYTECODE=1 SDL_VIDEODRIVER=dummy \
           SDL_AUDIODRIVER=dummy ./lancer.sh --liste-campagnes >/dev/null 2>&1 ); then
        echo "ÉCHEC : le paquet Linux ne démarre pas." >&2
        exit 1
    fi
    echo "  test rapide : OK"

    printf '  suite de tests complète avec le Python embarqué\n'
    cp test_headless.py "$L/"
    if ! ( cd "$L" && PYTHONDONTWRITEBYTECODE=1 SDL_VIDEODRIVER=dummy \
           SDL_AUDIODRIVER=dummy ./python/bin/python3 test_headless.py \
           > "$BUILD/test-linux.log" 2>&1 ); then
        tail -20 "$BUILD/test-linux.log" >&2
        echo "ÉCHEC : la suite de tests ne passe pas dans le paquet Linux." >&2
        exit 1
    fi
    rm -f "$L/test_headless.py"
    echo "  suite : $(grep -c '^  ok ' "$BUILD/test-linux.log") contrôles OK"

    find "$L" -name '__pycache__' -type d -prune -exec rm -rf {} +
    ( cd "$BUILD/linux" && zip -q -r -9 "$DIST/$NOM-linux-x86_64.zip" "$NOM" )
fi

# ---------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------

if [ "$ONLY" != "linux" ]; then
    dire "Paquet Windows"
    W="$BUILD/windows/$NOM"
    mkdir -p "$W"
    copier_jeu "$W"
    lisez_moi "$W" windows

    printf '  extraction Python 3.11.9 embeddable\n'
    unzip -q -o "$CACHE/$WIN_PY_ARCHIVE" -d "$W/python"
    SITE_W="$W/python/Lib/site-packages"
    mkdir -p "$SITE_W"
    ROUE_WIN="$(roue win_amd64 'pygame-*win_amd64.whl')"
    unzip -q -o "$ROUE_WIN" -d "$SITE_W"
    allegement_pygame "$SITE_W/pygame" "$SITE_W"

    # chemins de recherche du Python embarqué (sinon : pas de pygame)
    printf 'python311.zip\n.\nLib\\site-packages\n' > "$W/python/python311._pth"

    cat > "$W/Lancer le jeu.bat" <<'BAT'
@echo off
rem Lance ON VOUS RAPPELLE avec le Python embarqué (aucune installation).
cd /d "%~dp0"
start "" "%~dp0python\pythonw.exe" "%~dp0main.py"
BAT

    cat > "$W/Diagnostic.bat" <<'BAT'
@echo off
rem Lance le jeu avec une console visible : utile si rien ne se passe.
cd /d "%~dp0"
"%~dp0python\python.exe" "%~dp0main.py"
echo.
echo (Fenêtre de diagnostic — appuyez sur une touche pour fermer.)
pause >nul
BAT

    find "$W" -name '__pycache__' -type d -prune -exec rm -rf {} + || true

    ( cd "$BUILD/windows" && zip -q -r -9 "$DIST/$NOM-windows-x86_64.zip" "$NOM" )
fi

# ---------------------------------------------------------------------
# Empreintes et résumé
# ---------------------------------------------------------------------

dire "Paquets"
verifier_zip() {
    local z="$1" mauvais
    mauvais=$(unzip -l "$z" | grep -E 'sauvegarde\.json|__pycache__|test_headless|captures/' || true)
    if [ -n "$mauvais" ]; then
        echo "ÉCHEC : $z contient des fichiers à exclure :" >&2
        echo "$mauvais" >&2
        exit 1
    fi
    printf '  %s : %s fichiers, contrôle OK\n' \
        "$(basename "$z")" "$(unzip -l "$z" | tail -1 | awk '{print $2}')"
}
for z in "$DIST/$NOM"-*.zip; do
    [ -e "$z" ] && verifier_zip "$z"
done
( cd "$DIST" && sha256sum "$NOM"-*.zip > SHA256SUMS.txt && ls -lh "$NOM"-*.zip SHA256SUMS.txt )

cat <<'FIN'

Rappels
- Le paquet Windows ne peut pas être testé sous Linux : le premier
  lancement doit se faire sur une vraie machine Windows (voir
  Diagnostic.bat en cas de souci).
- Pour itch.io, pousser le contenu décompressé du zip (un dossier
  « on-vous-rappelle ») sur un canal « linux » et un canal « windows ».
FIN
