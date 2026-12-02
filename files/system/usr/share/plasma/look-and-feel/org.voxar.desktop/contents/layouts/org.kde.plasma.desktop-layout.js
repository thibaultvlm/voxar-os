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

// --- Barre du haut (façon macOS) : collée en haut, pleine largeur ---
var topBar = new Panel;
topBar.location = "top";
topBar.height = 30;
topBar.floating = false;

// Logo Voxar à gauche (ouvre le menu des applis, comme le menu Pomme)
var logo = topBar.addWidget("org.kde.plasma.kickoff");
logo.currentConfigGroup = ["General"];
logo.writeConfig("icon", "voxar-start");

// Menu de l'appli active (s'affiche quand une fenêtre KDE/Qt est au premier plan)
topBar.addWidget("org.kde.plasma.appmenu");
topBar.addWidget("org.kde.plasma.panelspacer");

// Horloge sur une seule ligne : "mer. 2 déc.  09:20"
var clock = topBar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
clock.writeConfig("dateDisplayFormat", 1);          // 1 = à côté de l'heure
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");

topBar.addWidget("org.kde.plasma.panelspacer");
topBar.addWidget("org.kde.plasma.systemtray");

// --- Dock du bas (flottant, centré) ---
var dock = new Panel;
dock.location = "bottom";
dock.height = 60;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "dodgewindows";

// Bouton Démarrer façon Windows, avec l'icône Voxar
var start = dock.addWidget("org.kde.plasma.kickoff");
start.currentConfigGroup = ["General"];
start.writeConfig("icon", "voxar-start");

// Applis épinglées façon Mac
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
