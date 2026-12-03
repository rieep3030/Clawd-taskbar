; Clawd taskbar インストーラー（Inno Setup 6）
; build.bat から iscc で呼ばれる。先に PyInstaller で dist\ClawdTaskbar と dist\clawd_hook を作っておくこと。

#define AppName "Clawd Taskbar"
#define AppVersion "1.1.1"
#define AppExe "ClawdTaskbar.exe"
#define HookExe "clawd_hook.exe"

[Setup]
AppId={{ABB200DC-7E5C-419C-ACF2-7FED3243291B}
AppName={#AppName}
AppVersion={#AppVersion}
; ユーザー単位でインストール（管理者権限不要。hooks 設定・自動実行もユーザー単位のため）
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\ClawdTaskbar
DisableProgramGroupPage=yes
DisableDirPage=yes
OutputDir=output
OutputBaseFilename=ClawdTaskbar-Setup-{#AppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; 上書きインストール時に起動中のマスコットを閉じる
CloseApplications=yes
; 前の版（1.1.0 以前）の「.claude_pet をフォルダごと削除」を引き継がないよう、
; 既存のアンインストール記録に追記せず上書きする
UninstallLogMode=overwrite

[Languages]
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"

[Tasks]
Name: "autostart"; Description: "Windows のサインイン時に自動で起動する"
Name: "hooks"; Description: "Claude Code の hooks に登録する（settings.json をバックアップしてから追記）"

[Files]
Source: "dist\ClawdTaskbar\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "dist\clawd_hook\*"; DestDir: "{app}\hook"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{userprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: autostart

[Run]
Filename: "{app}\hook\{#HookExe}"; Parameters: "register"; Tasks: hooks; Flags: runhidden waituntilterminated; StatusMsg: "Claude Code の hooks に登録しています..."
Filename: "{app}\{#AppExe}"; Description: "{#AppName} を起動する"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; 1) 起動中のマスコットを止める  2) 自分が追記した hooks だけを取り除く
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM {#AppExe}"; Flags: runhidden waituntilterminated; RunOnceId: "KillPet"
Filename: "{app}\hook\{#HookExe}"; Parameters: "unregister"; Flags: runhidden waituntilterminated; RunOnceId: "UnregisterHooks"

[UninstallDelete]
; Clawd が作るファイルだけを名前で指定して消す（フォルダごとは消さない）
Type: files; Name: "{%USERPROFILE}\.claude_pet\state.json"
Type: files; Name: "{%USERPROFILE}\.claude_pet\state.tmp"
Type: files; Name: "{%USERPROFILE}\.claude_pet\install.log"
; フォルダは空のときだけ消す（ほかのファイルがあれば残す）
Type: dirifempty; Name: "{%USERPROFILE}\.claude_pet"
