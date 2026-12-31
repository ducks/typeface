use anyhow::{Context, Result, ensure};
use clap::{Parser, Subcommand, ValueEnum};
use serde_json::{Value, json};
use std::{
    fs,
    io::{Read, Write},
    path::{Path, PathBuf},
    process::{Command, Stdio},
};
use typeface::{App, Theme, layout};
mod typeset;

#[derive(Parser)]
#[command(version, about)]
struct Cli {
    #[command(subcommand)]
    cmd: Cmd,
    #[arg(long, global = true)]
    viewport: Option<String>,
    #[arg(long, global = true)]
    strict: bool,
    #[arg(long, global = true)]
    diagnostics_json: bool,
}
#[derive(Clone, Copy, ValueEnum)]
enum Format {
    Svg,
}
#[derive(Subcommand)]
enum Cmd {
    /// Create an editable Hello Glyph project
    Init {
        directory: PathBuf,
        #[arg(long)]
        typeset: bool,
    },
    /// Emit the bounded navigation tree as JSON
    Graph,
    /// Compare two builds in a private cache
    Bench {
        #[arg(long)]
        theme: Option<String>,
    },
    /// Watch a Typeset project until interrupted
    Dev {
        #[arg(long)]
        theme: Option<String>,
    },
    /// Validate the graph, assets and layout
    Check,
    /// Compile, shape and package an application
    Build {
        #[arg(long)]
        theme: Option<String>,
    },
    /// Read a standalone application font
    Inspect {
        font: PathBuf,
        #[arg(long)]
        json: bool,
    },
    /// Generate the entry specimen
    Preview {
        #[arg(long)]
        theme: Option<String>,
    },
    /// Generate route SVG and text pairs
    Export {
        #[arg(long, conflicts_with = "all")]
        route: Option<String>,
        #[arg(long)]
        all: bool,
        #[arg(long, value_enum, default_value = "svg")]
        format: Format,
        #[arg(long)]
        theme: Option<String>,
    },
}
fn read(p: &Path, limit: u64) -> Result<Vec<u8>> {
    ensure!(p.is_file(), "expected regular file {}", p.display());
    let mut data = vec![];
    fs::File::open(p)?.take(limit + 1).read_to_end(&mut data)?;
    ensure!(
        data.len() as u64 <= limit,
        "{} exceeds size limit",
        p.display()
    );
    Ok(data)
}
fn inspect(data: &[u8]) -> Result<Value> {
    let f = ttf_parser::Face::parse(data, 0)?;
    let meta = f
        .raw_face()
        .table(ttf_parser::Tag::from_bytes(b"TFAC"))
        .context("missing Typeface metadata")?;
    ensure!(meta.len() < 8 << 20, "metadata too large");
    let mut m: Value = serde_json::from_slice(meta)?;
    ensure!(m.is_object(), "bad metadata");
    m["glyph_count"] = json!(f.number_of_glyphs());
    m["file_bytes"] = json!(data.len());
    m["lookup_count"] = json!(f.tables().gsub.map_or(0, |g| g.lookups.len()));
    m["color"] = json!(f.tables().colr.is_some());
    Ok(m)
}
fn verify(data: &[u8], states: &[typeface::State]) -> Result<Value> {
    let m = inspect(data)?;
    let f = rustybuzz::Face::from_slice(data, 0).context("rustybuzz rejected font")?;
    for (i, s) in states.iter().enumerate() {
        let mut b = rustybuzz::UnicodeBuffer::new();
        b.push_str(&s.sequence);
        b.guess_segment_properties();
        let result = rustybuzz::shape(&f, &[], b);
        let info = result.glyph_infos();
        ensure!(
            info.len() == 1
                && info[0].glyph_id == i as u32 + 1
                && result.glyph_positions()[0].x_advance
                    == m["width"].as_i64().context("width")? as i32 * 8,
            "unexpected shape for {}",
            s.sequence
        );
    }
    Ok(m)
}
fn publish(stage: &Path, filename: &str) -> Result<()> {
    let temp = tempfile::tempdir()?;
    let root = temp.path();
    fs::create_dir_all(root.join("hypertype_core"))?;
    fs::create_dir_all(root.join("spec/hypertype/schemas"))?;
    macro_rules! embed {
        ($($file:literal),*)=>{$(fs::write(root.join($file),include_bytes!(concat!("../",$file)))?;)*}
    }
    embed!(
        "hypertype_core/__init__.py",
        "hypertype_core/reader.py",
        "spec/hypertype/schemas/manifest.json",
        "spec/hypertype/schemas/release.json"
    );
    let status = Command::new("python3")
        .args([
            "-I",
            "-B",
            "-c",
            concat!(
                "import sys; sys.path.insert(0,sys.argv[1]);\n",
                include_str!("../tools/publish.py")
            ),
        ])
        .arg(root)
        .arg(stage)
        .arg(filename)
        .status()?;
    ensure!(status.success(), "publication failed");
    Ok(())
}
fn main() -> Result<()> {
    let cli = Cli::parse();
    let machine = cli.diagnostics_json;
    if let Err(e) = run(cli) {
        if machine {
            let msg = format!("{e:#}");
            if serde_json::from_str::<Value>(&msg).is_ok() {
                eprintln!("{msg}")
            } else {
                eprintln!(
                    "{}",
                    json!({"code":"TYP001","severity":"error","message":msg})
                )
            }
            std::process::exit(1)
        }
        return Err(e);
    }
    Ok(())
}
fn run(cli: Cli) -> Result<()> {
    let cmd = cli.cmd;

    match cmd {
        Cmd::Init { directory, typeset } => {
            fs::create_dir(&directory)?;
            fs::write(
                directory.join("typeface.toml"),
                if typeset {
                    include_str!("../library/starter.toml")
                } else {
                    include_str!("../examples/hello-glyph/typeface.toml")
                },
            )?;
            return Ok(());
        }
        Cmd::Inspect { font, json } => {
            let m = inspect(&read(&font, 64 << 20)?)?;
            if json {
                println!("{}", serde_json::to_string_pretty(&m)?);
            } else {
                for (k, v) in m.as_object().unwrap() {
                    println!("{:18} {v}", k.escape_default());
                }
            }
            return Ok(());
        }
        _ => {}
    }
    ensure!(
        !Path::new("typeface.toml").is_symlink(),
        "refusing manifest symlink"
    );
    let source = read(Path::new("typeface.toml"), 512 << 10)?;
    let raw = std::str::from_utf8(&source)?;
    if raw.lines().any(|l| {
        l.split_once('=')
            .is_some_and(|(k, _)| k.trim() == "typeset")
    }) {
        return typeset::run(Cli { cmd, ..cli });
    }
    ensure!(cli.viewport.is_none(), "named viewports require Typeset");
    let app: App = toml::from_str(raw)?;
    let states = app.graph()?;
    if matches!(cmd, Cmd::Graph) {
        println!("{}", serde_json::to_string_pretty(&states)?);
        return Ok(());
    }
    ensure!(
        !matches!(cmd, Cmd::Dev { .. } | Cmd::Bench { .. }),
        "dev and bench require a Typeset project"
    );
    let bytes = if let Some(path) = &app.font {
        let p = Path::new(path).canonicalize()?;
        ensure!(
            p.starts_with(std::env::current_dir()?),
            "font outside project"
        );
        read(&p, 8 << 20)?
    } else {
        include_bytes!("../assets/DejaVuSans.ttf").to_vec()
    };
    let face = ttf_parser::Face::parse(&bytes, 0)?;
    ensure!(
        face.tables().glyf.is_some() && !face.is_variable(),
        "expected static TrueType outlines"
    );
    let scenes = layout::resolve(&app, &face)?;
    if matches!(cmd, Cmd::Check) {
        println!("{} reachable screens, layout OK", states.len());
        return Ok(());
    }
    let (build, theme, selection) = match cmd {
        Cmd::Build { theme } => (true, theme, vec![app.entry.clone()]),
        Cmd::Preview { theme } => (false, theme, vec![app.entry.clone()]),
        Cmd::Export {
            theme, route, all, ..
        } => (
            false,
            theme,
            if all {
                scenes.keys().cloned().collect()
            } else {
                vec![route.unwrap_or(app.entry.clone())]
            },
        ),
        _ => unreachable!(),
    };
    ensure!(
        selection.iter().all(|r| scenes.contains_key(r)),
        "unknown export route"
    );
    ensure!(!Path::new("dist").is_symlink(), "refusing symlinked dist");
    let stage = tempfile::tempdir()?;
    let theme = match theme.as_deref() {
        None => app.theme,
        Some("dark") => Theme::Dark,
        Some("light") => Theme::Light,
        _ => anyhow::bail!("unknown legacy theme"),
    };
    let docs: std::collections::BTreeMap<_,_>=scenes.iter().map(|(k,v)| (k,json!({"title":app.routes[k].title,"content":v.lines.iter().filter(|l|!l.is_empty()).map(|l|json!({"role":"paragraph","text":l})).collect::<Vec<_>>()}))).collect();
    let meta = json!({
        "id":app.slug,"publisher":app.publisher.as_deref().unwrap_or("local"),"semantics":docs,
        "application":app.name, "family":app.family, "version":app.version,
        "compiler":env!("CARGO_PKG_VERSION"),
        "route_count":states.len(), "state_count":states.len(),
        "features":if states.len()>1 {vec!["rlig"]} else {vec![]},
        "constraints":"Single LTR shaping run, lowercase keys, host controls deletion and color",
        "theme":theme, "width":app.width, "height":app.height,
        "states":states
    });
    let input = json!({"stage":stage.path(),"meta":meta,"scenes":scenes,"selection":selection,"build":build});
    let modules = tempfile::tempdir()?;
    fs::write(
        modules.path().join("hyperemit.py"),
        include_bytes!("../tools/hyperemit.py"),
    )?;
    fs::write(
        modules.path().join("fontwriter.py"),
        include_bytes!("../tools/fontwriter.py"),
    )?;
    fs::write(
        modules.path().join("backend.py"),
        include_bytes!("../tools/backend.py"),
    )?;
    let mut child = Command::new("python3")
        .args([
            "-I",
            "-B",
            "-c",
            "import sys; sys.path.insert(0,sys.argv[1]); import backend",
        ])
        .arg(modules.path())
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .context("backend needs Python 3 and FontTools")?;
    let mut stdin = child.stdin.take().unwrap();
    serde_json::to_writer(&mut stdin, &input)?;
    stdin.write_all(b"\n")?;
    stdin.write_all(&bytes)?;
    drop(stdin);
    let out = child.wait_with_output()?;
    ensure!(out.status.success(), "backend failed");
    if build {
        let report = verify(&out.stdout, &states)?;
        let path = format!("{}.ttf", app.slug);
        fs::write(stage.path().join(&path), &out.stdout)?;
        for (file, obj) in [
            ("routes.json", json!(states)),
            ("manifest.json", meta),
            ("build-report.json", report.clone()),
        ] {
            fs::write(stage.path().join(file), serde_json::to_vec_pretty(&obj)?)?;
        }
        publish(stage.path(), &path)?;
        println!(
            "dist/{path} · {} states · {} bytes",
            states.len(),
            report["file_bytes"]
        );
    } else {
        publish(stage.path(), "")?;
        println!("Exported {} screen(s) in dist/", selection.len());
    }
    Ok(())
}
