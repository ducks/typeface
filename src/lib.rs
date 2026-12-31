//! Typeface Core application model and deterministic navigation.
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};
pub mod layout;
pub type Map<T> = BTreeMap<String, T>;
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct App {
    pub name: String,
    pub version: String,
    pub family: String,
    pub slug: String,
    pub publisher: Option<String>,
    pub entry: String,
    pub theme: Theme,
    pub width: i32,
    pub height: i32,
    pub padding: i32,
    pub gap: i32,
    pub font: Option<String>,
    pub routes: Map<Route>,
    pub components: Map<Block>,
}
#[derive(Deserialize, Serialize, Clone, Copy, clap::ValueEnum)]
#[serde(rename_all = "lowercase")]
pub enum Theme {
    Dark,
    Light,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Route {
    pub title: String,
    #[serde(default)]
    pub blocks: Vec<String>,
    #[serde(default)]
    pub keys: Map<String>,
}
#[derive(Deserialize, Clone, Copy)]
#[serde(rename_all = "lowercase")]
pub enum Kind {
    Heading,
    Text,
    Rule,
    Spacer,
    Stack,
    Row,
    Navigation,
    List,
    Logo,
    Footer,
}
#[derive(Default, Clone, Copy, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Align {
    #[default]
    Left,
    Center,
    Right,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Block {
    pub kind: Kind,
    pub text: Option<String>,
    pub size: Option<i32>,
    pub width: Option<i32>,
    pub height: Option<i32>,
    #[serde(default)]
    pub margin: i32,
    #[serde(default)]
    pub padding: i32,
    #[serde(default)]
    pub gap: i32,
    #[serde(default)]
    pub align: Align,
    #[serde(default)]
    pub accent: bool,
    #[serde(default)]
    pub children: Vec<String>,
    #[serde(default)]
    pub items: Vec<String>,
}
#[derive(Serialize, Deserialize)]
pub struct State {
    pub route: String,
    pub sequence: String,
    pub keys: Map<String>,
}
fn id(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 48
        && s.bytes()
            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'-')
}
impl App {
    pub fn graph(&self) -> Result<Vec<State>> {
        ensure!(
            id(&self.slug)
                && !self.slug.starts_with('-')
                && self
                    .publisher
                    .as_ref()
                    .is_none_or(|s| id(s) && !s.starts_with('-'))
                && !self.version.trim().is_empty()
                && !self.name.trim().is_empty()
                && self.name.len() <= 100
                && !self.name.chars().any(char::is_control)
                && !self.version.chars().any(char::is_control)
                && self.version.len() <= 32,
            "invalid slug, name or version"
        );
        ensure!(
            self.family.len() <= 40
                && self.family.starts_with(|c: char| c.is_ascii_alphabetic())
                && self
                    .family
                    .bytes()
                    .all(|c| c.is_ascii_alphanumeric() || c == b' ')
                && !["bitstream", "vera", "arev"]
                    .iter()
                    .any(|w| self.family.to_lowercase().contains(w)),
            "invalid or reserved font family"
        );
        ensure!(
            (1..=512).contains(&self.routes.len()) && self.components.len() <= 1024,
            "expected 1..512 routes and at most 1024 components"
        );
        ensure!(
            (128..=1800).contains(&self.width)
                && (128..=1800).contains(&self.height)
                && (0..=300).contains(&self.padding)
                && (0..=300).contains(&self.gap),
            "invalid viewport"
        );
        for (name, b) in &self.components {
            ensure!(
                id(name)
                    && [b.margin, b.padding, b.gap]
                        .iter()
                        .all(|x| (0..=1800).contains(x))
                    && [b.width, b.height]
                        .into_iter()
                        .flatten()
                        .all(|x| (1..=1800).contains(&x))
                    && (8..=128).contains(&b.size.unwrap_or(16)),
                "{name}: invalid component dimensions or name"
            );
            ensure!(
                matches!(b.kind, Kind::Row | Kind::Stack) == !b.children.is_empty()
                    && b.children.len() <= 64
                    && b.children.iter().all(|n| self.components.contains_key(n)),
                "{name}: invalid children"
            );
            ensure!(
                matches!(b.kind, Kind::List) == !b.items.is_empty() && b.items.len() <= 64,
                "{name}: invalid list"
            );
            ensure!(
                matches!(
                    b.kind,
                    Kind::Heading | Kind::Text | Kind::Logo | Kind::Footer
                ) == b.text.is_some(),
                "{name}: invalid text parameter"
            );
        }
        // Validate even disconnected component definitions without recursive DFS.
        let mut resolved = std::collections::BTreeSet::new();
        for _ in 0..=12 {
            let next: Vec<_> = self
                .components
                .iter()
                .filter(|(name, b)| {
                    !resolved.contains(*name) && b.children.iter().all(|n| resolved.contains(n))
                })
                .map(|(name, _)| name.clone())
                .collect();
            if next.is_empty() {
                break;
            }
            resolved.extend(next);
        }
        ensure!(
            resolved.len() == self.components.len(),
            "component cycle or nesting exceeds 12"
        );
        for (name, r) in &self.routes {
            ensure!(
                id(name)
                    && !r.blocks.is_empty()
                    && r.blocks.iter().all(|n| self.components.contains_key(n)),
                "{name}: invalid route or component reference"
            );
        }
        route_graph(&self.entry, &self.routes)
    }
}

/// Shared bounded route lowering for both source formats.
pub fn route_graph(entry: &str, routes: &Map<Route>) -> Result<Vec<State>> {
    ensure!(
        (1..=1024).contains(&routes.len()),
        "expected 1..1024 routes"
    );
    let mut todo = VecDeque::from([(entry.to_owned(), "@".to_string())]);
    let mut seen = std::collections::BTreeSet::new();
    let mut states = vec![];
    while let Some((name, sequence)) = todo.pop_front() {
        ensure!(
            seen.insert(name.clone()),
            "{name}: cycle or multiple incoming paths"
        );
        ensure!(sequence.len() <= 9, "{name}: exceeds eight transitions");
        let r = routes
            .get(&name)
            .ok_or_else(|| anyhow::anyhow!("unknown route {name}"))?;
        ensure!(
            name.len() <= 120
                && name.split('/').all(id)
                && !r.title.trim().is_empty()
                && r.title.len() <= 128,
            "{name}: invalid title, route or component reference"
        );
        for (key, target) in &r.keys {
            ensure!(
                key.len() == 1
                    && key
                        .bytes()
                        .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit()),
                "{name}: ambiguous or invalid key {key}"
            );
            todo.push_back((target.clone(), format!("{sequence}{key}")));
        }
        states.push(State {
            route: name,
            sequence,
            keys: r.keys.clone(),
        });
    }
    ensure!(
        seen.len() == routes.len(),
        "unreachable route {}",
        routes.keys().find(|k| !seen.contains(*k)).unwrap()
    );
    Ok(states)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn demo() -> App {
        toml::from_str(include_str!("../examples/hello-glyph/typeface.toml")).unwrap()
    }
    #[test]
    fn paths() {
        assert_eq!(
            demo()
                .graph()
                .unwrap()
                .iter()
                .map(|s| s.sequence.as_str())
                .collect::<Vec<_>>(),
            ["@", "@a", "@p", "@p1", "@p2"]
        );
    }
    #[test]
    fn reject_bad_edges() {
        for (key, to) in [
            ("x", "home"),
            ("x", "about"),
            ("x", "missing"),
            ("ab", "about"),
        ] {
            let mut a = demo();
            a.routes
                .get_mut("home")
                .unwrap()
                .keys
                .insert(key.into(), to.into());
            assert!(a.graph().is_err());
        }
    }
    #[test]
    fn disconnected() {
        let mut a = demo();
        a.routes.get_mut("home").unwrap().keys.clear();
        assert!(a.graph().is_err());
    }
}
