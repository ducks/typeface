// Independent offline conformance reader. stdin lists trusted fixture paths and pins.
import { readFileSync as read, statSync } from "node:fs";
import { createHash, verify } from "node:crypto";
const check = (ok, code) => {
  if (!ok) throw new Error(code);
};
const hash = (b) => "sha256:" + createHash("sha256").update(b).digest("hex");
const schemas = ["manifest", "release"].map((k) =>
  JSON.parse(read("spec/hypertype/schemas/" + k + ".json")),
);
const unique = (a) => new Set(a).size === a.length;

// Only the vocabulary used by these two local schemas. No ref resolution.
function matches(rule, x) {
  if (rule.oneOf) return rule.oneOf.filter((r) => matches(r, x)).length === 1;
  if (rule.const !== undefined) return x === rule.const;
  if (rule.enum) return rule.enum.includes(x);
  if (rule.type === "string")
    return (
      typeof x === "string" &&
      x &&
      [...x].length <= rule.maxLength &&
      (!rule.pattern || new RegExp(rule.pattern).test(x))
    );
  if (rule.type === "array")
    return (
      Array.isArray(x) &&
      x.length <= rule.maxItems &&
      x.length >= rule.minItems &&
      (!rule.uniqueItems || unique(x)) &&
      x.every((v) => matches(rule.items, v))
    );
  if (rule.type === "object") {
    if (!x || typeof x !== "object" || Array.isArray(x)) return false;
    if (!rule.properties) return true;
    return (
      rule.required.every((k) => Object.hasOwn(x, k)) &&
      Object.keys(x).every(
        (k) =>
          Object.hasOwn(rule.properties, k) &&
          matches(rule.properties[k], x[k]) &&
          (!Object.hasOwn(rule.dependentRequired ?? {}, k) ||
            rule.dependentRequired[k].every((d) => Object.hasOwn(x, d))),
      )
    );
  }
  return false;
}
function parse(bytes, index) {
  check(bytes.length <= (index ? 4096 : 8388608), "size");
  let obj;
  try {
    const text = new TextDecoder("utf-8", {
      fatal: true,
      ignoreBOM: true,
    }).decode(bytes);
    let quotes = 0,
      opens = 0;
    for (const c of text) {
      if (c === '"') quotes++;
      if (c === "{" || c === "[") opens++;
    }
    check(quotes <= 600000 && opens <= 120000, "size");
    const stack = [];
    let count = 0;
    for (const token of text.matchAll(/"(?:[^"\\]|\\.)*"\s*:?|[{}[\]]/g)) {
      let t = token[0];
      if (t === "{" || t === "[") {
        check(stack.length < 32 && ++count <= 120000, "size");
        stack.push(new Set());
      } else if (t === "}" || t === "]") stack.pop();
      else if (t.endsWith(":")) {
        const key = JSON.parse(t.slice(0, -1));
        check(!stack.at(-1).has(key), "duplicate");
        stack.at(-1).add(key);
      }
    }
    obj = JSON.parse(text, (_, v) => {
      check(
        typeof v !== "number" &&
          (typeof v !== "string" || !/[\uD800-\uDFFF]/u.test(v)),
        "encoding",
      );
      return v;
    });
  } catch (e) {
    if (["duplicate", "size"].includes(e.message)) throw e;
    throw new Error("encoding");
  }
  check(obj && Object.hasOwn(obj, "spec"), "schema");
  check(obj.spec === "0.1", "version");
  if (index && Object.hasOwn(obj, "transform"))
    check(obj.transform === "ots-9.2.0", "transform");
  check(matches(schemas[index], obj), "schema");
  if (!index)
    check(!obj.name.includes("\n") && !obj.release.includes("\n"), "schema");
  return obj;
}
function table(b) {
  check(b.length >= 12 && b.readUInt32BE() === 65536, "font");
  const n = b.readUInt16BE(4),
    tables = new Map();
  let end = 12 + 16 * n;
  check(n <= 128 && end <= b.length, "font");
  for (let i = 12; i < end; i += 16) {
    const tag = b.toString("latin1", i, i + 4),
      start = b.readUInt32BE(i + 8),
      len = b.readUInt32BE(i + 12);
    check(
      !tables.has(tag) && start % 4 === 0 && start + len <= b.length,
      "font",
    );
    tables.set(tag, [start, start + len]);
  }
  for (const [lo, hi] of [...tables.values()].sort((a, b) => a[0] - b[0])) {
    check(lo >= end, "font");
    end = hi;
  }
  check(
    "head maxp cmap glyf loca hmtx hhea".split(" ").every((t) => tables.has(t)),
    "font",
  );
  const [a, z] = tables.get("head");
  check(z - a >= 54 && b.readUInt32BE(a + 12) === 0x5f0f3cf5, "font");
  return tables.has("HYPT") ? b.subarray(...tables.get("HYPT")) : null;
}
function validate(m) {
  const req = ["local", "semantics"];
  check(
    m.required.every((v) => req.includes(v)) &&
      m.features.every((v) => v === "rlig"),
    "required",
  );
  check(
    m.required.length === 2 && !m.optional.some((v) => req.includes(v)),
    "capability",
  );
  check(unique(m.variants) && m.variants.includes(m.variant), "variant");
  const routes = new Map(m.routes.map((r) => [r.id, r.sequence])),
    seq = new Set(routes.values());
  check(
    routes.size === m.routes.length && seq.size === routes.size,
    "duplicate",
  );
  check(routes.get(m.entry.route) === "@", "entry");
  check(m.features.includes("rlig") === routes.size > 1, "feature");
  for (const [id, s] of routes) {
    check(
      (id === "/" ||
        id
          .slice(1)
          .split("/")
          .every((v) => /^[a-z0-9][a-z0-9-]*$/.test(v))) &&
        (s === "@" || seq.has(s.slice(0, -1))),
      "route",
    );
  }
  for (const r of m.routes)
    for (const n of r.content)
      if (n.rows)
        check(
          n.rows.every((row) => row.length === n.rows[0].length),
          "table",
        );
  for (const d of m.destinations) {
    const t = d.target;
    check(routes.has(d.from), "destination");
    if (d.kind === "LocalRoute") {
      check(routes.has(t), "destination");
      continue;
    }
    let cap;
    if (d.kind === "HostAction") {
      check(["action:copy", "action:backspace"].includes(t), "action");
      cap = t === "action:copy" ? "clipboard" : "editing";
    } else {
      const app = d.kind === "ExternalApplication",
        prefix = app ? "ttps://" : "https://";
      const [host, ...path] = t.slice(prefix.length).split("/");
      check(
        t.startsWith(prefix) &&
          host
            .split(".")
            .every((x) => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(x)) &&
          !t.slice(prefix.length).includes("//") &&
          !path.includes(".") &&
          !t.includes("..") &&
          path.every((x) => /^[A-Za-z0-9_.~-]*$/.test(x)),
        "destination",
      );
      cap = app ? "applications" : "resources";
    }
    check(m.optional.includes(cap), "capability");
  }
  return m.optional
    .filter(
      (v) =>
        ![
          ...req,
          "color",
          "applications",
          "resources",
          "clipboard",
          "editing",
        ].includes(v),
    )
    .sort();
}
function outcome(status, diagnostic, semantics = null, warnings = []) {
  const allowed = ["inspect"];
  if (semantics) allowed.push("text", "routes", "destinations");
  if (status === "verified") allowed.push("local-map");
  return {
    status,
    diagnostic,
    semantics,
    warnings,
    allowed,
    prohibited: ["execute", "fetch", "install"],
  };
}
function test([font, release, doc, pins]) {
  try {
    for (const [path, max] of [
      [font, 67108864],
      [release, 4096],
      [doc, 8388608],
    ])
      if (path) check(statSync(path).size <= max, "size");
    const b = read(font);
    let raw = table(b),
      e,
      diag = "embedded";
    if (release) {
      e = parse(read(release), 1);
      check(e.artifact === hash(b), "artifact");
      check(doc, "missing");
      const side = read(doc);
      check(e.manifest === hash(side), "manifest");
      check(!raw || raw.equals(side), "conflict");
      check(
        !e.parent || (e.parent !== e.artifact && e.signature),
        "derivative",
      );
      raw = side;
      diag = "unsigned";
    } else check(!doc, "unbound");
    if (!raw) return outcome("visual-only", "absent");
    const m = parse(raw, 0),
      warnings = validate(m);
    if (e?.signature) {
      const msg = [
        "Hypertype/0.1",
        e.artifact,
        e.manifest,
        e.parent ?? "-",
        e.transform ?? "-",
        e.key,
        "",
      ].join("\n");
      const key = Buffer.from("302a300506032b6570032100" + e.key, "hex");
      check(
        verify(
          null,
          Buffer.from(msg),
          { format: "der", type: "spki", key },
          Buffer.from(e.signature, "hex"),
        ),
        "signature",
      );
      if (pins[m.publisher] === e.key)
        return outcome(
          "verified",
          e.parent ? "publisher-derivative" : "pinned",
          m,
          warnings,
        );
      diag = "unknown-publisher";
    }
    return outcome("unverified", diag, m, warnings);
  } catch (e) {
    return outcome(
      ["version", "required", "action", "transform"].includes(e.message)
        ? "unsupported"
        : "invalid",
      e.message,
    );
  }
}
console.log(JSON.stringify(JSON.parse(read(0)).map(test)));
