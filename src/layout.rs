//! Integer layout in eighths of a design unit. No glyph IDs in the scene.
use super::*;
use anyhow::{Context, bail};
#[derive(Serialize)]
pub struct Mark {
    pub x: i32,
    pub y: i32,
    pub size: i32,
    pub ch: char,
    pub accent: bool,
    pub width: i32,
}
#[derive(Serialize, Default)]
pub struct Scene {
    pub marks: Vec<Mark>,
    pub lines: Vec<String>,
}
pub trait Metrics {
    fn advance(&self, ch: char, size: i32) -> Result<i32>;
}
impl Metrics for ttf_parser::Face<'_> {
    fn advance(&self, ch: char, size: i32) -> Result<i32> {
        ensure!(
            ch.is_ascii_graphic() || ch == ' ',
            "only printable ASCII supported: {ch:?}"
        );
        let g = self.glyph_index(ch).context("missing character")?;
        let em = i32::from(self.units_per_em());
        Ok(
            (i32::from(self.glyph_hor_advance(g).context("missing advance")?) * size * 8 + em / 2)
                / em,
        )
    }
}
struct Flow<'a> {
    app: &'a App,
    route: &'a Route,
    metrics: &'a dyn Metrics,
    scene: Scene,
    count: usize,
}
impl Flow<'_> {
    fn block(
        &mut self,
        name: &str,
        left: i32,
        top: i32,
        available: i32,
        depth: usize,
    ) -> Result<i32> {
        self.count += 1;
        ensure!(
            depth <= 12 && self.count <= 256,
            "{name}: component cycle or expansion limit"
        );
        let b = &self.app.components[name];
        let w = b.width.unwrap_or(available - 2 * b.margin);
        ensure!(
            w + 2 * b.margin <= available && w > 2 * b.padding,
            "{name}: horizontal overflow"
        );
        let x = left + b.margin + b.padding;
        let width = w - 2 * b.padding;
        let start = top + b.margin + b.padding;
        let mut y = start;
        use Kind::*;
        match b.kind {
            Stack | Row => {
                let row = matches!(b.kind, Row);
                let n = b.children.len() as i32;
                let cell = if row {
                    (width - b.gap * (n - 1)) / n
                } else {
                    width
                };
                for (i, c) in b.children.iter().enumerate() {
                    if row {
                        y = y.max(
                            start
                                + self.block(
                                    c,
                                    x + i as i32 * (cell + b.gap),
                                    start,
                                    cell,
                                    depth + 1,
                                )?,
                        );
                    } else {
                        if i > 0 {
                            y += b.gap;
                        }
                        y += self.block(c, x, y, width, depth + 1)?;
                    }
                }
            }
            Rule => {
                let h = b.height.unwrap_or(1);
                self.scene.marks.push(Mark {
                    x: x * 8,
                    y: y * 8,
                    size: h * 8,
                    width: width * 8,
                    ch: ' ',
                    accent: b.accent,
                });
                y += h;
            }
            Spacer => y += b.height.unwrap_or(12),
            _ => {
                let size = b.size.unwrap_or(match b.kind {
                    Heading => 50,
                    Logo | Footer => 16,
                    _ => 22,
                });
                let lines = match b.kind {
                    Navigation => {
                        ensure!(
                            !self.route.keys.is_empty(),
                            "navigation has no destinations"
                        );
                        self.route
                            .keys
                            .iter()
                            .map(|(k, t)| {
                                format!("[{}] {}", k.to_ascii_uppercase(), self.app.routes[t].title)
                            })
                            .collect()
                    }
                    List => b.items.clone(),
                    _ => vec![
                        b.text
                            .as_ref()
                            .unwrap()
                            .replace("{title}", &self.route.title)
                            .replace("{app}", &self.app.name),
                    ],
                };
                for (i, line) in lines.iter().enumerate() {
                    if i > 0 {
                        y += b.gap;
                    }
                    ensure!(
                        line.len() <= 2048 && !line.trim().is_empty(),
                        "{name}: empty or excessive text"
                    );
                    let mut buf = String::new();
                    let mut used = 0;
                    let space = self.metrics.advance(' ', size)?;
                    for word in line.split_ascii_whitespace() {
                        let mut len = 0;
                        for c in word.chars() {
                            len += self.metrics.advance(c, size)?;
                        }
                        if len > width * 8 {
                            bail!("{name}: word exceeds width: {word}");
                        }
                        if !buf.is_empty() && used + space + len > width * 8 {
                            self.line(b, x, y, width, size, used, &buf)?;
                            y += size * 5 / 4;
                            buf.clear();
                            used = 0;
                        }
                        if !buf.is_empty() {
                            buf.push(' ');
                            used += space;
                        }
                        buf.push_str(word);
                        used += len;
                    }
                    self.line(b, x, y, width, size, used, &buf)?;
                    y += size * 5 / 4;
                }
            }
        }
        let natural = y - start + 2 * b.padding;
        let h = b.height.unwrap_or(natural);
        ensure!(
            natural <= h && top + h + 2 * b.margin <= self.app.height - self.app.padding,
            "{name}: vertical overflow at y={top}, needs {natural} units"
        );
        Ok(h + 2 * b.margin)
    }
    #[allow(clippy::too_many_arguments)]
    fn line(
        &mut self,
        b: &Block,
        x: i32,
        y: i32,
        width: i32,
        size: i32,
        used: i32,
        line: &str,
    ) -> Result<()> {
        let free = width * 8 - used;
        let mut pos = x * 8
            + match b.align {
                Align::Left => 0,
                Align::Center => free / 2,
                Align::Right => free,
            };
        self.scene.lines.push(line.to_owned());
        for ch in line.chars() {
            if ch != ' ' {
                self.scene.marks.push(Mark {
                    x: pos,
                    y: (y + size) * 8,
                    size: size * 8,
                    ch,
                    accent: b.accent,
                    width: 0,
                });
            }
            ensure!(self.scene.marks.len() <= 600, "screen exceeds 600 marks");
            pos += self.metrics.advance(ch, size)?;
        }
        Ok(())
    }
}
pub fn resolve(app: &App, metrics: &dyn Metrics) -> Result<Map<Scene>> {
    let mut scenes = Map::new();
    let mut total = 0;
    for (name, r) in &app.routes {
        let mut f = Flow {
            app,
            route: r,
            metrics,
            scene: Scene::default(),
            count: 0,
        };
        let mut y = app.padding;
        for b in &r.blocks {
            y += f
                .block(b, app.padding, y, app.width - 2 * app.padding, 0)
                .with_context(|| format!("route {name}, block {b}"))?
                + app.gap;
        }
        ensure!(!f.scene.marks.is_empty(), "{name}: empty screen");
        total += f.scene.marks.len();
        ensure!(total <= 100_000, "application exceeds 100000 marks");
        scenes.insert(name.clone(), f.scene);
    }
    Ok(scenes)
}
