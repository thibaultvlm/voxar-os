// =========================================
//  Voxar OS - disposition du bureau
//  Barre du haut façon Mac + dock centré façon Windows 11 / macOS
// =========================================

// --- Fond d'écran Voxar sur tous les bureaux ---
var allDesktops = desktops();
for (var i = 0; i < allDesktops.length; i++) {
    var d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/Voxar/");
}

// --- Barre du haut (façon macOS) ---
// Menu de l'appli active à gauche, horloge au centre, zone système à droite
var topBar = new Panel;
topBar.location = "top";
topBar.height = 30;
topBar.addWidget("org.kde.plasma.appmenu");
topBar.addWidget("org.kde.plasma.panelspacer");
var clock = topBar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
topBar.addWidget("org.kde.plasma.panelspacer");
topBar.addWidget("org.kde.plasma.systemtray");

// --- Dock du bas (flottant, centré) ---
// Bouton Démarrer façon Windows + applis épinglées façon Mac
var dock = new Panel;
dock.location = "bottom";
dock.height = 52;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "dodgewindows";

var start = dock.addWidget("org.kde.plasma.kickoff");
start.currentConfigGroup = ["General"];
start.writeConfig("icon", "start-here-kde-symbolic");

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:org.mozilla.firefox.desktop",
    "applications:com.valvesoftware.Steam.desktop",
    "applications:org.kde.discover.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:systemsettings.desktop"
]);
tasks.writeConfig("showOnlyCurrentDesktop", "false");

dock.addWidget("org.kde.plasma.trash");
