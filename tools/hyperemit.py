"""Lower either authoring model to the independent Hypertype document model."""

import json

from fontTools.ttLib import newTable


def attach(font, m):
    states = m["states"]
    entry = states[0]["route"]

    def path(key):
        return "/" if key == entry else "/" + key

    routes = []
    destinations = []
    optional = {"color"}
    variant = m["theme"] + "-" + m.get("viewport", "desktop")
    for s in states:
        key = s["route"]
        doc = m["semantics"][key]
        routes.append(
            dict(
                id=path(key),
                title=doc["title"],
                sequence=s["sequence"],
                content=doc["content"],
            )
        )
        for target in s["keys"].values():
            destinations.append(
                {
                    "from": path(key),
                    "kind": "LocalRoute",
                    "target": path(target),
                    "name": m["semantics"][target]["title"],
                }
            )
    for d in m.get("destinations", []):
        kind = d["kind"]
        t = d["target"]
        if kind == "LocalRoute":
            continue
        optional.add(
            {
                "ExternalApplication": "applications",
                "ExternalResource": "resources",
                "HostAction": "clipboard" if t == "action:copy" else "editing",
            }[kind]
        )
        destinations.append(
            {
                "from": path(d["from"]),
                "kind": kind,
                "target": t,
                "name": d.get("name", t),
            }
        )
    doc = dict(
        spec="0.1",
        application=m["id"],
        name=m["application"],
        publisher=m["publisher"],
        release=m["version"],
        language="en",
        variant=variant,
        variants=[variant],
        features=m["features"],
        required=["local", "semantics"],
        optional=sorted(optional),
        routes=routes,
        destinations=destinations,
        entry=dict(route="/", sequence="@"),
    )
    font["HYPT"] = newTable("HYPT")
    font["HYPT"].data = json.dumps(
        doc, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode()
