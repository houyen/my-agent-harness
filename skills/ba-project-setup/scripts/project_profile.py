#!/usr/bin/env python3
"""Đọc và kiểm tệp khai báo mô hình giao hàng của dự án (.ba/project.md), rồi in điều chỉnh cho từng skill. Chỉ đọc, chỉ thư viện chuẩn.

  project_profile.py .ba/project.md [--skill TÊN] [--format md|json]

Tệp gồm các dòng `khoá: giá trị` (bỏ dòng trống và dòng bắt đầu bằng #):
  project, delivery_model (waterfall|agile|hybrid), contract, acceptance, change_control, product_owner,
  requirements_style, sprint_length_days, definition_of_done.
Các kiểm tra chéo bên dưới là QUY ƯỚC thực hành dựa trên Scrum Guide 2020 và Agile Manifesto (xem
docs/skill-sources-verification.md), không phải luật; điều khoản hợp đồng thật luôn thắng.
"""
import argparse
import json
import re
import sys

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


def load(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError as e:
        sys.exit(f"không đọc được {path}: {e}")
    prof, errors = {}, []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0] if raw.lstrip().startswith("#") else raw
        if not line.strip():
            continue
        m = LINE.match(line)
        if not m:
            errors.append(f"dòng {n}: không đúng dạng `khoá: giá trị`")
            continue
        k, v = m.group(1).lower(), m.group(2).strip().strip('"').strip("'")
        if k not in KEYS:
            errors.append(f"dòng {n}: khoá lạ '{k}'")
            continue
        if k in prof:
            errors.append(f"dòng {n}: khoá '{k}' bị khai hai lần")
            continue
        prof[k] = v
    for k, allowed in ENUMS.items():
        if k not in prof:
            continue
        vals = [v.strip() for v in prof[k].split(",")] if k in MULTI else [prof[k]]
        for v in vals:
            if v not in allowed:
                errors.append(f"{k}: '{v}' không hợp lệ (chọn: {', '.join(allowed)})")
        if k in MULTI and len(set(vals)) != len(vals):
            errors.append(f"{k}: có giá trị lặp")
    if "sprint_length_days" in prof:
        v = prof["sprint_length_days"]
        if not v.isdigit() or int(v) <= 0:
            errors.append("sprint_length_days phải là số nguyên dương")
    if "delivery_model" not in prof:
        errors.append("thiếu 'delivery_model'")
    return prof, errors


def acc_set(p):
    return {v.strip() for v in p.get("acceptance", "").split(",") if v.strip()}


def checks(p):
    f = []
    add = lambda lvl, code, msg: f.append({"level": lvl, "code": code, "message": msg})
    dm, cc = p.get("delivery_model"), p.get("change_control")
    acs = acc_set(p)
    ct, po = p.get("contract"), p.get("product_owner")
    sprint = int(p["sprint_length_days"]) if p.get("sprint_length_days", "").isdigit() else None
    if dm in ("agile", "hybrid") and sprint is None:
        add("warn", "no_sprint_length", "agile/hybrid nhưng chưa khai độ dài sprint (sprint_length_days)")
    if sprint and sprint > 31:
        add("warn", "long_sprint", f"sprint {sprint} ngày; Scrum Guide đặt sprint tối đa một tháng, sprint dài làm mục tiêu sprint dễ hết giá trị")
    if dm in ("agile", "hybrid") and not p.get("definition_of_done"):
        add("warn", "no_dod", "chưa có Definition of Done; trong Scrum, công việc không đạt DoD thì không được coi là một phần của Increment")
    if dm == "agile" and acs == {"end_of_project"}:
        add("warn", "late_acceptance", "agile nhưng chỉ nghiệm thu cuối dự án; mất phản hồi sớm (nguyên tắc: giao phần mềm chạy được thường xuyên)")
    if dm == "hybrid" and sprint is not None and acs and "per_sprint" not in acs:
        add("info", "hybrid_no_sprint_tier", "giao theo sprint nhưng nghiệm thu không có tầng sprint; khách có thể chỉ thấy sản phẩm ở cột mốc cuối")
    if dm == "waterfall" and "per_sprint" in acs:
        add("warn", "inconsistent", "waterfall nhưng nghiệm thu theo sprint; kiểm lại mô hình hoặc cách nghiệm thu")
    if ct in ("fixed_price",) and cc == "backlog_reorder":
        add("warn", "contract_vs_change", "trọn gói phạm vi cố định thường cần kiểm soát thay đổi chính thức; chỉ sắp xếp lại backlog có thể không được hợp đồng cho phép")
    if dm == "agile" and ct == "fixed_price" and cc == "formal_cr":
        add("info", "maybe_hybrid", "agile + trọn gói + phiếu thay đổi chính thức thường là mô hình lai; cân nhắc khai 'hybrid'")
    if po == "vendor_proxy":
        add("warn", "proxy_po", "PO là người đại diện của vendor; Scrum Guide: PO là một người chịu trách nhiệm, có thể ủy quyền công việc nhưng không ủy quyền trách nhiệm; quyết định về giá trị và thứ tự vẫn cần khách duyệt")
    if ct == "unknown" or "contract" not in p:
        add("info", "contract_unknown", "chưa biết loại hợp đồng; điều này quyết định nhiều cách xử lý thay đổi, đừng đoán")
    for k in ("acceptance", "change_control", "product_owner"):
        if k not in p:
            add("info", f"missing_{k}", f"chưa khai '{k}'")
    return f


def notes(p, skill):
    dm, cc = p.get("delivery_model"), p.get("change_control")
    acs = acc_set(p)
    ct, st = p.get("contract"), p.get("requirements_style")
    contract_tier = acs & {"end_of_project", "per_milestone", "per_release"}
    out = {}
    out["ba-requirements"] = []
    if st == "user_stories" or (dm == "agile" and st is None):
        out["ba-requirements"].append("Viết yêu cầu thành các mục backlog nhỏ (FR ngắn kèm AC), chỉ làm sâu những mục sắp vào sprint; để phần còn lại ở mức thô và làm rõ dần. Vẫn giữ mã nguồn, truy vết và câu hỏi mở.")
    if dm == "hybrid" or st == "both":
        out["ba-requirements"].append("Mô hình lai: phần thuộc phạm vi khung cố định (Must theo hợp đồng) làm yêu cầu đầy đủ, có mã và truy vết; phần còn lại làm mục backlog ngắn, làm rõ dần trước khi vào sprint. Ghi rõ mỗi mục thuộc phần nào.")
    elif st == "srs" or dm == "waterfall":
        out["ba-requirements"].append("Làm trọn bộ yêu cầu trước khi bàn giao sang thiết kế; kiểm nhất quán toàn bộ, dùng ma trận truy vết đầy đủ.")
    out["ba-change-request"] = []
    if cc == "backlog_reorder":
        out["ba-change-request"].append("Đổi yêu cầu = PO sắp xếp lại backlog; chỉ lập phiếu CR khi chạm ngân sách, mục tiêu sprint đang chạy hoặc điều khoản hợp đồng. Trong sprint: không đổi điều gì gây nguy hại cho Sprint Goal; phạm vi có thể làm rõ hoặc thương lượng lại với PO.")
    elif cc == "hybrid":
        out["ba-change-request"].append("Thay đổi nằm trong phạm vi và ngân sách hợp đồng: xử lý bằng cách sắp xếp lại backlog với PO. Vượt phạm vi hoặc ngân sách: lập phiếu CR như bình thường.")
    elif cc == "formal_cr" or dm == "waterfall":
        out["ba-change-request"].append("Mọi thay đổi so với bản đã chốt đều đi qua phiếu CR và cần khách duyệt trước khi làm.")
    out["ba-uat"] = []
    if "per_sprint" in acs and contract_tier:
        out["ba-uat"].append("Nghiệm thu hai tầng. Tầng sprint: UAT trên Increment đã đạt Definition of Done, biên bản theo sprint. Tầng hợp đồng (" + ", ".join(sorted(contract_tier)) + "): UAT tổng hợp theo cột mốc hoặc cuối dự án, biên bản riêng; biên bản các sprint là đầu vào làm bằng chứng. Nói rõ với khách mỗi tầng quyết định điều gì (tầng sprint: nhận hay trả lại mục; tầng hợp đồng: thanh toán và bàn giao). Đừng để tầng hợp đồng là lần đầu khách thấy sản phẩm.")
    elif "per_sprint" in acs:
        out["ba-uat"].append("UAT chạy theo từng sprint trên Increment đã đạt Definition of Done; kịch bản sinh từ AC của các mục đã chọn cho sprint; biên bản nghiệm thu theo sprint. Sprint Review không phải cổng phát hành giá trị.")
    elif "per_release" in acs:
        out["ba-uat"].append("UAT theo từng bản phát hành, gom các sprint đã hoàn thành; kịch bản lấy từ AC của các mục trong bản phát hành đó.")
    elif "per_milestone" in acs:
        out["ba-uat"].append("UAT theo từng cột mốc hợp đồng; tiêu chí vào/ra gắn với mốc.")
    elif "end_of_project" in acs or dm == "waterfall":
        out["ba-uat"].append("UAT là bước riêng ở cuối, có tiêu chí vào/ra và biên bản nghiệm thu một lần. Lưu ý: kiểm thử chỉ ở cuối làm lỗi lộ muộn; cân nhắc UAT thử theo từng mốc.")
    out["ba-estimate-proposal"] = []
    if ct == "fixed_price":
        out["ba-estimate-proposal"].append("Trọn gói phạm vi cố định: cần yêu cầu đã chốt, dự phòng đủ rộng theo độ bất định; thay đổi qua CR. Phạm vi cố định khó chung sống với thay đổi kiểu agile.")
    elif ct == "time_and_materials":
        out["ba-estimate-proposal"].append("Theo thời gian và vật liệu: ước lượng là khoảng và trần ngân sách để khách theo dõi; cần cơ chế minh bạch tiến độ và kiểm soát chi tiêu.")
    elif ct == "fixed_must_tm_rest":
        out["ba-estimate-proposal"].append("Trọn gói cho phần Must đã chốt, theo thời gian và vật liệu (có trần) cho phần còn lại: nêu rõ ranh giới Must và phần còn lại, cách chuyển một mục từ phần này sang phần kia (qua thay đổi), và ai theo dõi trần ngân sách. Ước lượng phần Must cần yêu cầu đã chốt và dự phòng theo độ bất định; phần còn lại là khoảng và trần.")
    elif ct in ("fixed_price_per_sprint", "fixed_price_per_story_point", "target_price", "outcome_based"):
        out["ba-estimate-proposal"].append("Mô hình lai (giá theo sprint, giá mục tiêu hoặc theo kết quả): nêu rõ ai chịu rủi ro vượt giá và cách xử lý thay đổi; do kinh doanh và pháp chế chốt.")
    out["po-prioritize"] = []
    if dm == "hybrid":
        out["po-prioritize"].append("Mô hình lai: Must theo hợp đồng giữ cố định; xếp thứ tự trong backlog cho phần Should/Could (linh hoạt) và cho thứ tự làm các mục Must trong các sprint. MoSCoW của DSDM khớp với cách chia này (Must không quá khoảng 60% công sức, Could làm đệm).")
    elif dm == "agile":
        out["po-prioritize"].append("Xếp thứ tự Product Backlog: PO là người duy nhất quyết định thứ tự; BA chuẩn bị số liệu và đề xuất. Xếp lại thường xuyên khi biết thêm.")
    else:
        out["po-prioritize"].append("Xếp ưu tiên để chốt phạm vi từng giai đoạn hoặc bản phát hành; MoSCoW hữu ích để quyết cái gì cắt khi trễ.")
    out["ba-release-notes"] = []
    if acs & {"per_sprint", "per_release"} or dm in ("agile", "hybrid"):
        out["ba-release-notes"].append("Phát hành thường xuyên: ghi chú ngắn theo từng bản, dựa trên các mục đã đạt DoD; lỗi đã biết cập nhật mỗi bản.")
    return {k: v for k, v in out.items() if v and (skill is None or k == skill)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("profile")
    ap.add_argument("--skill")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    args = ap.parse_args()
    prof, errors = load(args.profile)
    res = {"profile": prof, "errors": errors, "findings": [] if errors else checks(prof), "adjustments": {} if errors else notes(prof, args.skill)}
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"# Mô hình giao hàng: {prof.get('project', '(chưa đặt tên)')}")
        print(", ".join(f"{k}={v}" for k, v in prof.items() if k != "project") or "(trống)")
        for e in errors:
            print(f"[lỗi] {e}")
        for x in res["findings"]:
            print(f"[{x['level']}] {x['message']}")
        for s, items in res["adjustments"].items():
            print(f"\n## {s}")
            for it in items:
                print(f"- {it}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
