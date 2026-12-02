// =========================================
//  Voxar OS - disposition du bureau
//  Barre du haut translucide façon macOS + dock en verre flouté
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

// --- Barre du haut : fine, collée en haut, translucide ---
var topBar = new Panel;
topBar.location = "top";
topBar.height = 28;
topBar.floating = false;

var logo = topBar.addWidget("org.kde.plasma.kickoff");
logo.currentConfigGroup = ["General"];
logo.writeConfig("icon", "voxar-start");

topBar.addWidget("org.kde.plasma.appmenu");
topBar.addWidget("org.kde.plasma.panelspacer");

var clock = topBar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
clock.writeConfig("dateDisplayFormat", 1);
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");

topBar.addWidget("org.kde.plasma.panelspacer");
topBar.addWidget("org.kde.plasma.systemtray");
makeGlass(topBar);

// --- Dock : flottant, centré, en verre ---
var dock = new Panel;
dock.location = "bottom";
dock.height = 64;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "dodgewindows";

var start = dock.addWidget("org.kde.plasma.kickoff");
start.currentConfigGroup = ["General"];
start.writeConfig("icon", "voxar-start");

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

dock.addWidget("org.kde.plasma.trash");
makeGlass(dock);
