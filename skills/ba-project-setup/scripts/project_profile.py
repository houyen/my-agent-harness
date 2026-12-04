#!/usr/bin/env python3
"""Read and validate a project delivery profile and print per-skill adjustments.

  project_profile.py .ba/project.md [--skill SKILL_NAME] [--format md|json] [--lang vi|en]

Blank lines and lines beginning with # are ignored. Profile checks reflect Scrum
and Agile practice conventions. Actual contract terms take precedence.
"""
import argparse
import json
import re
import sys

ENGLISH = {
    "không đọc được {path}: {error}": "cannot read {path}: {error}",
    "dòng {n}: không đúng dạng `khoá: giá trị`": "line {n}: expected `key: value` format",
    "dòng {n}: khoá lạ '{k}'": "line {n}: unknown key '{k}'",
    "dòng {n}: khoá '{k}' bị khai hai lần": "line {n}: duplicate key '{k}'",
    "{k}: '{v}' không hợp lệ (chọn: {allowed})": "{k}: '{v}' is invalid (choose: {allowed})",
    "{k}: có giá trị lặp": "{k}: contains duplicate values",
    "sprint_length_days phải là số nguyên dương": "sprint_length_days must be a positive integer",
    "thiếu 'delivery_model'": "missing 'delivery_model'",
    "agile/hybrid nhưng chưa khai độ dài sprint (sprint_length_days)": "agile/hybrid but sprint length (sprint_length_days) is not set",
    "sprint {sprint} ngày; Scrum Guide đặt sprint tối đa một tháng, sprint dài làm mục tiêu sprint dễ hết giá trị": "sprint is {sprint} days; the Scrum Guide caps a Sprint at one month, and longer sprints risk making the Sprint Goal obsolete",
    "chưa có Definition of Done; trong Scrum, công việc không đạt DoD thì không được coi là một phần của Increment": "Definition of Done is missing; in Scrum, work that does not meet the DoD is not part of the Increment",
    "agile nhưng chỉ nghiệm thu cuối dự án; mất phản hồi sớm (nguyên tắc: giao phần mềm chạy được thường xuyên)": "agile with acceptance only at project end; early feedback is lost (principle: deliver working software frequently)",
    "giao theo sprint nhưng nghiệm thu không có tầng sprint; khách có thể chỉ thấy sản phẩm ở cột mốc cuối": "delivery is by sprint but there is no sprint acceptance tier; the customer may see the product only at the final milestone",
    "waterfall nhưng nghiệm thu theo sprint; kiểm lại mô hình hoặc cách nghiệm thu": "waterfall with sprint acceptance; review the model or acceptance approach",
    "trọn gói phạm vi cố định thường cần kiểm soát thay đổi chính thức; chỉ sắp xếp lại backlog có thể không được hợp đồng cho phép": "fixed-scope fixed-price usually requires formal change control; backlog reordering alone may not be allowed by the contract",
    "agile + trọn gói + phiếu thay đổi chính thức thường là mô hình lai; cân nhắc khai 'hybrid'": "agile + fixed price + formal change requests often indicates a hybrid model; consider declaring 'hybrid'",
    "PO là người đại diện của vendor; Scrum Guide: PO là một người chịu trách nhiệm, có thể ủy quyền công việc nhưng không ủy quyền trách nhiệm; quyết định về giá trị và thứ tự vẫn cần khách duyệt": "the PO is a vendor representative; the Scrum Guide defines one accountable PO who may delegate work but not accountability; the customer still needs to approve value and ordering decisions",
    "chưa biết loại hợp đồng; điều này quyết định nhiều cách xử lý thay đổi, đừng đoán": "contract type is unknown; it affects many change-handling decisions, so do not guess",
    "chưa khai '{k}'": "'{k}' is not set",
    "Viết yêu cầu thành các mục backlog nhỏ (FR ngắn kèm AC), chỉ làm sâu những mục sắp vào sprint; để phần còn lại ở mức thô và làm rõ dần. Vẫn giữ mã nguồn, truy vết và câu hỏi mở.": "Write requirements as small backlog items (short FRs with ACs); detail only items approaching a sprint and refine the rest gradually. Preserve source IDs, traceability, and open questions.",
    "Mô hình lai: phần thuộc phạm vi khung cố định (Must theo hợp đồng) làm yêu cầu đầy đủ, có mã và truy vết; phần còn lại làm mục backlog ngắn, làm rõ dần trước khi vào sprint. Ghi rõ mỗi mục thuộc phần nào.": "Hybrid model: fully specify and trace contract-fixed Must scope; keep the remaining work as short backlog items and refine before a sprint. Label which scope each item belongs to.",
    "Làm trọn bộ yêu cầu trước khi bàn giao sang thiết kế; kiểm nhất quán toàn bộ, dùng ma trận truy vết đầy đủ.": "Complete the requirements set before handoff to design; check the entire set and use full traceability.",
    "Đổi yêu cầu = PO sắp xếp lại backlog; chỉ lập phiếu CR khi chạm ngân sách, mục tiêu sprint đang chạy hoặc điều khoản hợp đồng. Trong sprint: không đổi điều gì gây nguy hại cho Sprint Goal; phạm vi có thể làm rõ hoặc thương lượng lại với PO.": "A requirement change means the PO reorders the backlog; create a CR only if budget, the current Sprint Goal, or contract terms are affected. During a Sprint, do not make changes that endanger the Sprint Goal; scope may be clarified or renegotiated with the PO.",
    "Thay đổi nằm trong phạm vi và ngân sách hợp đồng: xử lý bằng cách sắp xếp lại backlog với PO. Vượt phạm vi hoặc ngân sách: lập phiếu CR như bình thường.": "Changes within contract scope and budget are handled by reordering the backlog with the PO. Beyond scope or budget, prepare a CR as usual.",
    "Mọi thay đổi so với bản đã chốt đều đi qua phiếu CR và cần khách duyệt trước khi làm.": "Every change to the approved baseline requires a CR and customer approval before work begins.",
    "Nghiệm thu hai tầng. Tầng sprint: UAT trên Increment đã đạt Definition of Done, biên bản theo sprint. Tầng hợp đồng ({tiers}): UAT tổng hợp theo cột mốc hoặc cuối dự án, biên bản riêng; biên bản các sprint là đầu vào làm bằng chứng. Nói rõ với khách mỗi tầng quyết định điều gì (tầng sprint: nhận hay trả lại mục; tầng hợp đồng: thanh toán và bàn giao). Đừng để tầng hợp đồng là lần đầu khách thấy sản phẩm.": "Two-tier acceptance. Sprint tier: UAT on an Increment that meets the Definition of Done, with a record for each Sprint. Contract tier ({tiers}): run consolidated UAT at the milestone or project end, with a separate record; sprint records provide evidence. Explain what each tier decides (sprint: accept or return items; contract: payment and handoff). Do not let contract acceptance be the first time the customer sees the product.",
    "UAT chạy theo từng sprint trên Increment đã đạt Definition of Done; kịch bản sinh từ AC của các mục đã chọn cho sprint; biên bản nghiệm thu theo sprint. Sprint Review không phải cổng phát hành giá trị.": "Run UAT each Sprint on an Increment that meets the Definition of Done; generate scenarios from ACs for selected Sprint items and record acceptance each Sprint. Sprint Review is not a release gate for value.",
    "UAT theo từng bản phát hành, gom các sprint đã hoàn thành; kịch bản lấy từ AC của các mục trong bản phát hành đó.": "Run UAT for each release, grouping completed Sprints; derive scenarios from ACs for items in that release.",
    "UAT theo từng cột mốc hợp đồng; tiêu chí vào/ra gắn với mốc.": "Run UAT at each contract milestone, with entry/exit criteria tied to the milestone.",
    "UAT là bước riêng ở cuối, có tiêu chí vào/ra và biên bản nghiệm thu một lần. Lưu ý: kiểm thử chỉ ở cuối làm lỗi lộ muộn; cân nhắc UAT thử theo từng mốc.": "Run a separate UAT at the end with entry/exit criteria and one acceptance record. Note: testing only at the end reveals defects late; consider trial UAT at milestones.",
    "Trọn gói phạm vi cố định: cần yêu cầu đã chốt, dự phòng đủ rộng theo độ bất định; thay đổi qua CR. Phạm vi cố định khó chung sống với thay đổi kiểu agile.": "Fixed-scope fixed-price: requirements must be settled and contingency must reflect uncertainty; handle changes through CRs. Fixed scope is difficult to reconcile with agile change.",
    "Theo thời gian và vật liệu: ước lượng là khoảng và trần ngân sách để khách theo dõi; cần cơ chế minh bạch tiến độ và kiểm soát chi tiêu.": "Time and materials: provide a range and budget cap for customer oversight, with transparent progress and spending controls.",
    "Trọn gói cho phần Must đã chốt, theo thời gian và vật liệu (có trần) cho phần còn lại: nêu rõ ranh giới Must và phần còn lại, cách chuyển một mục từ phần này sang phần kia (qua thay đổi), và ai theo dõi trần ngân sách. Ước lượng phần Must cần yêu cầu đã chốt và dự phòng theo độ bất định; phần còn lại là khoảng và trần.": "Fixed price for settled Must scope and capped T&M for the rest: state the boundary, how items move between scopes (through change control), and who monitors the cap. Must estimates need settled requirements and uncertainty-based contingency; estimate the remainder as a range with a cap.",
    "Mô hình lai (giá theo sprint, giá mục tiêu hoặc theo kết quả): nêu rõ ai chịu rủi ro vượt giá và cách xử lý thay đổi; do kinh doanh và pháp chế chốt.": "Hybrid model (sprint pricing, target price, or outcome based): state who bears overruns and how changes are handled; business and legal owners decide.",
    "Xếp thứ tự Product Backlog: PO là người duy nhất quyết định thứ tự; BA chuẩn bị số liệu và đề xuất. Xếp lại thường xuyên khi biết thêm.": "Order the Product Backlog: the PO alone decides ordering; the BA prepares data and recommendations. Reorder as new information arrives.",
    "Mô hình lai: Must theo hợp đồng giữ cố định; xếp thứ tự trong backlog cho phần Should/Could (linh hoạt) và cho thứ tự làm các mục Must trong các sprint. MoSCoW của DSDM khớp với cách chia này (Must không quá khoảng 60% công sức, Could làm đệm).": "Hybrid model: keep contract Must scope fixed; order the flexible Should/Could backlog and sequence Must items across Sprints. DSDM MoSCoW fits this split (Must usually no more than about 60% of effort, with Could as a buffer).",
    "Xếp ưu tiên để chốt phạm vi từng giai đoạn hoặc bản phát hành; MoSCoW hữu ích để quyết cái gì cắt khi trễ.": "Prioritize to set phase or release scope; MoSCoW helps decide what to cut when late.",
    "Phát hành thường xuyên: ghi chú ngắn theo từng bản, dựa trên các mục đã đạt DoD; lỗi đã biết cập nhật mỗi bản.": "Frequent releases: write concise notes for each release based on items meeting DoD; update known issues each release.",
}


def translate(template, lang, **values):
    if lang == "en":
        template = ENGLISH[template]
    return template.format(**values)


ENUMS = {
    "delivery_model": ("waterfall", "agile", "hybrid"),
    "contract": ("fixed_price", "fixed_price_per_sprint", "fixed_price_per_story_point", "fixed_must_tm_rest", "time_and_materials",
                 "target_price", "outcome_based", "unknown"),
    "acceptance": ("end_of_project", "per_milestone", "per_sprint", "per_release"),
    "change_control": ("formal_cr", "backlog_reorder", "hybrid"),
    "product_owner": ("client", "vendor_proxy", "shared"),
    "requirements_style": ("srs", "user_stories", "both"),
}
KEYS = set(ENUMS) | {"project", "sprint_length_days", "definition_of_done"}
MULTI = {"acceptance"}   # cho phép nhiều giá trị, ngăn cách bằng dấu phẩy (ví dụ nghiệm thu hai tầng của dự án lai)
LINE = re.compile(r"^\s*([A-Za-z_][\w]*)\s*:\s*(.*?)\s*$")


def load(path, lang="vi"):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError as e:
        sys.exit(translate(translate("không đọc được {path}: {error}", lang), lang, path=path, error=e))
    prof, errors = {}, []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0] if raw.lstrip().startswith("#") else raw
        if not line.strip():
            continue
        m = LINE.match(line)
        if not m:
            errors.append(translate("dòng {n}: không đúng dạng `khoá: giá trị`", lang, n=n))
            continue
        k, v = m.group(1).lower(), m.group(2).strip().strip('"').strip("'")
        if k not in KEYS:
            errors.append(translate("dòng {n}: khoá lạ '{k}'", lang, n=n, k=k))
            continue
        if k in prof:
            errors.append(translate("dòng {n}: khoá '{k}' bị khai hai lần", lang, n=n, k=k))
            continue
        prof[k] = v
    for k, allowed in ENUMS.items():
        if k not in prof:
            continue
        vals = [v.strip() for v in prof[k].split(",")] if k in MULTI else [prof[k]]
        for v in vals:
            if v not in allowed:
                errors.append(translate("{k}: '{v}' không hợp lệ (chọn: {allowed})", lang, k=k, v=v, allowed=', '.join(allowed)))
        if k in MULTI and len(set(vals)) != len(vals):
            errors.append(translate("{k}: có giá trị lặp", lang, k=k))
    if "sprint_length_days" in prof:
        v = prof["sprint_length_days"]
        if not v.isdigit() or int(v) <= 0:
            errors.append(translate("sprint_length_days phải là số nguyên dương", lang))
    if "delivery_model" not in prof:
        errors.append(translate("thiếu 'delivery_model'", lang))
    return prof, errors


def acc_set(p):
    return {v.strip() for v in p.get("acceptance", "").split(",") if v.strip()}


def checks(p, lang="vi"):
    f = []
    add = lambda lvl, code, msg: f.append({"level": lvl, "code": code, "message": msg})
    dm, cc = p.get("delivery_model"), p.get("change_control")
    acs = acc_set(p)
    ct, po = p.get("contract"), p.get("product_owner")
    sprint = int(p["sprint_length_days"]) if p.get("sprint_length_days", "").isdigit() else None
    if dm in ("agile", "hybrid") and sprint is None:
        add("warn", "no_sprint_length", translate("agile/hybrid nhưng chưa khai độ dài sprint (sprint_length_days)", lang))
    if sprint and sprint > 31:
        add("warn", "long_sprint", translate("sprint {sprint} ngày; Scrum Guide đặt sprint tối đa một tháng, sprint dài làm mục tiêu sprint dễ hết giá trị", lang, sprint=sprint))
    if dm in ("agile", "hybrid") and not p.get("definition_of_done"):
        add("warn", "no_dod", translate("chưa có Definition of Done; trong Scrum, công việc không đạt DoD thì không được coi là một phần của Increment", lang))
    if dm == "agile" and acs == {"end_of_project"}:
        add("warn", "late_acceptance", translate("agile nhưng chỉ nghiệm thu cuối dự án; mất phản hồi sớm (nguyên tắc: giao phần mềm chạy được thường xuyên)", lang))
    if dm == "hybrid" and sprint is not None and acs and "per_sprint" not in acs:
        add("info", "hybrid_no_sprint_tier", translate("giao theo sprint nhưng nghiệm thu không có tầng sprint; khách có thể chỉ thấy sản phẩm ở cột mốc cuối", lang))
    if dm == "waterfall" and "per_sprint" in acs:
        add("warn", "inconsistent", translate("waterfall nhưng nghiệm thu theo sprint; kiểm lại mô hình hoặc cách nghiệm thu", lang))
    if ct in ("fixed_price",) and cc == "backlog_reorder":
        add("warn", "contract_vs_change", translate("trọn gói phạm vi cố định thường cần kiểm soát thay đổi chính thức; chỉ sắp xếp lại backlog có thể không được hợp đồng cho phép", lang))
    if dm == "agile" and ct == "fixed_price" and cc == "formal_cr":
        add("info", "maybe_hybrid", translate("agile + trọn gói + phiếu thay đổi chính thức thường là mô hình lai; cân nhắc khai 'hybrid'", lang))
    if po == "vendor_proxy":
        add("warn", "proxy_po", translate("PO là người đại diện của vendor; Scrum Guide: PO là một người chịu trách nhiệm, có thể ủy quyền công việc nhưng không ủy quyền trách nhiệm; quyết định về giá trị và thứ tự vẫn cần khách duyệt", lang))
    if ct == "unknown" or "contract" not in p:
        add("info", "contract_unknown", translate("chưa biết loại hợp đồng; điều này quyết định nhiều cách xử lý thay đổi, đừng đoán", lang))
    for k in ("acceptance", "change_control", "product_owner"):
        if k not in p:
            add("info", f"missing_{k}", translate("chưa khai '{k}'", lang, k=k))
    return f


def notes(p, skill, lang="vi"):
    dm, cc = p.get("delivery_model"), p.get("change_control")
    acs = acc_set(p)
    ct, st = p.get("contract"), p.get("requirements_style")
    contract_tier = acs & {"end_of_project", "per_milestone", "per_release"}
    out = {}
    out["ba-requirements"] = []
    if st == "user_stories" or (dm == "agile" and st is None):
        out["ba-requirements"].append(translate("Viết yêu cầu thành các mục backlog nhỏ (FR ngắn kèm AC), chỉ làm sâu những mục sắp vào sprint; để phần còn lại ở mức thô và làm rõ dần. Vẫn giữ mã nguồn, truy vết và câu hỏi mở.", lang))
    if dm == "hybrid" or st == "both":
        out["ba-requirements"].append(translate("Mô hình lai: phần thuộc phạm vi khung cố định (Must theo hợp đồng) làm yêu cầu đầy đủ, có mã và truy vết; phần còn lại làm mục backlog ngắn, làm rõ dần trước khi vào sprint. Ghi rõ mỗi mục thuộc phần nào.", lang))
    elif st == "srs" or dm == "waterfall":
        out["ba-requirements"].append(translate("Làm trọn bộ yêu cầu trước khi bàn giao sang thiết kế; kiểm nhất quán toàn bộ, dùng ma trận truy vết đầy đủ.", lang))
    out["ba-change-request"] = []
    if cc == "backlog_reorder":
        out["ba-change-request"].append(translate("Đổi yêu cầu = PO sắp xếp lại backlog; chỉ lập phiếu CR khi chạm ngân sách, mục tiêu sprint đang chạy hoặc điều khoản hợp đồng. Trong sprint: không đổi điều gì gây nguy hại cho Sprint Goal; phạm vi có thể làm rõ hoặc thương lượng lại với PO.", lang))
    elif cc == "hybrid":
        out["ba-change-request"].append(translate("Thay đổi nằm trong phạm vi và ngân sách hợp đồng: xử lý bằng cách sắp xếp lại backlog với PO. Vượt phạm vi hoặc ngân sách: lập phiếu CR như bình thường.", lang))
    elif cc == "formal_cr" or dm == "waterfall":
        out["ba-change-request"].append(translate("Mọi thay đổi so với bản đã chốt đều đi qua phiếu CR và cần khách duyệt trước khi làm.", lang))
    out["ba-uat"] = []
    if "per_sprint" in acs and contract_tier:
        out["ba-uat"].append(translate("Nghiệm thu hai tầng. Tầng sprint: UAT trên Increment đã đạt Definition of Done, biên bản theo sprint. Tầng hợp đồng ({tiers}): UAT tổng hợp theo cột mốc hoặc cuối dự án, biên bản riêng; biên bản các sprint là đầu vào làm bằng chứng. Nói rõ với khách mỗi tầng quyết định điều gì (tầng sprint: nhận hay trả lại mục; tầng hợp đồng: thanh toán và bàn giao). Đừng để tầng hợp đồng là lần đầu khách thấy sản phẩm.", lang, tiers=", ".join(sorted(contract_tier))))
    elif "per_sprint" in acs:
        out["ba-uat"].append(translate("UAT chạy theo từng sprint trên Increment đã đạt Definition of Done; kịch bản sinh từ AC của các mục đã chọn cho sprint; biên bản nghiệm thu theo sprint. Sprint Review không phải cổng phát hành giá trị.", lang))
    elif "per_release" in acs:
        out["ba-uat"].append(translate("UAT theo từng bản phát hành, gom các sprint đã hoàn thành; kịch bản lấy từ AC của các mục trong bản phát hành đó.", lang))
    elif "per_milestone" in acs:
        out["ba-uat"].append(translate("UAT theo từng cột mốc hợp đồng; tiêu chí vào/ra gắn với mốc.", lang))
    elif "end_of_project" in acs or dm == "waterfall":
        out["ba-uat"].append(translate("UAT là bước riêng ở cuối, có tiêu chí vào/ra và biên bản nghiệm thu một lần. Lưu ý: kiểm thử chỉ ở cuối làm lỗi lộ muộn; cân nhắc UAT thử theo từng mốc.", lang))
    out["ba-estimate-proposal"] = []
    if ct == "fixed_price":
        out["ba-estimate-proposal"].append(translate("Trọn gói phạm vi cố định: cần yêu cầu đã chốt, dự phòng đủ rộng theo độ bất định; thay đổi qua CR. Phạm vi cố định khó chung sống với thay đổi kiểu agile.", lang))
    elif ct == "time_and_materials":
        out["ba-estimate-proposal"].append(translate("Theo thời gian và vật liệu: ước lượng là khoảng và trần ngân sách để khách theo dõi; cần cơ chế minh bạch tiến độ và kiểm soát chi tiêu.", lang))
    elif ct == "fixed_must_tm_rest":
        out["ba-estimate-proposal"].append(translate("Trọn gói cho phần Must đã chốt, theo thời gian và vật liệu (có trần) cho phần còn lại: nêu rõ ranh giới Must và phần còn lại, cách chuyển một mục từ phần này sang phần kia (qua thay đổi), và ai theo dõi trần ngân sách. Ước lượng phần Must cần yêu cầu đã chốt và dự phòng theo độ bất định; phần còn lại là khoảng và trần.", lang))
    elif ct in ("fixed_price_per_sprint", "fixed_price_per_story_point", "target_price", "outcome_based"):
        out["ba-estimate-proposal"].append(translate("Mô hình lai (giá theo sprint, giá mục tiêu hoặc theo kết quả): nêu rõ ai chịu rủi ro vượt giá và cách xử lý thay đổi; do kinh doanh và pháp chế chốt.", lang))
    out["po-prioritize"] = []
    if dm == "hybrid":
        out["po-prioritize"].append(translate("Mô hình lai: Must theo hợp đồng giữ cố định; xếp thứ tự trong backlog cho phần Should/Could (linh hoạt) và cho thứ tự làm các mục Must trong các sprint. MoSCoW của DSDM khớp với cách chia này (Must không quá khoảng 60% công sức, Could làm đệm).", lang))
    elif dm == "agile":
        out["po-prioritize"].append(translate("Xếp thứ tự Product Backlog: PO là người duy nhất quyết định thứ tự; BA chuẩn bị số liệu và đề xuất. Xếp lại thường xuyên khi biết thêm.", lang))
    else:
        out["po-prioritize"].append(translate("Xếp ưu tiên để chốt phạm vi từng giai đoạn hoặc bản phát hành; MoSCoW hữu ích để quyết cái gì cắt khi trễ.", lang))
    out["ba-release-notes"] = []
    if acs & {"per_sprint", "per_release"} or dm in ("agile", "hybrid"):
        out["ba-release-notes"].append(translate("Phát hành thường xuyên: ghi chú ngắn theo từng bản, dựa trên các mục đã đạt DoD; lỗi đã biết cập nhật mỗi bản.", lang))
    return {k: v for k, v in out.items() if v and (skill is None or k == skill)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("profile")
    ap.add_argument("--skill")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--lang", choices=["vi", "en"], default="vi", help="output language (default: vi)")
    args = ap.parse_args()
    prof, errors = load(args.profile, args.lang)
    res = {"profile": prof, "errors": errors, "findings": [] if errors else checks(prof, args.lang), "adjustments": {} if errors else notes(prof, args.skill, args.lang)}
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"# {'Delivery model' if args.lang == 'en' else 'Mô hình giao hàng'}: {prof.get('project', '(unnamed)' if args.lang == 'en' else '(chưa đặt tên)')}")
        print(", ".join(f"{k}={v}" for k, v in prof.items() if k != "project") or ("(empty)" if args.lang == "en" else "(trống)"))
        for e in errors:
            print(f"[{'error' if args.lang == 'en' else 'lỗi'}] {e}")
        for x in res["findings"]:
            print(f"[{x['level']}] {x['message']}")
        for s, items in res["adjustments"].items():
            print(f"\n## {s}")
            for it in items:
                print(f"- {it}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
