"""Small, dependency-free XLSX report with text-safe cells and review notes."""
from collections import Counter
from io import BytesIO
import re
from xml.etree.ElementTree import Element, SubElement, tostring
from zipfile import ZipFile, ZIP_DEFLATED

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def workbook(config, observed, sources, rows):
    counts = Counter(row["initial"] for row in rows)
    summary = [
        ["AWS ownership review", config["aws"]["account_id"]],
        ["Observed UTC", observed.isoformat()],
        ["Regions", ", ".join(config["aws"]["regions"])],
        ["Owner tag key", config["ownership"]["tag_key"]],
        ["Resources observed", len(rows)],
        *[[name.title(), counts[name]] for name in ("compliant", "missing", "unknown", "unsupported")],
        ["Completed checks", sum(s["status"] == "complete" for s in sources.values())],
        ["Total checks", len(sources)],
        ["Mode", "Report only"],
    ]
    resources = [["Type", "Resource ID", "Name", "Region", "Owner", "Tag status",
                  "Resource state", "Created through", "Related resource", "Comments / next step"]]
    for row in sorted(rows, key=lambda r: (r["region"], r["kind"], r["id"])):
        resources.append([row["kind"], row["id"], row.get("name", ""), row["region"],
                          row.get("owner") or "", row["initial"],
                          row["state"] if config["report"]["include_running_resources"] else "Not included",
                          row["method"], row.get("related", ""),
                          row["reason"] or ("Owner value present; confirm current responsibility."
                                            if row["initial"] == "compliant" else "Review owner.")])
    coverage = [["Resource / region check", "Status", "Resources observed", "Comments"]]
    coverage.extend([name, value["status"], value.get("count"), value.get("reason", "")]
                    for name, value in sorted(sources.items()))
    guide = [
        ["Term", "How to interpret it"],
        ["Compliant", "The configured owner tag has a nonblank value; current responsibility needs confirmation."],
        ["Missing", "Tags were readable and the owner value is absent or blank."],
        ["Unknown", "Tag access or support could not be established; do not assume the owner is missing."],
        ["Unsupported", "This resource or its native scanner manager has no independent supported tagging path. Review its parent or managing team."],
        ["Created through", "Creation evidence, not proof of the current owner. Inferred launch association is explicitly labelled."],
        ["Partial", "Coverage or attribution checks were incomplete. Totals describe observed resources only."],
        ["Comments", "Use the resource comments to route work. Update IaC owners in the deployment code."],
        ["Security", "All resource values are written as text. The workbook contains no macros, formulas or external links."],
    ]
    sheets = [("Summary", summary, [34, 100]), ("All resources", resources, [24, 65, 32, 18, 38, 18, 24, 35, 45, 100]),
              ("Coverage", coverage, [70, 20, 24, 100]), ("Read me", guide, [28, 110])]
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        types = Element("Types", xmlns="http://schemas.openxmlformats.org/package/2006/content-types")
        for ext, kind in [("rels", "application/vnd.openxmlformats-package.relationships+xml"), ("xml", "application/xml")]:
            SubElement(types, "Default", Extension=ext, ContentType=kind)
        for part, kind in [("/xl/workbook.xml", "sheet.main"), ("/xl/styles.xml", "styles")]:
            SubElement(types, "Override", PartName=part,
                       ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml." + kind + "+xml")
        book = Element("workbook", xmlns=NS, **{"xmlns:r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"})
        tabs = SubElement(book, "sheets")
        rels = Element("Relationships", xmlns="http://schemas.openxmlformats.org/package/2006/relationships")
        relation = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
        for index, (name, data, widths) in enumerate(sheets, 1):
            SubElement(tabs, "sheet", name=name, sheetId=str(index), **{"r:id": f"rId{index}"})
            SubElement(rels, "Relationship", Id=f"rId{index}", Type=relation+"worksheet", Target=f"worksheets/sheet{index}.xml")
            SubElement(types, "Override", PartName=f"/xl/worksheets/sheet{index}.xml",
                       ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml")
            sheet = Element("worksheet", xmlns=NS)
            views = SubElement(sheet, "sheetViews")
            view = SubElement(views, "sheetView", workbookViewId="0", showGridLines="0")
            SubElement(view, "pane", ySplit="1", topLeftCell="A2", activePane="bottomLeft", state="frozen")
            columns = SubElement(sheet, "cols")
            for col, width in enumerate(widths, 1):
                SubElement(columns, "col", min=str(col), max=str(col), width=str(width), customWidth="1")
            body = SubElement(sheet, "sheetData")
            for number, values in enumerate(data, 1):
                row = SubElement(body, "row", r=str(number), ht="30" if number == 1 else "48", customHeight="1")
                for col, value in enumerate(values, 1):
                    letter = chr(64+col)
                    cell = SubElement(row, "c", r=f"{letter}{number}", t="inlineStr", s="1" if number == 1 else "2" if number % 2 == 0 else "0")
                    text = SubElement(SubElement(cell, "is"), "t", **{"xml:space": "preserve"})
                    text.text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", "", str(value if value is not None else ""))[:32767]
            if index in (2, 3):
                SubElement(sheet, "autoFilter", ref=f"A1:{chr(64+len(widths))}{len(data)}")
            archive.writestr(f"xl/worksheets/sheet{index}.xml", tostring(sheet, encoding="utf-8", xml_declaration=True))
        SubElement(rels, "Relationship", Id="styles", Type=relation+"styles", Target="styles.xml")
        archive.writestr("xl/workbook.xml", tostring(book, encoding="utf-8", xml_declaration=True))
        archive.writestr("xl/_rels/workbook.xml.rels", tostring(rels, encoding="utf-8", xml_declaration=True))
        archive.writestr("[Content_Types].xml", tostring(types, encoding="utf-8", xml_declaration=True))
        archive.writestr("_rels/.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="'+relation+'officeDocument" Target="xl/workbook.xml"/></Relationships>')
        archive.writestr("xl/styles.xml", '''<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/><color rgb="FF243746"/></font><font><b/><sz val="12"/><name val="Calibri"/><color rgb="FFFFFFFF"/></font></fonts><fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF183B56"/><bgColor indexed="64"/></patternFill></fill><fill><patternFill patternType="solid"><fgColor rgb="FFF0F5FA"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="3" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>''')
    return output.getvalue()
