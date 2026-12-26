; Instalador de Windows para CyberDeck Local (Inno Setup 6)
#define MyAppName "CyberDeck Local"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "ilidan0719"
#define MyAppURL "https://github.com/ilidan0719/cyberdeck-local"
#define MyAppExeName "CyberDeckLocal.exe"

[Setup]
AppId={{8F5E3A21-7D4C-4B9E-9A12-C3D4E5F60719}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=dist
OutputBaseFilename=CyberDeck-Local-Setup
SetupIconFile=cyberdeck.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "Iniciar CyberDeck Local automaticamente con Windows"; GroupDescription: "Opciones de inicio:"; Flags: unchecked
Name: "firewall"; Description: "Permitir puerto 8765 en Firewall de Windows (red Privada, para el celular)"; GroupDescription: "Red local:"

[Files]
Source: "..\server\dist\CyberDeckLocal\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Abrir Panel Web (QR)"; Filename: "http://localhost:8765"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: autostart

[Run]
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""CyberDeck Local (TCP 8765)"" dir=in action=allow protocol=TCP localport=8765 profile=private"; Flags: runhidden; Tasks: firewall
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""CyberDeck Local (TCP 8765)"""; Flags: runhidden; RunOnceId: "RemoveFirewallRule"
