"""Generate an editable Tableau workbook from the result CSVs."""
import argparse
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def node(parent, tag, attrs=None, text=None):
    e = ET.SubElement(parent, tag, attrs or {})
    if text is not None:
        e.text = str(text)
    return e


def build(folder, destination, absolute=False):
    folder = folder.resolve()
    directory = folder.as_posix() if absolute else folder.relative_to(destination.parent.resolve()).as_posix()
    wb = ET.Element("workbook", {"version":"18.1", "original-version":"18.1",
                                  "source-platform":"win", "xmlns:user":"http://www.tableausoftware.com/xml/user"})
    prefs = node(wb, "preferences")
    node(prefs, "preference", {"name":"ui.shelf.height", "value":"26"})
    sources = node(wb, "datasources")
    specs = [('Contract churn','contract_segments.csv','contract','churn_rate','real'), ('Tenure churn','tenure_segments.csv','tenure_band','churn_rate','real')]
    worksheets = []
    for i, (title, filename, dim, measure, typ) in enumerate(specs):
        import csv
        with (folder / filename).open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            first = next(reader, None)
        if not first:
            raise ValueError(f"No rows in {filename}")
        dsname = f"federated.analytics{i}"
        conn = f"textscan.analytics{i}"
        ds = node(sources, "datasource", {"caption":title, "inline":"true", "name":dsname, "version":"18.1"})
        connection = node(ds, "connection", {"class":"federated"})
        named = node(connection, "named-connections")
        nc = node(named, "named-connection", {"caption":title, "name":conn})
        node(nc, "connection", {"class":"textscan", "directory":directory, "filename":filename, "password":"", "server":""})
        rel = node(connection, "relation", {"connection":conn, "name":filename,
                                           "table":"["+filename.replace(".", "#")+"]", "type":"table"})
        columns = node(rel, "columns", {"character-set":"UTF-8", "header":"yes", "locale":"en_US", "separator":","})
        types = {}
        for j, field in enumerate(fields):
            value = first[field]
            try:
                int(value)
                dtype = "integer"
            except ValueError:
                try:
                    float(value)
                    dtype = "real"
                except ValueError:
                    dtype = "string"
            types[field] = dtype
            node(columns, "column", {"datatype":dtype, "name":field, "ordinal":str(j)})
        for field in fields:
            dtype = types[field]
            role = "dimension" if field == dim or dtype == "string" else "measure"
            node(ds, "column", {"datatype":dtype, "name":"["+field+"]", "role":role,
                                "type":"nominal" if role=="dimension" else "quantitative"})
        worksheets.append((title,dsname,dim,measure,typ,types[dim]))
    sheets = node(wb, "worksheets")
    for title, dsname, dim, measure, typ, dimtype in worksheets:
        ws = node(sheets, "worksheet", {"name":title})
        table = node(ws, "table")
        view = node(table, "view")
        node(node(view, "datasources"), "datasource", {"name":dsname})
        deps = node(view, "datasource-dependencies", {"datasource":dsname})
        node(deps, "column", {"datatype":dimtype, "name":"["+dim+"]", "role":"dimension", "type":"nominal"})
        node(deps, "column-instance", {"column":"["+dim+"]", "derivation":"None",
                                       "name":f"[none:{dim}:nk]", "pivot":"key", "type":"nominal"})
        node(deps, "column", {"datatype":typ, "name":"["+measure+"]", "role":"measure", "type":"quantitative"})
        node(deps, "column-instance", {"column":"["+measure+"]", "derivation":"Sum",
                                       "name":f"[sum:{measure}:qk]", "pivot":"key", "type":"quantitative"})
        node(view, "aggregation", {"value":"true"})
        node(table, "style")
        pane = node(node(table, "panes"), "pane", {"selection-relaxation-option":"selection-relaxation-allow"})
        node(node(pane, "view"), "breakdown", {"value":"auto"})
        node(pane, "mark", {"class":"Bar"})
        node(table, "rows", text=f"[{dsname}].[sum:{measure}:qk]")
        node(table, "cols", text=f"[{dsname}].[none:{dim}:nk]")
        node(ws, "simple-id", {"uuid":"{"+str(uuid.uuid4()).upper()+"}"})
    dashboards = node(wb, "dashboards")
    dash = node(dashboards, "dashboard", {"name":"Portfolio overview"})
    node(dash, "size", {"maxheight":"800", "maxwidth":"1200", "minheight":"800", "minwidth":"1200"})
    zones = node(dash, "zones")
    rootzone = node(zones, "zone", {"id":"1", "type":"layout-basic", "x":"0", "y":"0", "w":"100000", "h":"100000"})
    for i,(title,*_) in enumerate(worksheets):
        node(rootzone, "zone", {"id":str(i+2), "name":title, "x":"1000", "y":str(1000+i*(98000//len(worksheets))),
                                "w":"98000", "h":str(96000//len(worksheets))})
    windows = node(wb, "windows")
    for title in [x[0] for x in worksheets]:
        w = node(windows, "window", {"class":"worksheet", "name":title})
        node(w, "simple-id", {"uuid":"{"+str(uuid.uuid4()).upper()+"}"})
    w = node(windows, "window", {"class":"dashboard", "name":"Portfolio overview", "maximized":"true"})
    vp = node(w, "viewpoints")
    for title,*_ in worksheets:
        node(node(vp, "viewpoint", {"name":title}), "zoom", {"type":"entire-view"})
    node(w, "simple-id", {"uuid":"{"+str(uuid.uuid4()).upper()+"}"})
    node(wb, "thumbnails")
    ET.indent(wb)
    ET.ElementTree(wb).write(destination, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ROOT/"results"/"demo")
    p.add_argument("--out", type=Path, default=ROOT/"portfolio.twb")
    p.add_argument("--absolute", action="store_true", help="Use absolute CSV paths for local Tableau")
    a = p.parse_args()
    build(a.folder, a.out, a.absolute)
