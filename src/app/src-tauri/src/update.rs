// Update now: the engine downloaded the newer version from GitHub's release and checked it against the SHA-256 GitHub
// lists for it (newer.py), then says LIPA_UPDATE {"file", "version"}. This installs it and starts lipa desk again:
//   Mac      the .app from the .dmg is copied next to this one, then swapped in (this one is kept until the new one is in place)
//   Windows  its installer runs silently (/UPDATE /S /R): it replaces the app and starts it again
//   Linux    the AppImage is swapped for the new one
// Anything that goes wrong leaves lipa desk as it was; the engine is told (update-failed) and the page offers the download.
// Your settings, reminders and speech models are in ~/.lipa-speech, not in the app: they stay.
use std::path::{Path, PathBuf};
use std::process::Command;

use tauri::{AppHandle, Manager};

use crate::Engine;

pub fn install(app: &AppHandle, order: &str) {
    let file = serde_json::from_str::<serde_json::Value>(order).ok()
        .and_then(|v| v["file"].as_str().map(PathBuf::from));
    let app = app.clone();
    std::thread::spawn(move || {
        let done = match file {
            Some(file) if cfg!(debug_assertions) => Err(format!("a development build doesn't update itself ({})", file.display())),
            Some(file) => swap(&file),
            None => Err("no file".into()),
        };
        match done {
            Ok(start) => restart(&app, start),
            Err(why) => {
                eprintln!("update: couldn't install it: {why}");
                if let Some(child) = app.state::<Engine>().child.lock().unwrap().as_mut() {
                    let _ = child.write(b"update-failed\n");
                }
            }
        }
    });
}

// The engine stops first (it would hold the port the new one wants), then this app; the new one starts a moment later
fn restart(app: &AppHandle, mut start: Command) {
    if let Some(child) = app.state::<Engine>().child.lock().unwrap().take() {
        let _ = child.kill();
    }
    match start.spawn() {
        Ok(_) => app.exit(0),
        Err(e) => eprintln!("update: installed, but couldn't start it again: {e}"),
    }
}

fn run(program: &str, args: &[&std::ffi::OsStr]) -> Result<(), String> {
    let out = Command::new(program).args(args).output().map_err(|e| format!("{program}: {e}"))?;
    if out.status.success() { Ok(()) } else { Err(format!("{program}: {}", String::from_utf8_lossy(&out.stderr).trim())) }
}

// After 2 seconds, so this app and its engine are gone. In a process group of its own: when this app quits, the system
// ends what is left in the app's group (macOS's launchd does), and this one must live on to start the new version
#[cfg(unix)]
fn later(open: &str, path: &Path) -> Command {
    use std::os::unix::process::CommandExt;
    let mut c = Command::new("/bin/sh");
    c.args(["-c", &format!("sleep 2; {open} \"$0\"")]).arg(path).process_group(0);
    c
}

#[cfg(target_os = "macos")]
fn swap(file: &Path) -> Result<Command, String> {
    use std::ffi::OsStr;
    let exe = std::env::current_exe().map_err(|e| e.to_string())?;
    let bundle = exe.ancestors().nth(3).filter(|b| b.extension() == Some(OsStr::new("app")))
        .ok_or("this app isn't in a .app")?.to_path_buf();
    let folder = bundle.parent().ok_or("no folder")?;
    let mount = std::env::temp_dir().join(format!("lipa-desk-update-{}", std::process::id()));
    std::fs::create_dir_all(&mount).map_err(|e| e.to_string())?;
    run("hdiutil", &[OsStr::new("attach"), OsStr::new("-nobrowse"), OsStr::new("-readonly"), OsStr::new("-noautoopen"),
                     OsStr::new("-mountpoint"), mount.as_os_str(), file.as_os_str()])?;
    let new = folder.join(".lipa-desk-new.app");
    let copied = (|| {
        let from = std::fs::read_dir(&mount).map_err(|e| e.to_string())?.flatten().map(|e| e.path())
            .find(|p| p.extension() == Some(OsStr::new("app"))).ok_or("no app in the download")?;
        let _ = std::fs::remove_dir_all(&new);
        run("ditto", &[from.as_os_str(), new.as_os_str()])  // Keeps its links and permissions
    })();
    let _ = run("hdiutil", &[OsStr::new("detach"), mount.as_os_str(), OsStr::new("-force")]);
    let _ = std::fs::remove_dir(&mount);
    copied?;
    let old = folder.join(".lipa-desk-old.app");
    let _ = std::fs::remove_dir_all(&old);
    std::fs::rename(&bundle, &old).map_err(|e| format!("can't replace {}: {e}", bundle.display()))?;
    if let Err(e) = std::fs::rename(&new, &bundle) {
        let _ = std::fs::rename(&old, &bundle);  // Put this one back
        return Err(format!("can't put the new one in place: {e}"));
    }
    let _ = std::fs::remove_dir_all(&old);  // This running copy: its files stay open until it quits
    let _ = std::fs::remove_file(file);
    Ok(later("open", &bundle))
}

#[cfg(windows)]
fn swap(file: &Path) -> Result<Command, String> {
    let mut c = Command::new(file);
    c.args(["/UPDATE", "/S", "/R"]);  // Silently, then starts the new version itself
    Ok(c)
}

#[cfg(target_os = "linux")]
fn swap(file: &Path) -> Result<Command, String> {
    use std::os::unix::fs::PermissionsExt;
    let target = PathBuf::from(std::env::var_os("APPIMAGE").ok_or("not an AppImage")?);
    let new = target.with_file_name(".lipa-desk-new.AppImage");
    std::fs::copy(file, &new).map_err(|e| e.to_string())?;
    std::fs::set_permissions(&new, std::fs::Permissions::from_mode(0o755)).map_err(|e| e.to_string())?;
    std::fs::rename(&new, &target).map_err(|e| { let _ = std::fs::remove_file(&new); format!("can't replace {}: {e}", target.display()) })?;
    let _ = std::fs::remove_file(file);
    Ok(later("exec", &target))
}
