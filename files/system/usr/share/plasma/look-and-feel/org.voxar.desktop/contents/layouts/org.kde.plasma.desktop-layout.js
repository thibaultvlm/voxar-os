// =========================================
//  Voxar OS - disposition du bureau, façon macOS
//  Barre de menus fine en haut + dock en verre flottant en bas
// =========================================

// Rend un panneau translucide (le flou KWin passe derrière = effet verre)
// panelOpacity : 0 = adaptatif, 1 = opaque, 2 = translucide
function makeGlass(panel) {
    try {
        var shell = ConfigFile("plasmashellrc");
        shell.group = "PlasmaViews";
        var view = ConfigFile(shell, "Panel " + panel.id);
        view.writeEntry("panelOpacity", 2);
    } catch (e) {
        print("Voxar : impossible de régler la transparence du panneau " + panel.id);
    }
}

// --- Fond d'écran Voxar sur tous les bureaux ---
var allDesktops = desktops();
for (var i = 0; i < allDesktops.length; i++) {
    var d = allDesktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/Voxar/");
}

// --- Barre de menus : logo, menus de l'appli active, ... , icônes système, date + heure ---
var topBar = new Panel;
topBar.location = "top";
topBar.height = 30;
topBar.floating = false;

// Logo Voxar = menu Voxar (comme le menu Pomme)
topBar.addWidget("org.voxar.menu");

// Menus de l'application active (Fichier, Édition...)
topBar.addWidget("org.kde.plasma.appmenu");
topBar.addWidget("org.kde.plasma.panelspacer");

topBar.addWidget("org.kde.plasma.systemtray");

// Date et heure à droite, comme sur macOS : "mer. 2 déc. 09:41"
var clock = topBar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
clock.writeConfig("dateDisplayFormat", 1);
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");
// Taille de texte fixe, comme la barre de menus macOS (sinon Plasma l'étire à la hauteur de la barre)
clock.writeConfig("autoFontAndSize", "false");
clock.writeConfig("fontFamily", "Inter");
clock.writeConfig("fontWeight", 500);
clock.writeConfig("fontSize", 10);
makeGlass(topBar);

// --- Dock : flottant, centré, en verre ---
var dock = new Panel;
dock.location = "bottom";
dock.height = 64;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "dodgewindows";

// Launchpad : toutes les applis en plein écran
dock.addWidget("org.voxar.launchpad");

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
tasks.writeConfig("iconSpacing", 2);
// Une seule icône par appli, même avec plusieurs fenêtres (comme le dock macOS)
tasks.writeConfig("groupingStrategy", 1);

// Séparateur puis corbeille, à droite du dock
dock.addWidget("org.kde.plasma.marginsseparator");
dock.addWidget("org.kde.plasma.trash");
makeGlass(dock);
