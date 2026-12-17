"""
ZeravoOS i18n — Multi-language system locale support for all ZeravoOS custom apps.
Automatically follows the active system language (pt, en, es, fr, de, it -> fallback en).
"""
import locale
import os


def detect_lang():
    for var in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        val = (os.environ.get(var) or "").strip()
        if val and val not in ("C", "POSIX"):
            code = val.split(":")[0].split(".")[0].split("_")[0].lower()
            if code in ("pt", "en", "es", "fr", "de", "it"):
                return code
            return "en"
    try:
        loc = locale.getlocale()[0] or ""
        code = loc.split("_")[0].lower()
        if code in ("pt", "en", "es", "fr", "de", "it"):
            return code
    except Exception:
        pass
    return "en"


LANG = detect_lang()

STRINGS = {
    # --- Common ---
    "refresh": {"pt": "Atualizar", "en": "Refresh", "es": "Actualizar", "fr": "Actualiser", "de": "Aktualisieren", "it": "Aggiorna"},
    "open": {"pt": "Abrir", "en": "Open", "es": "Abrir", "fr": "Ouvrir", "de": "Öffnen", "it": "Apri"},
    "cancel": {"pt": "Cancelar", "en": "Cancel", "es": "Cancelar", "fr": "Annuler", "de": "Abbrechen", "it": "Annulla"},
    "uninstall": {"pt": "Desinstalar", "en": "Uninstall", "es": "Desinstalar", "fr": "Désinstaller", "de": "Deinstallieren", "it": "Disinstalla"},
    "remove": {"pt": "Remover", "en": "Remove", "es": "Eliminar", "fr": "Supprimer", "de": "Entfernen", "it": "Rimuovi"},
    "system": {"pt": "Sistema", "en": "System", "es": "Sistema", "fr": "Système", "de": "System", "it": "Sistema"},
    "later": {"pt": "Depois", "en": "Later", "es": "Más tarde", "fr": "Plus tard", "de": "Später", "it": "Dopo"},
    "reboot_now": {"pt": "Reiniciar Agora", "en": "Restart Now", "es": "Reiniciar Ahora", "fr": "Redémarrer", "de": "Jetzt neu starten", "it": "Riavvia ora"},
    "up_to_date": {"pt": "Atualizado", "en": "Up to date", "es": "Actualizado", "fr": "À jour", "de": "Aktuell", "it": "Aggiornato"},

    # --- App Updater ---
    "app_upd_title": {"pt": "Atualizações de Software", "en": "Software Updates", "es": "Actualizaciones de Software", "fr": "Mises à jour logicielles", "de": "Software-Updates", "it": "Aggiornamenti Software"},
    "tab_updates": {"pt": "Atualizações", "en": "Updates", "es": "Actualizaciones", "fr": "Mises à jour", "de": "Updates", "it": "Aggiornamenti"},
    "tab_installed": {"pt": "Apps Instalados", "en": "Installed Apps", "es": "Apps Instaladas", "fr": "Apps installées", "de": "Installierte Apps", "it": "App installate"},
    "check_updates": {"pt": "Buscar atualizações", "en": "Check for updates", "es": "Buscar actualizaciones", "fr": "Rechercher des mises à jour", "de": "Nach Updates suchen", "it": "Cerca aggiornamenti"},
    "select_all": {"pt": "Selecionar tudo", "en": "Select All", "es": "Seleccionar todo", "fr": "Tout sélectionner", "de": "Alle auswählen", "it": "Seleziona tutto"},
    "deselect_all": {"pt": "Desmarcar tudo", "en": "Deselect All", "es": "Deseleccionar todo", "fr": "Tout désélectionner", "de": "Alle abwählen", "it": "Deseleziona tutto"},
    "update_selected": {"pt": "Atualizar ({n})", "en": "Update ({n})", "es": "Actualizar ({n})", "fr": "Mettre à jour ({n})", "de": "Aktualisieren ({n})", "it": "Aggiorna ({n})"},
    "update_selected_zero": {"pt": "Atualizar Selecionados", "en": "Update Selected", "es": "Actualizar Seleccionados", "fr": "Mettre à jour la sélection", "de": "Ausgewählte aktualisieren", "it": "Aggiorna selezionati"},
    "checking_updates": {"pt": "Verificando atualizações...", "en": "Checking for updates...", "es": "Buscando actualizaciones...", "fr": "Recherche de mises à jour...", "de": "Suche nach Updates...", "it": "Ricerca aggiornamenti..."},
    "checking_sub": {"pt": "Buscando aplicativos, pacotes e atualizações de segurança (APT e Flatpak)", "en": "Checking apps, packages, and security updates (APT & Flatpak)", "es": "Buscando aplicaciones, paquetes y actualizaciones de seguridad (APT y Flatpak)", "fr": "Recherche d'applications, paquets et correctifs de sécurité", "de": "Suche nach Apps, Paketen und Sicherheitsupdates", "it": "Ricerca app, pacchetti e aggiornamenti di sicurezza"},
    "all_up_to_date": {"pt": "Tudo está atualizado", "en": "Everything is up to date", "es": "Todo está actualizado", "fr": "Tout est à jour", "de": "Alles ist aktuell", "it": "Tutto è aggiornato"},
    "no_pending": {"pt": "Nenhuma atualização pendente no momento", "en": "No pending updates right now", "es": "No hay actualizaciones pendientes", "fr": "Aucune mise à jour en attente", "de": "Keine ausstehenden Updates", "it": "Nessun aggiornamento in sospeso"},
    "all_good": {"pt": "Tudo em dia", "en": "All good", "es": "Todo al día", "fr": "Tout est à jour", "de": "Alles auf dem neuesten Stand", "it": "Tutto aggiornato"},
    "all_good_desc": {"pt": "Seus aplicativos, pacotes e correções de segurança estão na versão mais recente.", "en": "Your apps, packages, and security updates are on the latest version.", "es": "Tus aplicaciones, paquetes y actualizaciones de seguridad están al día.", "fr": "Vos applications et correctifs de sécurité sont à jour.", "de": "Ihre Apps, Pakete und Sicherheitsupdates sind aktuell.", "it": "Le tue app e gli aggiornamenti di sicurezza sono aggiornati."},
    "n_updates_avail": {"pt": "{n} atualizações disponíveis", "en": "{n} updates available", "es": "{n} actualizaciones disponibles", "fr": "{n} mises à jour disponibles", "de": "{n} Updates verfügbar", "it": "{n} aggiornamenti disponibili"},
    "select_pkgs_hint": {"pt": "Marque os pacotes que deseja atualizar ({sel} de {tot} selecionados)", "en": "Select the packages you want to update ({sel} of {tot} selected)", "es": "Marca los paquetes que deseas actualizar ({sel} de {tot} seleccionados)", "fr": "Sélectionnez les paquets à mettre à jour ({sel} sur {tot})", "de": "Wählen Sie die zu aktualisierenden Pakete ({sel} von {tot})", "it": "Seleziona i pacchetti da aggiornare ({sel} di {tot})"},
    "apt_group": {"pt": "Pacotes e Segurança ({n})", "en": "Packages & Security ({n})", "es": "Paquetes y Seguridad ({n})", "fr": "Paquets et Sécurité ({n})", "de": "Pakete & Sicherheit ({n})", "it": "Pacchetti e Sicurezza ({n})"},
    "fp_group": {"pt": "Aplicativos Flatpak ({n})", "en": "Flatpak Apps ({n})", "es": "Aplicaciones Flatpak ({n})", "fr": "Applications Flatpak ({n})", "de": "Flatpak-Apps ({n})", "it": "App Flatpak ({n})"},
    "updating_selected": {"pt": "Atualizando {n} item(ns) selecionado(s)...", "en": "Updating {n} selected item(s)...", "es": "Actualizando {n} elemento(s) seleccionado(s)...", "fr": "Mise à jour de {n} élément(s)...", "de": "Aktualisiere {n} ausgewählte(s) Element(e)...", "it": "Aggiornamento di {n} elementi selezionati..."},
    "updating_sub": {"pt": "Baixando e instalando apenas os pacotes marcados", "en": "Downloading and installing only selected packages", "es": "Descargando e instalando solo los paquetes marcados", "fr": "Téléchargement et installation de la sélection", "de": "Nur ausgewählte Pakete werden installiert", "it": "Installazione solo dei pacchetti selezionati"},
    "install_details": {"pt": "Detalhes da instalação", "en": "Installation details", "es": "Detalles de la instalación", "fr": "Détails de l'installation", "de": "Installationsdetails", "it": "Dettagli installazione"},
    "upd_success": {"pt": "Pacotes selecionados atualizados com sucesso!", "en": "Selected packages updated successfully!", "es": "¡Paquetes seleccionados actualizados!", "fr": "Paquets sélectionnés mis à jour !", "de": "Ausgewählte Pakete erfolgreich aktualisiert!", "it": "Pacchetti selezionati aggiornati!"},
    "upd_err": {"pt": "Erro ao atualizar alguns pacotes", "en": "Failed to update some packages", "es": "Error al actualizar algunos paquetes", "fr": "Erreur lors de la mise à jour", "de": "Fehler beim Aktualisieren einiger Pakete", "it": "Errore durante l'aggiornamento"},
    "upd_err_sub": {"pt": "Abra 'Detalhes da instalação' abaixo para ver o log", "en": "Open 'Installation details' below to view the log", "es": "Abre 'Detalles de la instalación' abajo para ver el registro", "fr": "Ouvrez les détails ci-dessous pour voir le journal", "de": "Öffnen Sie die Details unten für das Protokoll", "it": "Apri i dettagli sotto per vedere il log"},
    "search_apps": {"pt": "Buscar aplicativo instalado...", "en": "Search installed apps...", "es": "Buscar aplicación instalada...", "fr": "Rechercher une application...", "de": "Installierte Apps durchsuchen...", "it": "Cerca app installate..."},
    "back_apps": {"pt": "← Voltar para Apps", "en": "← Back to Apps", "es": "← Volver a Apps", "fr": "← Retour aux Apps", "de": "← Zurück zu Apps", "it": "← Torna alle App"},
    "app_info": {"pt": "Informações do Aplicativo", "en": "Application Info", "es": "Información de la Aplicación", "fr": "Informations", "de": "App-Informationen", "it": "Informazioni app"},
    "app_id": {"pt": "Identificador", "en": "Identifier", "es": "Identificador", "fr": "Identifiant", "de": "Kennung", "it": "Identificatore"},
    "pkg_label": {"pt": "Pacote", "en": "Package", "es": "Paquete", "fr": "Paquet", "de": "Paket", "it": "Pacchetto"},
    "sys_app": {"pt": "Aplicativo do Sistema", "en": "System Application", "es": "Aplicación del Sistema", "fr": "Application système", "de": "System-App", "it": "App di sistema"},
    "sys_app_desc": {"pt": "Protegido contra remoção para manter a estabilidade do ZeravoOS", "en": "Protected from removal to keep ZeravoOS stable", "es": "Protegida contra eliminación para mantener la estabilidad", "fr": "Protégée contre la suppression", "de": "Vor Entfernung geschützt", "it": "Protetta dalla rimozione"},
    "confirm_uninst": {"pt": "Desinstalar {name}?", "en": "Uninstall {name}?", "es": "¿Desinstalar {name}?", "fr": "Désinstaller {name} ?", "de": "{name} deinstallieren?", "it": "Disinstallare {name}?"},
    "confirm_uninst_body": {"pt": "O pacote '{pkg}' será removido do sistema.", "en": "The package '{pkg}' will be removed from the system.", "es": "El paquete '{pkg}' será eliminado del sistema.", "fr": "Le paquet '{pkg}' sera supprimé.", "de": "Das Paket '{pkg}' wird entfernt.", "it": "Il pacchetto '{pkg}' verrà rimosso."},
    "uninstalling": {"pt": "Desinstalando {name}...", "en": "Uninstalling {name}...", "es": "Desinstalando {name}...", "fr": "Désinstallation de {name}...", "de": "{name} wird deinstalliert...", "it": "Disinstallazione di {name}..."},
    "uninst_ok": {"pt": "{name} desinstalado com sucesso!", "en": "{name} uninstalled successfully!", "es": "¡{name} desinstalado!", "fr": "{name} désinstallé !", "de": "{name} erfolgreich deinstalliert!", "it": "{name} disinstallato!"},
    "uninst_err": {"pt": "Erro ao desinstalar {name}", "en": "Failed to uninstall {name}", "es": "Error al desinstalar {name}", "fr": "Échec de la désinstallation de {name}", "de": "Fehler beim Deinstallieren von {name}", "it": "Errore nella disinstallazione di {name}"},

    # --- System Updater ---
    "sys_upd_title": {"pt": "Atualização do Sistema ZeravoOS", "en": "ZeravoOS System Update", "es": "Actualización del Sistema ZeravoOS", "fr": "Mise à jour du système ZeravoOS", "de": "ZeravoOS-Systemupdate", "it": "Aggiornamento di sistema ZeravoOS"},
    "installed_ver": {"pt": "Versão instalada: {v}", "en": "Installed version: {v}", "es": "Versión instalada: {v}", "fr": "Version installée : {v}", "de": "Installierte Version: {v}", "it": "Versione installata: {v}"},
    "sys_status_grp": {"pt": "Status do ZeravoOS", "en": "ZeravoOS Status", "es": "Estado de ZeravoOS", "fr": "État de ZeravoOS", "de": "ZeravoOS-Status", "it": "Stato di ZeravoOS"},
    "checking_zeravo": {"pt": "Buscando novas versões do ZeravoOS...", "en": "Checking for new ZeravoOS versions...", "es": "Buscando nuevas versiones de ZeravoOS...", "fr": "Recherche de nouvelles versions de ZeravoOS...", "de": "Suche nach neuen ZeravoOS-Versionen...", "it": "Ricerca nuove versioni di ZeravoOS..."},
    "checking_zeravo_sub": {"pt": "Consultando GitHub Releases (pacotes e segurança ficam no Atualizador de Software)", "en": "Checking GitHub Releases (packages & security updates are in Software Updates)", "es": "Consultando GitHub Releases (paquetes y seguridad están en Actualizaciones de Software)", "fr": "Vérification des releases GitHub", "de": "Prüfe GitHub-Releases", "it": "Controllo delle release GitHub"},
    "new_ver_avail": {"pt": "Nova versão do ZeravoOS disponível: {tag}", "en": "New ZeravoOS version available: {tag}", "es": "Nueva versión de ZeravoOS disponible: {tag}", "fr": "Nouvelle version de ZeravoOS disponible : {tag}", "de": "Neue ZeravoOS-Version verfügbar: {tag}", "it": "Nuova versione di ZeravoOS disponibile: {tag}"},
    "upd_from_to": {"pt": "Atualizar de {cur} para {tag}", "en": "Update from {cur} to {tag}", "es": "Actualizar de {cur} a {tag}", "fr": "Mettre à jour de {cur} vers {tag}", "de": "Von {cur} auf {tag} aktualisieren", "it": "Aggiorna da {cur} a {tag}"},
    "upd_to_btn": {"pt": "Atualizar para {tag}", "en": "Update to {tag}", "es": "Actualizar a {tag}", "fr": "Mettre à jour vers {tag}", "de": "Auf {tag} aktualisieren", "it": "Aggiorna a {tag}"},
    "zeravo_up_to_date": {"pt": "O ZeravoOS está atualizado", "en": "ZeravoOS is up to date", "es": "ZeravoOS está actualizado", "fr": "ZeravoOS est à jour", "de": "ZeravoOS ist aktuell", "it": "ZeravoOS è aggiornato"},
    "zeravo_latest_sub": {"pt": "Você já está na versão mais recente ({v})", "en": "You are already on the latest version ({v})", "es": "Ya estás en la última versión ({v})", "fr": "Vous avez déjà la dernière version ({v})", "de": "Sie verwenden bereits die neueste Version ({v})", "it": "Hai già la versione più recente ({v})"},
    "server_unavail": {"pt": "Não foi possível consultar o servidor do ZeravoOS", "en": "Could not reach ZeravoOS update server", "es": "No se pudo conectar al servidor de ZeravoOS", "fr": "Impossible de contacter le serveur ZeravoOS", "de": "ZeravoOS-Server nicht erreichbar", "it": "Impossibile contattare il server ZeravoOS"},
    "check_net": {"pt": "Verifique sua conexão com a internet e tente novamente", "en": "Check your internet connection and try again", "es": "Comprueba tu conexión a internet e inténtalo de nuevo", "fr": "Vérifiez votre connexion Internet et réessayez", "de": "Prüfen Sie Ihre Internetverbindung", "it": "Controlla la connessione Internet e riprova"},
    "release_notes": {"pt": "Notas da Última Versão ZeravoOS (GitHub)", "en": "Latest ZeravoOS Release Notes (GitHub)", "es": "Notas de la Última Versión (GitHub)", "fr": "Notes de version ZeravoOS (GitHub)", "de": "Versionshinweise (GitHub)", "it": "Note di rilascio (GitHub)"},
    "sys_log": {"pt": "Registro da atualização do ZeravoOS", "en": "ZeravoOS update log", "es": "Registro de actualización", "fr": "Journal de mise à jour", "de": "Update-Protokoll", "it": "Log di aggiornamento"},
    "downloading_sys": {"pt": "Baixando e instalando atualização do ZeravoOS...", "en": "Downloading and installing ZeravoOS update...", "es": "Descargando e instalando actualización de ZeravoOS...", "fr": "Téléchargement et installation...", "de": "ZeravoOS-Update wird installiert...", "it": "Download e installazione aggiornamento..."},
    "do_not_poweroff": {"pt": "Não desligue o computador durante o processo", "en": "Do not turn off your computer during the update", "es": "No apagues el equipo durante el proceso", "fr": "N'éteignez pas votre ordinateur", "de": "Schalten Sie den Computer nicht aus", "it": "Non spegnere il computer"},
    "sys_done": {"pt": "Atualização para {v} concluída! Reinício recomendado", "en": "Update to {v} complete! Restart recommended", "es": "¡Actualización a {v} completada! Se recomienda reiniciar", "fr": "Mise à jour vers {v} terminée ! Redémarrage recommandé", "de": "Update auf {v} abgeschlossen! Neustart empfohlen", "it": "Aggiornamento a {v} completato! Riavvio consigliato"},
    "sys_done_sub": {"pt": "Clique em 'Reiniciar Agora' para aplicar todas as novidades", "en": "Click 'Restart Now' to apply all changes", "es": "Haz clic en 'Reiniciar Ahora' para aplicar los cambios", "fr": "Cliquez sur 'Redémarrer' pour appliquer", "de": "Klicken Sie auf 'Jetzt neu starten'", "it": "Clicca su 'Riavvia ora' per applicare"},
    "sys_fail": {"pt": "Falha ao instalar atualização do ZeravoOS", "en": "Failed to install ZeravoOS update", "es": "Error al instalar la actualización", "fr": "Échec de la mise à jour", "de": "Update fehlgeschlagen", "it": "Aggiornamento non riuscito"},
    "reboot_q": {"pt": "Reiniciar o ZeravoOS?", "en": "Restart ZeravoOS?", "es": "¿Reiniciar ZeravoOS?", "fr": "Redémarrer ZeravoOS ?", "de": "ZeravoOS neu starten?", "it": "Riavviare ZeravoOS?"},
    "reboot_body": {"pt": "O sistema será reiniciado agora para concluir a atualização.", "en": "The system will restart now to finish the update.", "es": "El sistema se reiniciará ahora para completar la actualización.", "fr": "Le système va redémarrer maintenant.", "de": "Das System wird jetzt neu gestartet.", "it": "Il sistema verrà riavviato ora."},

    # --- Appearance ---
    "app_title": {"pt": "Aparência", "en": "Appearance", "es": "Apariencia", "fr": "Apparence", "de": "Erscheinungsbild", "it": "Aspetto"},
    "tab_layouts": {"pt": "Layouts & Tema", "en": "Layouts & Theme", "es": "Diseños y Tema", "fr": "Dispositions & Thème", "de": "Layouts & Design", "it": "Layout e Tema"},
    "tab_wallpapers": {"pt": "Wallpapers", "en": "Wallpapers", "es": "Fondos", "fr": "Fonds d'écran", "de": "Hintergründe", "it": "Sfondi"},
    "tab_fonts_fx": {"pt": "Fontes & Efeitos", "en": "Fonts & Effects", "es": "Fuentes y Efectos", "fr": "Polices & Effets", "de": "Schriften & Effekte", "it": "Caratteri ed Effetti"},
    "sys_layout": {"pt": "Layout do Sistema", "en": "Desktop Layout", "es": "Diseño del Escritorio", "fr": "Disposition du bureau", "de": "Desktop-Layout", "it": "Layout desktop"},
    "sys_theme": {"pt": "Tema do Sistema", "en": "System Theme", "es": "Tema del Sistema", "fr": "Thème du système", "de": "Systemdesign", "it": "Tema di sistema"},
    "sys_theme_desc": {"pt": "Janelas, barra superior, Dock e barra inferior acompanham automaticamente o tema", "en": "Windows, top bar, Dock, and taskbar automatically follow the system theme", "es": "Las ventanas, la barra superior y el Dock siguen el tema automáticamente", "fr": "Les fenêtres, la barre supérieure et le Dock suivent le thème", "de": "Fenster, obere Leiste und Dock folgen dem Design automatisch", "it": "Finestre, barra superiore e Dock seguono il tema"},
    "color_style": {"pt": "Estilo de Cor", "en": "Color Style", "es": "Estilo de Color", "fr": "Style de couleur", "de": "Farbstil", "it": "Stile colore"},
    "dark_mode": {"pt": "Modo Escuro (Dark)", "en": "Dark Mode", "es": "Modo Oscuro", "fr": "Mode sombre", "de": "Dunkelmodus", "it": "Modalità scura"},
    "light_mode": {"pt": "Modo Claro (Light)", "en": "Light Mode", "es": "Modo Claro", "fr": "Mode clair", "de": "Hellmodus", "it": "Modalità chiara"},
    "kb_shortcuts": {"pt": "Atalhos de Teclado", "en": "Keyboard Shortcuts", "es": "Atajos de Teclado", "fr": "Raccourcis clavier", "de": "Tastenkürzel", "it": "Scorciatoie da tastiera"},
    "kb_desc": {"pt": "Alterne entre atalhos do Windows (Win+V, Win+E, Win+D, Win+Shift+S), macOS ou Linux — juntos ou separados do layout", "en": "Switch between Windows (Win+V, Win+E, Win+D, Win+Shift+S), macOS, or Linux shortcuts — synced or independent from layout", "es": "Alterna entre atajos de Windows, macOS o Linux — sincronizados o independientes del diseño", "fr": "Choisissez les raccourcis Windows, macOS ou Linux — synchronisés ou indépendants", "de": "Wechseln Sie zwischen Windows-, macOS- oder Linux-Kürzeln", "it": "Scegli scorciatoie Windows, macOS o Linux"},
    "kb_sync": {"pt": "Acompanhar o Layout automaticamente", "en": "Follow Desktop Layout automatically", "es": "Seguir el diseño automáticamente", "fr": "Suivre la disposition automatiquement", "de": "Automatisch dem Layout folgen", "it": "Segui il layout automaticamente"},
    "kb_sync_sub": {"pt": "Ao trocar o visual acima, aplica os atalhos correspondentes (desative para misturar)", "en": "Applies matching shortcuts when switching layouts (turn off to mix freely)", "es": "Aplica los atajos correspondientes al cambiar de diseño (desactívalo para mezclar)", "fr": "Applique les raccourcis associés lors du changement de disposition", "de": "Wendet passende Kürzel beim Layoutwechsel an", "it": "Applica le scorciatoie corrispondenti al cambio layout"},
    "kb_active": {"pt": "Perfil de Atalhos Ativo", "en": "Active Shortcut Profile", "es": "Perfil de Atajos Activo", "fr": "Profil de raccourcis actif", "de": "Aktives Tastenkürzel-Profil", "it": "Profilo scorciatoie attivo"},
    "kb_active_sub": {"pt": "Win+V (Windows) ou Super+Shift+V (macOS/Linux) abre o Histórico de Cópias", "en": "Win+V (Windows) or Super+Shift+V (macOS/Linux) opens Clipboard History", "es": "Win+V (Windows) o Super+Shift+V (macOS/Linux) abre el Portapapeles", "fr": "Win+V (Windows) ou Super+Shift+V ouvre le Presse-papiers", "de": "Win+V (Windows) oder Super+Shift+V öffnet die Zwischenablage", "it": "Win+V (Windows) o Super+Shift+V apre gli Appunti"},
    "choose_img": {"pt": "Escolher imagem...", "en": "Choose image...", "es": "Elegir imagen...", "fr": "Choisir une image...", "de": "Bild auswählen...", "it": "Scegli immagine..."},
    "fonts_scale": {"pt": "Fontes & Escala", "en": "Fonts & Scaling", "es": "Fuentes y Escala", "fr": "Polices & Échelle", "de": "Schriften & Skalierung", "it": "Caratteri e Scala"},
    "dock_anim_grp": {"pt": "Dock & Animações", "en": "Dock & Animations", "es": "Dock y Animaciones", "fr": "Dock & Animations", "de": "Dock & Animationen", "it": "Dock e Animazioni"},
    "dock_mag": {"pt": "Ampliação do Dock ao passar o mouse", "en": "Dock hover magnification", "es": "Ampliación del Dock al pasar el cursor", "fr": "Grossissement du Dock au survol", "de": "Dock-Vergrößerung beim Überfahren", "it": "Ingrandimento Dock al passaggio"},
    "dock_macos_anim": {"pt": "Animação estilo macOS no Dock (Zoom + Elevação)", "en": "macOS-style Dock animation (Zoom + Rise)", "es": "Animación estilo macOS en el Dock", "fr": "Animation du Dock style macOS", "de": "macOS-Dock-Animation (Zoom + Anheben)", "it": "Animazione Dock stile macOS"},
    "magic_lamp": {"pt": "Animação Magic Lamp ao minimizar", "en": "Magic Lamp minimize animation", "es": "Animación Magic Lamp al minimizar", "fr": "Animation Lampe magique", "de": "Magic-Lamp-Minimierungsanimation", "it": "Animazione Lampada Magica"},
    "show_trash": {"pt": "Mostrar Lixeira no Dock", "en": "Show Trash on Dock", "es": "Mostrar Papelera en el Dock", "fr": "Afficher la Corbeille dans le Dock", "de": "Papierkorb im Dock anzeigen", "it": "Mostra Cestino nel Dock"},
    "fx_3d_grp": {"pt": "Efeitos 3D & Janelas", "en": "3D & Window Effects", "es": "Efectos 3D y Ventanas", "fr": "Effets 3D & Fenêtres", "de": "3D- & Fenstereffekte", "it": "Effetti 3D e Finestre"},
    "cube_3d": {"pt": "Cubo 3D ao trocar de Workspace", "en": "3D Cube on Workspace switch", "es": "Cubo 3D al cambiar de espacio", "fr": "Cube 3D entre espaces de travail", "de": "3D-Würfel beim Arbeitsflächenwechsel", "it": "Cubo 3D cambio spazio di lavoro"},
    "wobbly_win": {"pt": "Janelas Gelatina (estilo Zorin OS)", "en": "Jelly / Wobbly Windows", "es": "Ventanas Gelatina (Wobbly)", "fr": "Fenêtres gélatineuses (Wobbly)", "de": "Wackelnde Fenster (Jelly)", "it": "Finestre gelatinose (Wobbly)"},
    "liquid_glass": {"pt": "Liquid Glass", "en": "Liquid Glass", "es": "Liquid Glass", "fr": "Liquid Glass", "de": "Liquid Glass", "it": "Liquid Glass"},
    "liquid_glass_sub": {"pt": "Refração óptica estilo macOS no Dock, menus e popups", "en": "macOS-style optical refraction on Dock, menus, and popups", "es": "Refracción óptica estilo macOS en Dock, menús y popups", "fr": "Réfraction optique style macOS sur le Dock et les menus", "de": "Optische macOS-Brechung für Dock, Menüs und Popups", "it": "Rifrazione ottica stile macOS su Dock, menu e popup"},
    "liquid_glass_transp": {"pt": "Transparência do Liquid Glass", "en": "Liquid Glass Transparency", "es": "Transparencia de Liquid Glass", "fr": "Transparence Liquid Glass", "de": "Liquid-Glass-Transparenz", "it": "Trasparenza Liquid Glass"},
    "liquid_glass_transp_sub": {"pt": "Ajuste o nível de transparência do vidro em tempo real", "en": "Adjust the glass transparency level in real time", "es": "Ajusta el nivel de transparencia en tiempo real", "fr": "Ajustez la transparence en temps réel", "de": "Glastransparenz in Echtzeit anpassen", "it": "Regola la trasparenza in tempo reale"},
    "preview_badge": {"pt": "Preview", "en": "Preview", "es": "Preview", "fr": "Preview", "de": "Preview", "it": "Preview"},
    "app_menu_style": {"pt": "Estilo do Menu de Aplicativos", "en": "Application Menu Style", "es": "Estilo del Menú de Aplicaciones", "fr": "Style du menu d'applications", "de": "App-Menü-Stil", "it": "Stile menu applicazioni"},
    "app_menu_style_sub": {"pt": "Alterne entre o Menu Iniciar estilo Windows/Zorin e a grade em tela cheia", "en": "Switch between Windows/Zorin Start Menu and full-screen app grid", "es": "Alterna entre el Menú Inicio estilo Windows/Zorin y la cuadrícula completa", "fr": "Basculez entre le menu Démarrer et la grille plein écran", "de": "Zwischen Startmenü und Vollbild-App-Raster wechseln", "it": "Alterna tra Menu Start e griglia a schermo intero"},
    "app_menu_zorin": {"pt": "Menu Iniciar (Zorin/Win)", "en": "Start Menu (Zorin/Win)", "es": "Menú Inicio (Zorin/Win)", "fr": "Menu Démarrer", "de": "Startmenü (Zorin/Win)", "it": "Menu Start (Zorin/Win)"},
    "app_menu_grid": {"pt": "Grade Tela Cheia", "en": "Full-Screen Grid", "es": "Cuadrícula Completa", "fr": "Grille plein écran", "de": "Vollbild-Raster", "it": "Griglia intera"},
    "macos_menubar": {"pt": "Barra de Menus estilo macOS no topo", "en": "macOS-style Top Menu Bar", "es": "Barra de Menús estilo macOS", "fr": "Barre de menus style macOS", "de": "macOS-Menüleiste oben", "it": "Barra dei menu stile macOS"},
    "macos_menubar_sub": {"pt": "Mostra Arquivo, Editar, Visualizar, Janela e Ajuda na barra superior", "en": "Shows File, Edit, View, Window, and Help in the top bar", "es": "Muestra Archivo, Editar, Ver, Ventana y Ayuda en la barra superior", "fr": "Affiche Fichier, Édition, Affichage, Fenêtre et Aide en haut", "de": "Zeigt Datei, Bearbeiten, Ansicht, Fenster und Hilfe oben", "it": "Mostra File, Modifica, Visualizza, Finestra e Aiuto in alto"},
    "tab_windows_bar": {"pt": "Janelas & Barra", "en": "Windows & Bar", "es": "Ventanas y Barra", "fr": "Fenêtres & Barre", "de": "Fenster & Leiste", "it": "Finestre e Barra"},
    "themes_adv_grp": {"pt": "Temas Avançados (Ícones, Cursor, Shell & Som)", "en": "Advanced Themes (Icons, Cursor, Shell & Sound)", "es": "Temas Avanzados (Iconos, Cursor, Shell y Sonido)", "fr": "Thèmes avancés (Icônes, Curseur, Shell & Son)", "de": "Erweiterte Themen (Symbole, Cursor, Shell & Klang)", "it": "Temi avanzati (Icone, Cursore, Shell e Suoni)"},
    "theme_icons": {"pt": "Pacote de Ícones", "en": "Icon Theme", "es": "Tema de Iconos", "fr": "Thème d'icônes", "de": "Symbolthema", "it": "Tema icone"},
    "theme_cursor": {"pt": "Cursor do Mouse", "en": "Cursor Theme", "es": "Tema de Cursor", "fr": "Thème de curseur", "de": "Zeigerthema", "it": "Tema cursore"},
    "theme_gtk": {"pt": "Tema de Aplicativos (GTK)", "en": "Applications Theme (GTK)", "es": "Tema de Aplicaciones (GTK)", "fr": "Thème d'applications (GTK)", "de": "Anwendungsthema (GTK)", "it": "Tema applicazioni (GTK)"},
    "theme_shell": {"pt": "Tema do Shell", "en": "Shell Theme", "es": "Tema del Shell", "fr": "Thème du Shell", "de": "Shell-Thema", "it": "Tema Shell"},
    "theme_sound": {"pt": "Tema de Som", "en": "Sound Theme", "es": "Tema de Sonido", "fr": "Thème sonore", "de": "Klangthema", "it": "Tema sonoro"},
    "font_ui": {"pt": "Fonte da Interface", "en": "Interface Font", "es": "Fuente de la Interfaz", "fr": "Police de l'interface", "de": "Oberflächenschrift", "it": "Carattere interfaccia"},
    "font_doc": {"pt": "Fonte de Documentos", "en": "Document Font", "es": "Fuente de Documentos", "fr": "Police de documents", "de": "Dokumentschrift", "it": "Carattere documenti"},
    "font_mono": {"pt": "Fonte Monoespaçada", "en": "Monospace Font", "es": "Fuente Monoespaciada", "fr": "Police à chasse fixe", "de": "Festbreitenschrift", "it": "Carattere monospazio"},
    "font_titlebar": {"pt": "Fonte da Barra de Título", "en": "Titlebar Font", "es": "Fuente de Barra de Título", "fr": "Police de barre de titre", "de": "Titelleistenschrift", "it": "Carattere barra del titolo"},
    "font_hinting": {"pt": "Hinting de Fontes", "en": "Font Hinting", "es": "Hinting de Fuentes", "fr": "Optimisation des polices", "de": "Schrift-Hinting", "it": "Hinting caratteri"},
    "font_aa": {"pt": "Suavização (Antialiasing)", "en": "Antialiasing", "es": "Suavizado (Antialiasing)", "fr": "Anticrénelage", "de": "Kantenglättung", "it": "Antialiasing"},
    "text_scale": {"pt": "Escala de Texto", "en": "Text Scaling", "es": "Escala de Texto", "fr": "Échelle du texte", "de": "Textskalierung", "it": "Scala testo"},
    "win_bar_grp": {"pt": "Barra de Título das Janelas", "en": "Window Titlebars", "es": "Barras de Título", "fr": "Barres de titre", "de": "Fenstertitelleisten", "it": "Barre del titolo"},
    "win_btn_side": {"pt": "Posição dos Botões", "en": "Button Placement", "es": "Posición de Botones", "fr": "Position des boutons", "de": "Knopfposition", "it": "Posizione pulsanti"},
    "win_btn_max": {"pt": "Botão Maximizar", "en": "Maximize Button", "es": "Botón Maximizar", "fr": "Bouton Maximiser", "de": "Maximieren-Knopf", "it": "Pulsante Massimizza"},
    "win_btn_min": {"pt": "Botão Minimizar", "en": "Minimize Button", "es": "Botón Minimizar", "fr": "Bouton Minimiser", "de": "Minimieren-Knopf", "it": "Pulsante Minimizza"},
    "win_behav_grp": {"pt": "Comportamento das Janelas", "en": "Window Behavior", "es": "Comportamiento de Ventanas", "fr": "Comportement des fenêtres", "de": "Fensterverhalten", "it": "Comportamento finestre"},
    "win_center": {"pt": "Centralizar novas janelas", "en": "Center New Windows", "es": "Centrar nuevas ventanas", "fr": "Centrer les nouvelles fenêtres", "de": "Neue Fenster zentrieren", "it": "Centra nuove finestre"},
    "win_modal": {"pt": "Anexar diálogos modais à janela", "en": "Attach Modal Dialogs", "es": "Adjuntar diálogos modales", "fr": "Attacher les boîtes modales", "de": "Modale Dialoge anhängen", "it": "Collega finestre modali"},
    "win_dblclick": {"pt": "Duplo clique na barra de título", "en": "Titlebar Double-Click", "es": "Doble clic en barra de título", "fr": "Double-clic barre de titre", "de": "Doppelklick Titelleiste", "it": "Doppio clic barra titolo"},
    "win_focus": {"pt": "Foco das Janelas", "en": "Window Focus", "es": "Foco de Ventanas", "fr": "Focus des fenêtres", "de": "Fensterfokus", "it": "Focus finestre"},
    "topbar_grp": {"pt": "Barra Superior & Relógio", "en": "Top Bar & Clock", "es": "Barra Superior y Reloj", "fr": "Barre supérieure & Horloge", "de": "Obere Leiste & Uhr", "it": "Barra superiore e Orologio"},
    "tb_battery": {"pt": "Porcentagem da Bateria", "en": "Battery Percentage", "es": "Porcentaje de Batería", "fr": "Pourcentage de batterie", "de": "Akkustand in Prozent", "it": "Percentuale batteria"},
    "tb_weekday": {"pt": "Dia da Semana no Relógio", "en": "Clock Weekday", "es": "Día de la Semana", "fr": "Jour de la semaine", "de": "Wochentag in Uhr", "it": "Giorno della settimana"},
    "tb_date": {"pt": "Data no Relógio", "en": "Clock Date", "es": "Fecha en el Reloj", "fr": "Date dans l'horloge", "de": "Datum in Uhr", "it": "Data nell'orologio"},
    "tb_seconds": {"pt": "Segundos no Relógio", "en": "Clock Seconds", "es": "Segundos en el Reloj", "fr": "Secondes dans l'horloge", "de": "Sekunden in Uhr", "it": "Secondi nell'orologio"},
    "tb_weeknum": {"pt": "Número das Semanas no Calendário", "en": "Calendar Week Numbers", "es": "Números de Semana", "fr": "Numéros de semaine", "de": "Kalenderwochen", "it": "Numeri settimana"},
    "mouse_grp": {"pt": "Mouse & Touchpad", "en": "Mouse & Touchpad", "es": "Ratón y Touchpad", "fr": "Souris & Pavé tactile", "de": "Maus & Touchpad", "it": "Mouse e Touchpad"},
    "touchpad_dwt": {"pt": "Desativar Touchpad ao digitar", "en": "Disable Touchpad While Typing", "es": "Desactivar Touchpad al escribir", "fr": "Désactiver le pavé en tapant", "de": "Touchpad beim Tippen deaktivieren", "it": "Disattiva touchpad durante digitazione"},
    "middle_paste": {"pt": "Colar com botão do meio do mouse", "en": "Middle Click Paste", "es": "Pegar con botón central", "fr": "Coller avec clic milieu", "de": "Einfügen per Mittelklick", "it": "Incolla con tasto centrale"},

    # --- Clipboard ---
    "clip_title": {"pt": "Área de Transferência", "en": "Clipboard History", "es": "Historial del Portapapeles", "fr": "Historique du presse-papiers", "de": "Zwischenablage", "it": "Cronologia appunti"},
    "clip_clear": {"pt": "Limpar histórico", "en": "Clear history", "es": "Limpiar historial", "fr": "Effacer l'historique", "de": "Verlauf löschen", "it": "Cancella cronologia"},
    "clip_search": {"pt": "Buscar no histórico (textos e imagens)...", "en": "Search history (text & images)...", "es": "Buscar en el historial...", "fr": "Rechercher dans l'historique...", "de": "Verlauf durchsuchen...", "it": "Cerca nella cronologia..."},
    "clip_img_meta": {"pt": "Imagem copiada · {ts}", "en": "Copied image · {ts}", "es": "Imagen copiada · {ts}", "fr": "Image copiée · {ts}", "de": "Kopiertes Bild · {ts}", "it": "Immagine copiata · {ts}"},
    "clip_txt_meta": {"pt": "Texto · {ts}", "en": "Text · {ts}", "es": "Texto · {ts}", "fr": "Texte · {ts}", "de": "Text · {ts}", "it": "Testo · {ts}"},
    "clip_empty": {"pt": "Histórico vazio", "en": "History is empty", "es": "Historial vacío", "fr": "Historique vide", "de": "Verlauf ist leer", "it": "Cronologia vuota"},
    "clip_empty_desc": {"pt": "Copie textos ou imagens (Ctrl+C / Print) para vê-los aqui e colar com um clique.", "en": "Copy text or images (Ctrl+C / Print) to see them here and paste with one click.", "es": "Copia texto o imágenes para verlos aquí y pegarlos con un clic.", "fr": "Copiez du texte ou des images pour les coller en un clic.", "de": "Kopieren Sie Text oder Bilder, um sie hier einzufügen.", "it": "Copia testo o immagini per incollarli con un clic."},

    # --- Hello ---
    "hello_title": {"pt": "ZeravoOS Hello", "en": "ZeravoOS Hello", "es": "ZeravoOS Hello", "fr": "ZeravoOS Hello", "de": "ZeravoOS Hello", "it": "ZeravoOS Hello"},
    "hello_hero": {"pt": "ZeravoOS Hello — Autenticação Segura", "en": "ZeravoOS Hello — Secure Authentication", "es": "ZeravoOS Hello — Autenticación Segura", "fr": "ZeravoOS Hello — Authentification sécurisée", "de": "ZeravoOS Hello — Sichere Anmeldung", "it": "ZeravoOS Hello — Autenticazione sicura"},
    "hello_sub": {"pt": "Biometria, Chaves FIDO2 e Passkeys integrados ao Chaveiro do Sistema e ao Navegador", "en": "Biometrics, FIDO2 Security Keys, and Passkeys integrated with System Keyring & Browser", "es": "Biometría, llaves FIDO2 y Passkeys integrados con el sistema y navegador", "fr": "Biométrie, clés FIDO2 et Passkeys intégrés au système et navigateur", "de": "Biometrie, FIDO2-Schlüssel und Passkeys für System & Browser", "it": "Biometria, chiavi FIDO2 e Passkey integrati nel sistema"},
    "fp_grp": {"pt": "Impressão Digital (Biometria)", "en": "Fingerprint (Biometrics)", "es": "Huella Digital (Biometría)", "fr": "Empreinte digitale", "de": "Fingerabdruck (Biometrie)", "it": "Impronta digitale"},
    "fp_enroll": {"pt": "Cadastrar Digital", "en": "Enroll Fingerprint", "es": "Registrar Huella", "fr": "Enregistrer l'empreinte", "de": "Fingerabdruck registrieren", "it": "Registra impronta"},
    "pk_grp": {"pt": "Passkeys & Chaves de Segurança (FIDO2 / WebAuthn)", "en": "Passkeys & Security Keys (FIDO2 / WebAuthn)", "es": "Passkeys y Llaves de Seguridad (FIDO2)", "fr": "Passkeys & Clés de sécurité (FIDO2)", "de": "Passkeys & Sicherheitsschlüssel (FIDO2)", "it": "Passkey e Chiavi di sicurezza (FIDO2)"},
    "u2f_reg": {"pt": "Registrar Chave FIDO2", "en": "Register FIDO2 Key", "es": "Registrar Llave FIDO2", "fr": "Enregistrer clé FIDO2", "de": "FIDO2-Schlüssel registrieren", "it": "Registra chiave FIDO2"},
    "open_passkeys": {"pt": "Abrir Passkeys", "en": "Open Passkeys", "es": "Abrir Passkeys", "fr": "Ouvrir Passkeys", "de": "Passkeys öffnen", "it": "Apri Passkey"},
    "kr_grp": {"pt": "Chaveiro do Sistema & Senha da Conta", "en": "System Keyring & Account Password", "es": "Llavero del Sistema y Contraseña", "fr": "Trousseau système & Compte", "de": "System-Schlüsselbund & Konto", "it": "Portachiavi di sistema e Account"},
    "acct_settings": {"pt": "Configurações de Conta", "en": "Account Settings", "es": "Configuración de Cuenta", "fr": "Paramètres du compte", "de": "Kontoeinstellungen", "it": "Impostazioni account"},

    # --- Security Center (Antivirus ClamAV/ClamTK + UFW Firewall) ---
    "sec_title": {"pt": "Segurança do ZeravoOS", "en": "ZeravoOS Security", "es": "Seguridad de ZeravoOS", "fr": "Sécurité ZeravoOS", "de": "ZeravoOS-Sicherheit", "it": "Sicurezza ZeravoOS"},
    "sec_tab_overview": {"pt": "Proteção", "en": "Overview", "es": "Protección", "fr": "Aperçu", "de": "Übersicht", "it": "Panoramica"},
    "sec_tab_av": {"pt": "Antivírus", "en": "Antivirus", "es": "Antivirus", "fr": "Antivirus", "de": "Antivirus", "it": "Antivirus"},
    "sec_tab_fw": {"pt": "Firewall", "en": "Firewall", "es": "Firewall", "fr": "Pare-feu", "de": "Firewall", "it": "Firewall"},
    "sec_status_protected": {"pt": "Seu dispositivo está protegido", "en": "Your device is protected", "es": "Tu dispositivo está protegido", "fr": "Votre appareil est protégé", "de": "Ihr Gerät ist geschützt", "it": "Il dispositivo è protetto"},
    "sec_status_attention": {"pt": "Atenção recomendada na segurança", "en": "Security attention recommended", "es": "Se recomienda revisar la seguridad", "fr": "Attention de sécurité recommandée", "de": "Sicherheitshinweis empfohlen", "it": "Attenzione sicurezza consigliata"},
    "sec_status_sub_ok": {"pt": "Antivírus ClamAV/ClamTK e Firewall UFW ativos e prontos", "en": "ClamAV/ClamTK Antivirus and UFW Firewall are active and ready", "es": "Antivirus ClamAV/ClamTK y Firewall UFW activos", "fr": "Antivirus ClamAV/ClamTK et pare-feu UFW actifs", "de": "ClamAV/ClamTK-Antivirus und UFW-Firewall aktiv", "it": "Antivirus ClamAV/ClamTK e Firewall UFW attivi"},
    "sec_status_sub_warn": {"pt": "Verifique o Firewall UFW ou atualize as definições de vírus", "en": "Check UFW Firewall status or update virus definitions", "es": "Revisa el Firewall UFW o actualiza las definiciones de virus", "fr": "Vérifiez le pare-feu UFW ou mettez à jour les définitions", "de": "Prüfen Sie UFW-Firewall oder aktualisieren Sie Virendefinitionen", "it": "Controlla il Firewall UFW o aggiorna le definizioni virus"},
    "sec_areas_grp": {"pt": "Áreas de Proteção", "en": "Security Areas", "es": "Áreas de Protección", "fr": "Domaines de sécurité", "de": "Sicherheitsbereiche", "it": "Aree di sicurezza"},
    "sec_av_card": {"pt": "Proteção contra Vírus e Ameaças", "en": "Virus & Threat Protection", "es": "Protección contra Virus y Amenazas", "fr": "Protection contre les virus", "de": "Viren- & Bedrohungsschutz", "it": "Protezione da virus e minacce"},
    "sec_fw_card": {"pt": "Firewall e Proteção de Rede (UFW)", "en": "Firewall & Network Protection (UFW)", "es": "Firewall y Protección de Red (UFW)", "fr": "Pare-feu et protection réseau (UFW)", "de": "Firewall & Netzwerkschutz (UFW)", "it": "Firewall e protezione rete (UFW)"},
    "sec_hello_card": {"pt": "Proteção da Conta e Biometria", "en": "Account & Biometric Protection", "es": "Protección de Cuenta y Biometría", "fr": "Protection du compte et biométrie", "de": "Konto- & Biometrieschutz", "it": "Protezione account e biometria"},
    "sec_hello_sub": {"pt": "Impressão digital, chaves FIDO2 e Passkeys (ZeravoOS Hello)", "en": "Fingerprint, FIDO2 keys and Passkeys (ZeravoOS Hello)", "es": "Huella digital, llaves FIDO2 y Passkeys (ZeravoOS Hello)", "fr": "Empreinte, clés FIDO2 et Passkeys (ZeravoOS Hello)", "de": "Fingerabdruck, FIDO2-Schlüssel & Passkeys", "it": "Impronta, chiavi FIDO2 e Passkey"},
    "sec_manage": {"pt": "Gerenciar", "en": "Manage", "es": "Gestionar", "fr": "Gérer", "de": "Verwalten", "it": "Gestisci"},
    "sec_av_defs_grp": {"pt": "Definições de Vírus (ClamAV / Freshclam)", "en": "Virus Definitions (ClamAV / Freshclam)", "es": "Definiciones de Virus (ClamAV)", "fr": "Définitions de virus (ClamAV)", "de": "Virendefinitionen (ClamAV)", "it": "Definizioni virus (ClamAV)"},
    "sec_av_db_title": {"pt": "Base de Assinaturas de Vírus", "en": "Virus Signature Database", "es": "Base de Firmas de Virus", "fr": "Base de signatures virales", "de": "Virensignatur-Datenbank", "it": "Database firme virus"},
    "sec_av_update_now": {"pt": "Atualizar Agora", "en": "Update Now", "es": "Actualizar Ahora", "fr": "Mettre à jour", "de": "Jetzt aktualisieren", "it": "Aggiorna ora"},
    "sec_av_auto_title": {"pt": "Atualização Automática da Lista de Vírus", "en": "Automatic Virus List Updates", "es": "Actualización Automática de Definiciones", "fr": "Mise à jour automatique des définitions", "de": "Automatische Definitions-Updates", "it": "Aggiornamento automatico definizioni"},
    "sec_av_auto_sub": {"pt": "Escolha com que frequência o ZeravoOS atualiza as definições do ClamAV", "en": "Choose how often ZeravoOS updates ClamAV virus definitions", "es": "Elige con qué frecuencia se actualizan las definiciones", "fr": "Choisissez la fréquence de mise à jour des définitions", "de": "Wählen Sie das Aktualisierungsintervall für ClamAV", "it": "Scegli la frequenza di aggiornamento di ClamAV"},
    "sec_sched_off": {"pt": "Desativado (Manual)", "en": "Disabled (Manual)", "es": "Desactivado (Manual)", "fr": "Désactivé (Manuel)", "de": "Deaktiviert (Manuell)", "it": "Disattivato (Manuale)"},
    "sec_sched_6h": {"pt": "A cada 6 horas", "en": "Every 6 hours", "es": "Cada 6 horas", "fr": "Toutes les 6 heures", "de": "Alle 6 Stunden", "it": "Ogni 6 ore"},
    "sec_sched_daily": {"pt": "Diariamente (Recomendado)", "en": "Daily (Recommended)", "es": "Diariamente (Recomendado)", "fr": "Quotidien (Recommandé)", "de": "Täglich (Empfohlen)", "it": "Giornaliero (Consigliato)"},
    "sec_sched_weekly": {"pt": "Semanalmente", "en": "Weekly", "es": "Semanalmente", "fr": "Hebdomadaire", "de": "Wöchentlich", "it": "Settimanale"},
    "sec_av_scan_grp": {"pt": "Verificação de Ameaças", "en": "Threat Scanning", "es": "Análisis de Amenazas", "fr": "Analyse des menaces", "de": "Bedrohungsprüfung", "it": "Scansione minacce"},
    "sec_scan_quick": {"pt": "Verificação Rápida", "en": "Quick Scan", "es": "Análisis Rápido", "fr": "Analyse rapide", "de": "Schnellprüfung", "it": "Scansione rapida"},
    "sec_scan_quick_sub": {"pt": "Verifica Downloads, Documentos e Área de Trabalho", "en": "Scans Downloads, Documents, and Desktop", "es": "Analiza Descargas, Documentos y Escritorio", "fr": "Analyse Téléchargements, Documents et Bureau", "de": "Prüft Downloads, Dokumente und Schreibtisch", "it": "Scansiona Download, Documenti e Scrivania"},
    "sec_scan_full": {"pt": "Verificação Completa", "en": "Full Scan", "es": "Análisis Completo", "fr": "Analyse complète", "de": "Vollständige Prüfung", "it": "Scansione completa"},
    "sec_scan_full_sub": {"pt": "Verifica toda a pasta pessoal do usuário", "en": "Scans your entire home directory", "es": "Analiza toda tu carpeta personal", "fr": "Analyse tout votre dossier personnel", "de": "Prüft Ihr gesamtes Benutzerverzeichnis", "it": "Scansiona tutta la cartella personale"},
    "sec_scan_custom": {"pt": "Verificar Pasta Personalizada...", "en": "Scan Custom Folder...", "es": "Analizar Carpeta...", "fr": "Analyser un dossier...", "de": "Ordner prüfen...", "it": "Scansiona cartella..."},
    "sec_scan_custom_sub": {"pt": "Escolha qualquer pasta ou unidade externa para analisar", "en": "Pick any folder or external drive to scan", "es": "Elige cualquier carpeta o unidad externa", "fr": "Choisissez un dossier ou disque externe", "de": "Beliebigen Ordner oder USB-Laufwerk wählen", "it": "Scegli una cartella o unità esterna"},
    "sec_scan_btn": {"pt": "Verificar", "en": "Scan", "es": "Analizar", "fr": "Analyser", "de": "Prüfen", "it": "Scansiona"},
    "sec_scan_stop": {"pt": "Parar", "en": "Stop", "es": "Detener", "fr": "Arrêter", "de": "Stoppen", "it": "Ferma"},
    "sec_auto_quar": {"pt": "Mover ameaças para quarentena automaticamente", "en": "Automatically quarantine detected threats", "es": "Mover amenazas a cuarentena automáticamente", "fr": "Mettre automatiquement les menaces en quarantaine", "de": "Bedrohungen automatisch in Quarantäne verschieben", "it": "Metti automaticamente le minacce in quarantena"},
    "sec_clamtk_grp": {"pt": "Quarentena & Interface ClamTK", "en": "Quarantine & ClamTK Interface", "es": "Cuarentena e Interfaz ClamTK", "fr": "Quarantaine & Interface ClamTK", "de": "Quarantäne & ClamTK", "it": "Quarantena e ClamTK"},
    "sec_quar_title": {"pt": "Quarentena do ClamTK", "en": "ClamTK Quarantine", "es": "Cuarentena de ClamTK", "fr": "Quarantaine ClamTK", "de": "ClamTK-Quarantäne", "it": "Quarantena ClamTK"},
    "sec_quar_clear": {"pt": "Limpar Quarentena", "en": "Empty Quarantine", "es": "Vaciar Cuarentena", "fr": "Vider la quarantaine", "de": "Quarantäne leeren", "it": "Svuota quarantena"},
    "sec_open_clamtk": {"pt": "Abrir ClamTK", "en": "Open ClamTK", "es": "Abrir ClamTK", "fr": "Ouvrir ClamTK", "de": "ClamTK öffnen", "it": "Apri ClamTK"},
    "sec_clamtk_sub": {"pt": "Abre o painel clássico do ClamTK para opções avançadas e histórico", "en": "Open classic ClamTK for advanced options and scan history", "es": "Abre el panel clásico de ClamTK para opciones avanzadas", "fr": "Ouvre ClamTK pour les options avancées et l'historique", "de": "Öffnet ClamTK für erweiterte Optionen und Verlauf", "it": "Apre ClamTK per opzioni avanzate e cronologia"},
    "sec_fw_main_grp": {"pt": "Firewall do Sistema (UFW)", "en": "System Firewall (UFW)", "es": "Firewall del Sistema (UFW)", "fr": "Pare-feu système (UFW)", "de": "System-Firewall (UFW)", "it": "Firewall di sistema (UFW)"},
    "sec_fw_toggle": {"pt": "Proteção de Firewall (UFW)", "en": "Firewall Protection (UFW)", "es": "Protección de Firewall (UFW)", "fr": "Protection pare-feu (UFW)", "de": "Firewall-Schutz (UFW)", "it": "Protezione Firewall (UFW)"},
    "sec_fw_toggle_sub": {"pt": "Filtra conexões de rede não autorizadas automaticamente", "en": "Automatically filters unauthorized network connections", "es": "Filtra conexiones de red no autorizadas automáticamente", "fr": "Filtre automatiquement les connexions non autorisées", "de": "Filtert automatisch unautorisierte Netzwerkverbindungen", "it": "Filtra automaticamente le connessioni non autorizzate"},
    "sec_fw_in_pol": {"pt": "Conexões de Entrada", "en": "Incoming Connections", "es": "Conexiones Entrantes", "fr": "Connexions entrantes", "de": "Eingehende Verbindungen", "it": "Connessioni in ingresso"},
    "sec_fw_out_pol": {"pt": "Conexões de Saída", "en": "Outgoing Connections", "es": "Conexiones Salientes", "fr": "Connexions sortantes", "de": "Ausgehende Verbindungen", "it": "Connessioni in uscita"},
    "sec_pol_deny": {"pt": "Negar (Recomendado)", "en": "Deny (Recommended)", "es": "Denegar (Recomendado)", "fr": "Refuser (Recommandé)", "de": "Verweigern (Empfohlen)", "it": "Nega (Consigliato)"},
    "sec_pol_allow": {"pt": "Permitir", "en": "Allow", "es": "Permitir", "fr": "Autoriser", "de": "Erlauben", "it": "Consenti"},
    "sec_pol_reject": {"pt": "Rejeitar", "en": "Reject", "es": "Rechazar", "fr": "Rejeter", "de": "Ablehnen", "it": "Rifiuta"},
    "sec_fw_presets": {"pt": "Serviços Rápidos", "en": "Quick Service Rules", "es": "Reglas Rápidas de Servicios", "fr": "Règles rapides de services", "de": "Schnellregeln für Dienste", "it": "Regole rapide servizi"},
    "sec_fw_add_grp": {"pt": "Adicionar Regra Personalizada", "en": "Add Custom Rule", "es": "Añadir Regla Personalizada", "fr": "Ajouter une règle personnalisée", "de": "Benutzerdefinierte Regel hinzufügen", "it": "Aggiungi regola personalizzata"},
    "sec_fw_port": {"pt": "Porta ou Serviço (ex: 8080, 22, http)", "en": "Port or Service (e.g. 8080, 22, http)", "es": "Puerto o Servicio (ej: 8080, 22)", "fr": "Port ou service (ex: 8080, 22)", "de": "Port oder Dienst (z.B. 8080, 22)", "it": "Porta o servizio (es: 8080, 22)"},
    "sec_fw_proto": {"pt": "Protocolo", "en": "Protocol", "es": "Protocolo", "fr": "Protocole", "de": "Protokoll", "it": "Protocollo"},
    "sec_fw_action": {"pt": "Ação", "en": "Action", "es": "Acción", "fr": "Action", "de": "Aktion", "it": "Azione"},
    "sec_fw_add_btn": {"pt": "Adicionar Regra", "en": "Add Rule", "es": "Añadir Regla", "fr": "Ajouter la règle", "de": "Regel hinzufügen", "it": "Aggiungi regola"},
    "sec_fw_rules_grp": {"pt": "Regras Ativas do UFW", "en": "Active UFW Rules", "es": "Reglas Activas de UFW", "fr": "Règles UFW actives", "de": "Aktive UFW-Regeln", "it": "Regole UFW attive"},
    "sec_fw_no_rules": {"pt": "Nenhuma regra personalizada configurada", "en": "No custom rules configured", "es": "No hay reglas personalizadas", "fr": "Aucune règle personnalisée", "de": "Keine benutzerdefinierten Regeln", "it": "Nessuna regola personalizzata"},
    "sec_log_label": {"pt": "Registro de Verificação / Segurança", "en": "Scan / Security Log", "es": "Registro de Seguridad", "fr": "Journal de sécurité", "de": "Sicherheitsprotokoll", "it": "Registro di sicurezza"},
}


def T(key, **kwargs):
    entry = STRINGS.get(key)
    if not entry:
        return key
    text = entry.get(LANG) or entry.get("en") or entry.get("pt") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
