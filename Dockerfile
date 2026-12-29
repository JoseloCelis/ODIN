FROM ubuntu:26.04

# Variables de entorno básicas
ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    XDG_DATA_DIRS=/usr/local/share:/usr/share

USER root

# Dependencias del sistema (misma base Ubuntu 26.04 / Python 3.14 / GTK 4.22 / Adw 1.9 que el host)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python-is-python3 python3-dev \
    # Bindings GTK4 / Libadwaita y Cairo vía apt (sin pip/PEP 668)
    python3-gi python3-gi-cairo \
    libgtk-4-1 libgtk-4-dev gir1.2-gtk-4.0 \
    libadwaita-1-0 gir1.2-adw-1 libadwaita-1-dev \
    # Stack científico y testing (equivalente a requirements.txt)
    python3-numpy python3-scipy python3-opencv python3-matplotlib \
    python3-pytest python3-hypothesis \
    # Temas, iconos y fuentes (Source Sans 3 igual que el host)
    adwaita-icon-theme-full gnome-themes-extra \
    fonts-noto-core fonts-dejavu-core fonts-noto-color-emoji fonts-adobe-sourcesans3 \
    # Drivers de video Mesa/EGL y utilidades gráficas
    libegl1 libgl1-mesa-dri \
    dbus-x11 x11-xserver-utils \
    xdg-desktop-portal xdg-desktop-portal-gtk \
    # Utilidades adicionales
    git ca-certificates locales \
    gvfs gvfs-backends \
    libnotify-bin \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && update-ca-certificates

# UUID de D-Bus
RUN mkdir -p /var/lib/dbus && dbus-uuidgen > /var/lib/dbus/machine-id

# Directorio de trabajo
WORKDIR /workspaces/ODIN

# Verifica que GTK4 y Libadwaita sean importables con el Python del sistema
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); from gi.repository import Gtk, Adw" || exit 1

CMD [ "python3", "src/main.py" ]
