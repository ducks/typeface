//! Trusted compiler modules are packaged with the CLI. Project code is never imported.
use super::*;
use anyhow::bail;
use sha2::{Digest, Sha256};
use std::io::{BufRead, BufReader};
use std::time::{Duration, Instant};
use walkdir::WalkDir;

fn bundle(path: &Path) -> Result<()> {
    macro_rules! embed {
        ($($file:literal),*) => {
            $(fs::write(
                path.join(Path::new($file).file_name().unwrap()),
                include_bytes!(concat!("../",$file))
            )?;)*
        }
    }
    embed!(
        "tools/fontwriter.py",
        "tools/hyperemit.py",
        "tools/typeset/driver.py",
        "tools/typeset/project.py",
        "tools/typeset/components.py",
        "tools/typeset/layout.py",
        "tools/typeset/emit.py",
        "library/gpd/components.toml",
        "library/gpd/dark.toml",
        "library/gpd/light.toml",
        "library/gpd/soft-serve-dark.svg",
        "library/gpd/soft-serve-light.svg",
        "assets/DejaVuSans.ttf",
        "assets/DejaVuSans-Bold.ttf",
        "assets/DejaVuSansMono.ttf"
    );
    Ok(())
}
fn fingerprint() -> Result<Vec<u8>> {
    let mut hash = Sha256::new();
    let mut total = 0;
    for (index, entry) in WalkDir::new(".")
        .sort_by_file_name()
        .into_iter()
        .filter_entry(|e| {
            e.depth() == 0
                || (!e.file_name().to_string_lossy().starts_with('.')
                    && e.file_name() != "dist"
                    && e.file_name() != "target")
        })
        .enumerate()
    {
        ensure!(index < 4096, "watch entry limit");
        let e = entry?;
        if e.file_type().is_file() {
            total += e.metadata()?.len();
            ensure!(total < 128 << 20, "watch input limit");
            hash.update(e.path().as_os_str().as_encoded_bytes());
            hash.update(Sha256::digest(read(e.path(), 16 << 20)?));
        }
    }
    Ok(hash.finalize().to_vec())
}
pub(super) fn run(cli: Cli) -> Result<()> {
    let bundle_dir = tempfile::tempdir()?;
    bundle(bundle_dir.path())?;
    let watch = matches!(cli.cmd, Cmd::Dev { .. });
    let mut previous = vec![];
    loop {
        let current = if watch {
            match fingerprint() {
                Ok(key) => key,
                Err(e) => {
                    eprintln!("watch: {e}");
                    std::thread::sleep(Duration::from_secs(1));
                    continue;
                }
            }
        } else {
            vec![1]
        };
        if previous != current {
            previous = current;
            if matches!(cli.cmd, Cmd::Bench { .. }) {
                compile(&cli, bundle_dir.path())?;
            }
            if let Err(err) = compile(&cli, bundle_dir.path()) {
                if !watch {
                    return Err(err);
                }
                eprintln!("{err:#}");
            }
        }
        if !watch {
            return Ok(());
        }
        std::thread::sleep(Duration::from_millis(450));
    }
}
fn compile(cli: &Cli, dir: &Path) -> Result<()> {
    let timer = Instant::now();
    let (mode, theme, route) = match &cli.cmd {
        Cmd::Build { theme } => ("build", theme, None),
        Cmd::Preview { theme } => ("preview", theme, None),
        Cmd::Export {
            theme, route, all, ..
        } => (
            "export",
            theme,
            if *all { Some("*") } else { route.as_deref() },
        ),
        Cmd::Check => ("check", &None, None),
        Cmd::Graph => ("graph", &None, None),
        Cmd::Bench { theme } => ("bench", theme, None),
        Cmd::Dev { theme } => ("dev", theme, None),
        _ => unreachable!(),
    };
    let options = json!({
        "mode":mode,"theme":theme,"route":route,"viewport":cli.viewport,
        "strict":cli.strict,"machine":cli.diagnostics_json,"version":env!("CARGO_PKG_VERSION")
    });
    let stage = tempfile::tempdir()?;
    let mut child = Command::new("python3")
        .args([
            "-I",
            "-B",
            "-c",
            "import sys; sys.path.insert(0,sys.argv[1]); import driver; driver.main()",
        ])
        .arg(dir)
        .arg(stage.path())
        .arg(options.to_string())
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let mut stdout = BufReader::new(child.stdout.take().unwrap());
    let mut line = String::new();
    stdout.read_line(&mut line)?;
    if line.is_empty() {
        child.wait()?;
        bail!("Typeset backend failed to start")
    }
    let request: Value = serde_json::from_str(&line)?;
    if request.get("error").is_some() {
        child.wait()?;
        bail!("{}", request["error"].as_str().unwrap_or_default())
    }
    let graph = typeface::route_graph(
        request["entry"].as_str().context("missing entry")?,
        &serde_json::from_value(request["routes"].clone())?,
    );
    let states = match graph {
        Ok(states) => states,
        Err(err) => {
            drop(child.stdin.take());
            child.wait()?;
            if cli.diagnostics_json {
                bail!(
                    "{}",
                    json!({"code":"ROU001","file":"typeface.toml","severity":"error","message":err.to_string()})
                )
            }
            bail!("ROU001 typeface.toml [pages]: {err}")
        }
    };
    let mut pipe = child.stdin.take().unwrap();
    serde_json::to_writer(&mut pipe, &states)?;
    drop(pipe);
    line.clear();
    stdout.read_line(&mut line)?;
    let status = child.wait()?;
    if !status.success() {
        ensure!(
            !line.is_empty(),
            "backend stopped ({status}). Check CPU and memory limits"
        );
        bail!("{}", line.trim())
    }
    if mode == "graph" {
        println!("{}", serde_json::to_string_pretty(&states)?);
        return Ok(());
    }
    let mut report: Value = serde_json::from_str(&line)?;
    if mode == "check" {
        println!("{} routes checked", states.len());
        return Ok(());
    }
    if let Some(file) = report["font"].as_str() {
        let data = read(&stage.path().join(file), 64 << 20)?;
        let verified = verify(&data, &states)?;
        for key in ["glyph_count", "lookup_count", "file_bytes"] {
            report[key] = verified[key].clone();
        }
    }
    report["total_ms"] = json!(timer.elapsed().as_millis());
    if mode == "bench" {
        println!("{report}");
        return Ok(());
    }
    if report["font"].is_string() {
        fs::write(
            stage.path().join("build-report.json"),
            serde_json::to_vec_pretty(&report)?,
        )?;
    }
    publish(stage.path(), report["font"].as_str().unwrap_or(""))?;
    println!("{}", report);
    Ok(())
}
