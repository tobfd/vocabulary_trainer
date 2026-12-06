; Inno Setup script for setup.exe. Build the application with PyInstaller first, then
; run from the repository root:
;
;     iscc /DAppVersion=2.0.0 installer\setup.iss
;
; The installer is written to dist\setup.exe.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

#define AppName "Vocabulary-Trainer"
#define AppPublisher "tobfd"
#define AppExeName "Vocabulary-Trainer.exe"
#define BuildDir "..\dist\Vocabulary-Trainer"

[Setup]
; Never change the AppId: Windows uses it to recognize updates of this application.
AppId={{EC1DB651-11B3-43C1-A2CC-F7D6E550821F}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://tobfd.de
AppSupportURL=https://github.com/tobfd/vocabulary_trainer
AppUpdatesURL=https://github.com/tobfd/vocabulary_trainer/releases
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\{#AppPublisher}\{#AppName}
DisableProgramGroupPage=yes
; Installs for the current user without admin rights; an admin can choose all users.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=..\img\logo.ico
UninstallDisplayIcon={app}\_internal\img\un.ico
UninstallDisplayName={#AppName}
OutputDir=..\dist
OutputBaseFilename=setup
WizardStyle=modern
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#BuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
; -first shows the welcome window on the first start.
Filename: "{app}\{#AppExeName}"; Parameters: "-first"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
