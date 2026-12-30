#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
mod ai;
mod codex;
mod grouping;
use serde_json::{json, Value as V};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeMap,
    fs,
    os::windows::process::CommandExt,
    path::{Path, PathBuf},
    process::Command,
};
static PROGRESS: std::sync::Mutex<Option<V>> = std::sync::Mutex::new(None);
#[tauri::command]
fn progress() -> Option<V> {
    PROGRESS.lock().ok()?.clone()
}
fn base() -> PathBuf {
    let exe = std::env::current_exe().unwrap_or_default();
    let dir = exe.parent().unwrap_or(Path::new("."));
    if !dir.join("runtime").is_dir() && dir.join("workspace.txt").is_file() {
        if let Ok(path) = fs::read_to_string(dir.join("workspace.txt")) {
            let p = PathBuf::from(path.trim());
            if p.is_absolute() {
                return p;
            }
        }
    }
    if dir.join("tools").is_dir() || dir.join("runtime").is_dir() {
        return dir.to_owned();
    }
    if cfg!(debug_assertions) {
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
    } else {
        dir.to_owned()
    }
}
fn runtime(relative: &str, system: &str) -> PathBuf {
    let path = base().join("runtime").join(relative);
    if path.is_file() {
        path
    } else {
        PathBuf::from(system)
    }
}
fn read(p: &Path) -> V {
    fs::read(p)
        .ok()
        .and_then(|v| serde_json::from_slice(&v).ok())
        .unwrap_or_default()
}
fn hash(p: &Path) -> Option<String> {
    let mut f = fs::File::open(p).ok()?;
    let mut h = Sha256::new();
    use std::io::Read;
    let mut b = [0; 65536];
    loop {
        let n = f.read(&mut b).ok()?;
        if n == 0 {
            break;
        }
        h.update(&b[..n]);
    }
    Some(h.finalize().iter().map(|b| format!("{b:02x}")).collect())
}
fn registry() -> BTreeMap<String, (PathBuf, String)> {
    let mut out = BTreeMap::new();
    let catalog = read(&base().join("catalog.json"));
    if let Some(entries) = catalog.as_object() {
        for (n, v) in entries {
            out.insert(
                n.clone(),
                (
                    base().join(v.as_str().unwrap_or("")),
                    "extended".to_string(),
                ),
            );
        }
    }
    for e in fs::read_dir(base().join("tools"))
        .into_iter()
        .flatten()
        .flatten()
    {
        let n = e.file_name().to_string_lossy().to_string();
        if out.contains_key(&n) || !e.path().is_dir() || n.starts_with('.') {
            continue;
        }
        let adapter = match n.as_str() {
            "gitleaks" | "opengrep" | "trivy" | "osv-scanner" => n.clone(),
            _ => "json-v1".into(),
        };
        let p = e.path().join(format!("{n}.exe"));
        out.insert(n, (p, adapter));
    }
    out
}
#[tauri::command]
fn inventory() -> V {
    let trust = read(&base().join("trust.json"));
    V::Array(registry().into_iter().map(|(n,(p,a))|json!({"name":n,"adapter":a,"state":if !p.is_file(){"Missing"}else if trust[&n].is_string(){"Registered"}else{"Needs approval"}})).collect())
}
fn tool(n: &str, p: &Path, a: &str, repo: &Path, trusted: bool, generated: bool) -> Result<V, String> {
    let root = base();
    let trust = read(&root.join("trust.json"));
    if a == "extended" {
        if p.is_file() && (trust[n].as_str().is_none() || hash(p).as_deref() != trust[n].as_str()) {
            return Err("Needs approval".into());
        }
        let mut child = Command::new(root.join("tools/bandit/Scripts/python.exe"))
            .creation_flags(0x08000000)
            .current_dir(&root)
            .args(["-I", "src/adapters.py", n])
            .arg(repo)
            .arg(if trusted { "trusted" } else { "static" })
            .arg(p)
            .args(if generated {vec!["--generated"]} else {vec![]})
            .stdout(std::process::Stdio::piped())
            .stderr(std::process::Stdio::piped())
            .spawn()
            .map_err(|e| e.to_string())?;
        let stderr=child.stderr.take().ok_or("Missing progress stream")?;
        let monitor=std::thread::spawn(move || {
            use std::io::BufRead;
            for line in std::io::BufReader::new(stderr).lines().map_while(Result::ok) {
                if let Some(raw)=line.strip_prefix("SF:") {
                    if let Ok(v)=serde_json::from_str::<V>(raw){
                        if let Ok(mut state)=PROGRESS.lock(){if let Some(s)=state.as_mut(){s["input"]=v;}}
                    }
                }
            }
        });
        let result=child.wait_with_output();
        let _=monitor.join();
        let o=result
            .map_err(|e| e.to_string())?;
        let v: V = serde_json::from_slice(&o.stdout).map_err(|_| "Adapter error")?;
        if let Some(msg) = v["status"].as_str() {
            return Err(msg.into());
        }
        return normalize("json-v1", &v);
    }
    if !p.is_file() {
        return Err("Missing executable".into());
    }
    let expected = trust[n].as_str().ok_or("Needs approval")?;
    if hash(p).as_deref() != Some(expected) {
        return Err("Changed binary • review required".into());
    }
    let mut c = Command::new(p);
    if root.join("cache").is_dir() {
        if n == "trivy" {
            c.env("TRIVY_CACHE_DIR", root.join("cache/trivy"));
        }
        if n == "osv-scanner" {
            c.env("LOCALAPPDATA", root.join("cache"));
        }
    }
    c.current_dir(&root).creation_flags(0x08000000);
    match a {
        "gitleaks" => c.args([
            "dir",
            "--no-banner",
            "--redact",
            "--report-format",
            "json",
            "--report-path",
            "-",
            "--exit-code",
            "0",
        ]),
        "opengrep" => c.args(["scan", "--config", "rules/local.yml", "--json"]),
        "osv-scanner" => c.args([
            "scan",
            "source",
            "--offline",
            "--offline-vulnerabilities",
            "--format",
            "json",
            "-r",
        ]),
        "trivy" => c.args([
            "fs",
            "--offline-scan",
            "--skip-db-update",
            "--skip-java-db-update",
            "--scanners",
            "vuln,secret",
            "--format",
            "json",
        ]),
        _ => c.arg("--json"),
    };
    let o = c.arg(repo).output().map_err(|e| e.to_string())?;
    if a == "osv-scanner"
        && o.status.code() == Some(128)
        && String::from_utf8_lossy(&o.stderr).contains("No package sources found")
    {
        return Err("Not applicable".into());
    }
    if a=="osv-scanner" && !o.status.success(){
        let error=String::from_utf8_lossy(&o.stderr);
        if let Some((_,suffix))=error.split_once("could not load db for "){
            let eco=suffix.split_whitespace().next().unwrap_or("required");
            return Err(format!("Offline database unavailable • {}",eco.chars().take(32).collect::<String>()));
        }
    }
    if !o.status.success() && !(a == "osv-scanner" && o.status.code() == Some(1)) {
        return Err(format!(
            "Failed ({}) • check tool or offline database",
            o.status
        ));
    }
    let v: V = serde_json::from_slice(&o.stdout).map_err(|_| "Invalid JSON")?;
    if a == "json-v1" && v.is_object() {
        return project_result(&v);
    }
    let mut items = normalize(a, &v)?;
    if a=="trivy" {
        let mut tags=vec![];
        for r in v["Results"].as_array().into_iter().flatten(){
            for k in ["Secrets","Vulnerabilities"] {
                for x in r[k].as_array().into_iter().flatten(){tags.push((k,x["Severity"].clone()));}
            }
        }
        for (item,(kind,severity)) in items.as_array_mut().unwrap().iter_mut().zip(tags){
            item["kind"]=json!(kind);
            item["severity"]=severity;
        }
    }
    grouping::canonicalize(a, &v, &mut items);
    Ok(items)
}
fn project_result(v:&V)->Result<V,String>{
    let items=normalize("json-v1",&v["items"])?;
    let score=&v["projectScore"];
    if score.is_null(){return Ok(items)}
    let points=score["value"].as_f64().ok_or("Invalid project score")?;
    let max=score["max"].as_f64().ok_or("Invalid project maximum")?;
    if max<=0. || points<0. || points>max || score["higherIsBetter"]!=true {
        return Err("Incompatible project score".into())
    }
    Ok(json!({"items":items,"score":{"value":points,"max":max}}))
}
#[test]
fn native_scores_only(){
    assert!(project_result(&json!({"items":[],"projectScore":{"value":80,"max":100,"higherIsBetter":true}})).is_ok());
    assert!(project_result(&json!({"items":[],"projectScore":{"value":101,"max":100,"higherIsBetter":true}})).is_err());
    assert!(project_result(&json!({"items":[],"severity":9})).unwrap().is_array());
}
fn rows(v: &V) -> Result<&Vec<V>, String> {
    v.as_array().ok_or("Unexpected schema".into())
}
fn normalize(a: &str, v: &V) -> Result<V, String> {
    let mut findings = vec![];
    let mut add = |id: &V, file: &V, line: &V| {
        findings.push(json!({"id":id.as_str(),"file":file.as_str(),"line":line.as_u64()}))
    };
    match a {
        "gitleaks" => {
            for x in rows(v)? {
                add(&x["RuleID"], &x["File"], &x["StartLine"])
            }
        }
        "opengrep" => {
            if !rows(&v["errors"])?.is_empty() {
                return Err("Partial scan • parser errors".into());
            }
            for x in rows(&v["results"])? {
                add(&x["check_id"], &x["path"], &x["start"]["line"])
            }
        }
        "trivy" => {
            if !v["SchemaVersion"].is_number() {
                return Err("Invalid Trivy schema".into());
            }
            for r in v["Results"].as_array().into_iter().flatten() {
                for x in r["Secrets"].as_array().into_iter().flatten() {
                    add(&x["RuleID"], &r["Target"], &x["StartLine"])
                }
                for x in r["Vulnerabilities"].as_array().into_iter().flatten() {
                    add(
                        &x["VulnerabilityID"],
                        &json!(format!(
                            "{} • {}@{}",
                            r["Target"], x["PkgName"], x["InstalledVersion"]
                        )),
                        &V::Null,
                    )
                }
            }
        }
        "osv-scanner" => {
            for r in rows(&v["results"])? {
                for p in rows(&r["packages"])? {
                    for x in rows(&p["vulnerabilities"])? {
                        add(
                            &x["id"],
                            &json!(format!(
                                "{} • {}@{}",
                                r["source"]["path"], p["package"]["name"], p["package"]["version"]
                            )),
                            &V::Null,
                        )
                    }
                }
            }
        }
        _ => {
            for x in rows(v)? {
                add(&x["id"], &x["file"], &x["line"])
            }
        }
    }
    if findings
        .iter()
        .any(|x| x["id"].is_null() || x["file"].is_null())
    {
        return Err("Invalid finding".into());
    }
    if a=="json-v1" {
        for (i,x) in findings.iter_mut().zip(rows(v)?){
            if let Some(level @ (1|2))=x["lintLevel"].as_u64(){i["lintLevel"]=json!(level);}
        }
    }
    Ok(V::Array(findings))
}
fn review(path: String, trusted: bool, generated: bool) -> Result<V, String> {
    let trusted = trusted
        && !path.starts_with("https://")
        && !path.starts_with(r"\\")
        && !Path::new(&path)
            .canonicalize()
            .map(|p| {
                p.to_string_lossy()
                    .to_lowercase()
                    .contains(r"\secureforge\work\checkout-")
            })
            .unwrap_or(true);
    let repo = if let Some(url) = path.strip_prefix("https://github.com/") {
        let part: Vec<_> = url.trim_end_matches('/').split('/').collect();
        if part.len() != 2
            || part.iter().any(|s| {
                s.is_empty()
                    || s.starts_with('.')
                    || !s
                        .chars()
                        .all(|c| c.is_ascii_alphanumeric() || "-_.".contains(c))
            })
        {
            return Err("Use https://github.com/owner/repository".into());
        }
        let tmp = base().join("work").join(format!(
            "checkout-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let result = Command::new(runtime(
            "git/cmd/git.exe",
            r"C:\Program Files\Git\cmd\git.exe",
        ))
        .creation_flags(0x08000000)
        .env("GIT_TERMINAL_PROMPT", "0")
        .env("GIT_CONFIG_NOSYSTEM", "1")
        .env("GIT_CONFIG_GLOBAL", "NUL")
        .args([
            "-c",
            "core.hooksPath=NUL",
            "-c",
            "credential.helper=",
            "clone",
            "--depth=1",
            "--",
            &path,
        ])
        .arg(&tmp)
        .output()
        .map_err(|e| e.to_string())?;
        if !result.status.success() {
            return Err(
                "Could not fetch public GitHub repo. For private projects choose a local folder."
                    .into(),
            );
        }
        tmp
    } else {
        PathBuf::from(&path)
    };
    if repo
        .canonicalize()
        .ok()
        .is_some_and(|p| base().canonicalize().is_ok_and(|b| b.starts_with(p)))
    {
        return Err("Choose a project folder outside the app root".into());
    }
    if !repo.is_absolute() || !repo.is_dir() {
        return Err("Choose an existing absolute folder".into());
    }
    let plan = Command::new(base().join("tools/bandit/Scripts/python.exe"))
        .creation_flags(0x08000000).current_dir(base())
        .args(["-I","src/adapters.py","plan"]).arg(&repo)
        .arg(if generated {"--generated"} else {"--source"})
        .output().ok().filter(|o|o.status.success())
        .and_then(|o|serde_json::from_slice::<V>(&o.stdout).ok()).unwrap_or(V::Null);
    let mut results = vec![];
    let queue = registry();
    let total = queue.len();
    if total == 0 {
        return Err("No scanner catalog found. Check the SecureForge workspace.".into());
    }
    for (index, (n, (p, a))) in queue.into_iter().enumerate() {
        if a=="extended" && plan["skip"].as_array().is_some_and(|list|list.iter().any(|x|x==&n)){
            results.push(json!({"name":n,"status":"Not applicable","items":[]}));
            continue;
        }
        let message = format!("Checking {} • {} of {}", n, index + 1, total);
        if let Ok(mut state) = PROGRESS.lock() {
            *state = Some(json!({"message":message,"stack":plan["stack"],"active":n,"root":repo,"completed":results.iter().map(|x: &V|json!({"name":x["name"],"status":x["status"],"count":x["items"].as_array().map(Vec::len),"score":x["score"]})).collect::<Vec<_>>()}));
        }
        eprintln!("{message}");
        results.push(match tool(&n, &p, &a, &repo, trusted, generated) {
            Ok(items) if items.is_object()=>json!({"name":n,"status":"Completed","items":items["items"],"score":items["score"]}),
            Ok(items) => json!({"name":n,"status":"Completed","items":items}),
            Err(err) => json!({"name":n,"status":err,"items":[]}),
        });
    }
    let location = if path.starts_with("https://") {
        path.clone()
    } else {
        repo.display().to_string()
    };
    let grouped = grouping::group(&repo, &results);
    let stamp = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap()
        .as_nanos()
        .to_string();
    let report = json!({"stack":plan["stack"],"stamp":stamp,"grouped":grouped,"repository":location,"scans":results,"trusted":trusted,"includeGenerated":generated,"reconnaissance":"Not tested"});
    let dir = base().join("reports");
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    fs::write(dir.join(format!("{stamp}.json")), report.to_string()).map_err(|e| e.to_string())?;
    Ok(report)
}
#[tauri::command]
async fn scan(path: String, trusted: bool, generated: Option<bool>) -> Result<V, String> {
    if let Ok(mut state) = PROGRESS.lock() {
        *state = None;
    }
    tauri::async_runtime::spawn_blocking(move || review(path, trusted, generated.unwrap_or(false)))
        .await
        .map_err(|e| e.to_string())?
}
#[tauri::command]
async fn pick() -> String {
    let o=Command::new(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe").creation_flags(0x08000000).args(["-NoProfile","-STA","-Command","Add-Type -AssemblyName System.Windows.Forms; [Console]::OutputEncoding=[Text.Encoding]::UTF8;$f=New-Object Windows.Forms.FolderBrowserDialog;if($f.ShowDialog() -eq 'OK'){$f.SelectedPath}"]).output();
    o.map(|r| String::from_utf8_lossy(&r.stdout).trim().to_owned())
        .unwrap_or_default()
}
#[tauri::command]
async fn export_pdf(stamp: String, brand: String) -> Result<String, String> {
    if !(15..=22).contains(&stamp.len()) || !stamp.bytes().all(|x| x.is_ascii_digit()) {
        return Err("Invalid report ID".into());
    }
    tauri::async_runtime::spawn_blocking(move || {
        let o = Command::new(runtime(
            "node/node.exe",
            r"C:\Program Files\nodejs\node.exe",
        ))
        .creation_flags(0x08000000)
        .current_dir(base())
        .arg("src/pdf.cjs")
        .arg(stamp)
        .arg(brand.chars().take(70).collect::<String>())
        .output()
        .map_err(|e| e.to_string())?;
        if o.status.success() {
            Ok(String::from_utf8_lossy(&o.stdout).trim().to_string())
        } else {
            Err("PDF export failed. Use Print instead.".to_string())
        }
    })
    .await
    .map_err(|e| e.to_string())?
}
#[tauri::command]
fn history() -> V {
    let mut paths: Vec<_> = fs::read_dir(base().join("reports"))
        .into_iter()
        .flatten()
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.extension().is_some_and(|x| x == "json"))
        .collect();
    paths.sort();
    V::Array(
        paths
            .iter()
            .rev()
            .take(25)
            .map(|p| json!({"time":p.file_stem().unwrap().to_string_lossy(),"data":read(p)}))
            .collect(),
    )
}
#[tauri::command]
fn smoke_result(app: tauri::AppHandle, ok: bool) {
    if std::env::args().nth(1).as_deref() == Some("--smoke-ui") {
        println!("Native UI smoke: {ok}");
        app.exit(if ok { 0 } else { 1 });
    }
}
fn select_webview() {
    if tauri::webview_version().is_ok() || std::env::var_os("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER").is_some() {
        return;
    }
    let Some(programs) = std::env::var_os("ProgramFiles(x86)") else { return };
    let folder = std::path::PathBuf::from(programs).join(r"Microsoft\EdgeWebView\Application");
    let Ok(entries) = fs::read_dir(folder) else { return };
    let mut versions = Vec::new();
    for e in entries.flatten() {
        let Ok(numbers) = e.file_name().to_string_lossy().split('.').map(str::parse::<u32>).collect::<Result<Vec<_>,_>>() else { continue };
        if numbers.len() == 4 && e.path().join("msedgewebview2.exe").is_file() {
            versions.push((numbers,e.path()));
        }
    }
    versions.sort();
    for (_,path) in versions.into_iter().rev() {
        std::env::set_var("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER", path);
        if tauri::webview_version().is_ok() { return; }
    }
    std::env::remove_var("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER");
}
fn main() {
    if matches!(std::env::args().nth(1).as_deref(), None | Some("--check-webview") | Some("--smoke-ui")) {
        select_webview();
    }
    if std::env::args().nth(1).as_deref() == Some("--check-webview") {
        std::process::exit(if tauri::webview_version().is_ok() { 0 } else { 1 });
    }
    let smoke = std::env::args().nth(1).as_deref() == Some("--smoke-ui");
    if let Some(path) = std::env::args().nth(1).filter(|_| !smoke) {
        if path == "--mcp" || path == "--mcp-codex" {
            ai::bridge(path == "--mcp-codex");
            return;
        }
        let demo = path == "--test-local-fixtures";
        let chosen = if demo {
            base().join("fixtures").display().to_string()
        } else {
            path
        };
        match review(chosen, demo, false) {
            Ok(v) => println!("{v}"),
            Err(e) => {
                eprintln!("{e}");
                std::process::exit(1)
            }
        }
        return;
    }
    let mut context = tauri::generate_context!();
    if smoke {
        context.config_mut().app.windows[0].visible = false;
    }
    tauri::Builder::default()
        .on_page_load(move |window,event|{
            if smoke && matches!(event.event(),tauri::webview::PageLoadEvent::Finished){
                let _=window.eval(r#"(async()=>{
                    const invoke=window.__TAURI__.core.invoke;
                    try{
                      document.getElementById('tools').click();
                      const entries=await invoke('inventory');
                      document.getElementById('home').click();
                      document.getElementById('remote').click();
                      if(!document.getElementById('localonly').hidden)throw Error();
                      document.getElementById('local').click();
                      document.getElementById('past').click();
                      for(let i=0;i<50&&!document.querySelector('#pastlist button');i++)await new Promise(r=>setTimeout(r,100));
                      document.querySelector('#pastlist button').click();
                      await invoke('smoke_result',{ok:entries.length>=20&&!!document.getElementById('print')});
                    }catch{await invoke('smoke_result',{ok:false})}
                })()"#);
            }
        })
        .invoke_handler(tauri::generate_handler![
            inventory, scan, pick, history, progress, smoke_result, export_pdf, ai::share_report, ai::ai_state
        ])
        .run(context)
        .expect("Desktop error");
}
#[test]
fn redact() {
    let v = normalize(
        "gitleaks",
        &json!([{"File":"a","RuleID":"test","Secret":"hidden"}]),
    )
    .unwrap();
    assert!(!v.to_string().contains("hidden"));
    assert!(normalize("json-v1", &json!([{}])).is_err());
}
#[test]
fn adapter_contracts() {
    let og = json!({"errors":[],"results":[{"check_id":"debug","path":"a.py","start":{"line":4}}]});
    assert_eq!(normalize("opengrep", &og).unwrap()[0]["line"], 4);
    assert!(normalize("opengrep", &json!({"errors":[{}],"results":[]})).is_err());
    let t = json!({"SchemaVersion":2,"Results":[{"Target":"example","Secrets":[{"RuleID":"test","Match":"private"}]}]});
    assert!(!normalize("trivy", &t)
        .unwrap()
        .to_string()
        .contains("private"));
    let o = json!({"results":[{"source":{"path":"requirements.txt"},"packages":[{"package":{"name":"demo","version":"1"},"vulnerabilities":[{"id":"sample"}]}]}]});
    assert_eq!(normalize("osv-scanner", &o).unwrap()[0]["id"], "sample");
}

#[test]
#[ignore]
fn trusted_fixture() {
    let v = review(base().join("fixtures").to_str().unwrap().into(), true, false).unwrap();
    for r in v["scans"].as_array().unwrap() {
        println!("{} {}", r["name"], r["status"])
    }
    let entries = v["scans"].as_array().unwrap();
    assert!(entries.len() >= 20);
    for check in entries {
        assert_eq!(
            check["status"], "Completed",
            "Incomplete check: {}",
            check["name"]
        );
    }
    for n in ["opengrep", "checkov", "zap"] {
        assert!(
            entries
                .iter()
                .any(|r| r["name"] == n && r["items"].as_array().is_some_and(|a| !a.is_empty())),
            "Expected synthetic findings for {n}"
        );
    }
    assert_eq!(v["trusted"], true);
}


