"""Thí nghiệm 2b (Level 2-3): để agent tự search, rồi đi từ một cái tên tới một lần gọi thật.

Agent bắt đầu chỉ với `tool_search` (và `call_tool`), chạy trên các tình huống của scenarios.py.

Biến thể description của tool_search (`--desc`), tức model thấy gì về catalog trước khi search:
  none     không thấy gì, chỉ biết có ~1.000 tool
  groups   tên các nhóm tool (metrics, loki, gitlab, k8s, và các integration khác)
  names    tên của cả 997 tool (không mô tả, không schema)

Cách cho model gọi tool vừa tìm được (`--expose`):
  call_tool  tools[] luôn là [tool_search, call_tool]; app tự kiểm args (Level 3 của bài)
  dynamic    tool nào model đã lấy schema thì app thêm thẳng vào tools[] ở request sau

Chấm S1-S4 (dừng khi gọi đúng tool với args hợp lệ, hoặc khi model trả lời chữ, hoặc hết bước):
  đúng / chấp nhận / sai đối tượng (S3: gọi deploy của payment thay vì các service khác)
  sai tool (chỉ gọi tool khác) / chữ (trả lời hoặc hỏi lại, không gọi) / hết bước
S5 không có đáp án: in số lần search, các query, và câu trả lời cuối để bạn tự chấm.

    python lab4_tools/tool_search.py                                 # desc none,groups,names; call_tool
    python lab4_tools/tool_search.py --desc names --expose dynamic   # so cache với call_tool
    python lab4_tools/tool_search.py --scenarios S3 --trials 3
    python lab4_tools/tool_search.py --scenarios S1,S5 --guide      # thêm luật dừng vào system prompt
    python lab4_tools/tool_search.py --scenarios S5 --force-answer  # hết bước thì bắt trả lời, để chấm S5
"""
from __future__ import annotations

import argparse
import json

from common import (Pacer, Run, call, clean_message, one_line, save_json, tokens_table, tool_calls,
                    tool_result, world)
from scenarios import by_id

SYSTEM = (world.STACK + " Time zone +07:00; now is 2026-12-19 14:30. GitLab project IDs: payment 42, "
          "checkout 43, cart 44, inventory 45, search 46. You start with almost no tools: use tool_search to find "
          "the tool you need, then use it. Act, do not ask the user for permission.")

GUIDE = (" Search with specific multi-word queries that describe the capability you need (for example "
         "'http errors by service'), not single words. If three different searches find nothing for what you need, "
         "stop searching and tell the user plainly what you could not verify.")

BASE_DESC = ("Search the tool catalog (about 1,000 tools across many integrations) by keywords. Returns up to "
             "`limit` tool names with one-line descriptions. To see how to call a tool, call tool_search again with "
             "its exact name as the query: you get its full parameter schema and usage notes.")


def search_tool(desc: str, expose: str) -> dict:
    d = BASE_DESC
    if expose == "dynamic":
        d += " After that, the tool also becomes directly callable in your tool list."
    if desc == "groups":
        d += "\n" + world.groups_summary()
    elif desc == "names":
        d += "\nAll tool names: " + ", ".join(world.permitted())
    return {"type": "function", "function": {"name": "tool_search", "description": d, "parameters": {
        "type": "object", "properties": {
            "query": {"type": "string", "description": "Keywords, or an exact tool name to get its schema."},
            "limit": {"type": "integer", "description": "Max results (default 10, max 20)."}},
        "required": ["query"]}}}


CALL_TOOL = {"type": "function", "function": {
    "name": "call_tool",
    "description": ("Call any catalog tool by its exact name. `args` must match that tool's parameter schema "
                    "(get it first with tool_search and the exact name). The app validates args and permissions "
                    "before running the tool, and returns an error you can fix."),
    "parameters": {"type": "object", "properties": {
        "name": {"type": "string", "description": "Exact tool name, e.g. gitlab.list_deployments."},
        "args": {"type": "object", "description": "Arguments for that tool."}},
        "required": ["name", "args"]}}}


def do_search(args: dict | None, state: dict) -> str:
    q = str((args or {}).get("query", "")).strip()
    state["queries"].append(q)
    name = world.canonical(q)
    if name in world.permitted():
        state["loaded"].add(name)
        return json.dumps(world.schema_card(name), ensure_ascii=False)
    limit = (args or {}).get("limit") or 10
    limit = max(1, min(int(limit) if isinstance(limit, int) else 10, 20))
    hits = world.index().search(q, limit)
    state["seen"].update(n for n, _ in hits)
    if not hits:
        return f"No tools matched {q!r}. Try other keywords."
    return "\n".join(world.brief_line(n) for n, _ in hits)


def do_call(name: str, args, state: dict, scen: dict) -> tuple[str, str | None]:
    """Chạy một lời gọi tool thật. Trả (kết quả cho model, nhãn chấm hoặc None nếu lỗi args)."""
    name = world.canonical(name)
    if name not in world.permitted():
        state["bad_calls"] += 1
        return json.dumps({"error": f"Unknown tool {name!r}. Use tool_search to find tools."}), None
    if name not in state["loaded"]:
        state["called_unloaded"].add(name)
    errs = world.validate(name, args)
    if errs:
        state["bad_calls"] += 1
        return json.dumps({"error": "invalid arguments", "details": errs,
                           "hint": f"call tool_search with query {name!r} to see the schema"}), None
    try:
        out = world.run_tool(name, args)
    except world.Denied as e:
        out = {"error": str(e)}
    except KeyError as e:
        out = {"error": str(e)}
    if name in scen["gold"] or name in scen["accept"]:
        label = "đúng" if name in scen["gold"] else "chấp nhận"
        if scen.get("projects") and args.get("project_id") not in scen["projects"]:
            label = "sai đối tượng"
    else:
        label = "sai tool"
    state["calls"].append({"name": name, "args": args, "label": label})
    return json.dumps(out, ensure_ascii=False)[:4000], label


def run_scenario(run: Run, scen: dict, desc: str, expose: str, pacer: Pacer, max_steps: int,
                 guide: bool = False, force_answer: bool = False) -> dict:
    stool = search_tool(desc, expose)
    msgs = [{"role": "system", "content": SYSTEM + (GUIDE if guide else "")}] + [dict(m) for m in scen["messages"]]
    state = {"queries": [], "loaded": set(), "seen": set(), "calls": [], "bad_calls": 0, "called_unloaded": set()}
    first_turn = run.turn + 1
    prompts, verdict, final_text = [], None, ""
    for step in range(max_steps):
        if expose == "call_tool":
            tools = [stool, CALL_TOOL]
        else:
            tools = [stool] + [world.as_function(n) for n in sorted(state["loaded"])]
        msg, u = call(run, msgs, pacer, tools=tools, max_tokens=1500)
        prompts.append(u["prompt_tokens"])
        msgs.append(clean_message(msg))
        calls = tool_calls(msg)
        if not calls:
            final_text = (msg.get("content") or "").strip()
            verdict = verdict or "chữ"
            break
        stop = False
        for cid, name, args in calls:
            if name == "tool_search":
                out = do_search(args, state)
            elif name == "call_tool" and expose == "call_tool":
                out, label = do_call((args or {}).get("name", ""), (args or {}).get("args"), state, scen)
                stop |= label in ("đúng", "chấp nhận")
            else:
                out, label = do_call(name, args, state, scen)
                stop |= label in ("đúng", "chấp nhận")
            msgs.append(tool_result(cid, name, out))
        if stop and scen["gold"]:
            break
    forced = False
    if force_answer and not final_text:
        # Hết ngân sách bước: app chặn tool và bắt model trả lời bằng những gì đã có.
        msgs.append({"role": "user", "content": "(app) Step budget reached. Stop using tools and reply to the user "
                                                "now: what you found, and what you could not verify."})
        msg, u = call(run, msgs, pacer, tools=tools, max_tokens=1500, tool_choice="none")
        prompts.append(u["prompt_tokens"])
        final_text = (msg.get("content") or "").strip()
        forced = True
    labels = [c["label"] for c in state["calls"]]
    best = next((w for w in ("đúng", "chấp nhận", "sai đối tượng", "sai tool") if w in labels), None)
    verdict = best or verdict or "hết bước"
    if not scen["gold"]:
        verdict = "tự chấm"
    targets = set(scen["gold"] + scen["accept"])
    return {
        "scenario": scen["id"], "verdict": verdict, "steps": len(prompts),
        "searches": len(state["queries"]), "queries": state["queries"],
        "found": bool(targets & (state["seen"] | state["loaded"])),
        "loaded": sorted(state["loaded"]), "called_unloaded": sorted(state["called_unloaded"]),
        "bad_calls": state["bad_calls"], "calls": state["calls"],
        "prompt_total": sum(prompts), "prompt_last": prompts[-1] if prompts else 0,
        "turns": f"{first_turn}-{run.turn}", "final_text": final_text, "forced_answer": forced,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desc", default="none,groups,names")
    ap.add_argument("--expose", default="call_tool", choices=["call_tool", "dynamic"])
    ap.add_argument("--scenarios", default="all")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--max-steps", type=int, default=8)
    ap.add_argument("--guide", action="store_true", help="thêm luật: query nhiều chữ, 3 lần không thấy thì dừng và nói rõ")
    ap.add_argument("--force-answer", action="store_true", help="hết bước thì chặn tool, bắt model trả lời")
    ap.add_argument("--tpm", type=int, default=200_000)
    a = ap.parse_args()
    pacer = Pacer(a.tpm)
    scens = by_id(a.scenarios)
    rows = []
    for desc in a.desc.split(","):
        run = Run(f"lab4-search-{desc}-{a.expose}{'-guide' if a.guide else ''}{'-force' if a.force_answer else ''}")
        print(f"\n=== desc={desc} expose={a.expose}   run: {run.dir.name}")
        results = []
        for scen in scens:
            for k in range(a.trials):
                r = run_scenario(run, scen, desc, a.expose, pacer, a.max_steps, a.guide, a.force_answer)
                r["trial"] = k + 1
                results.append(r)
                calls = "; ".join(f"{c['name']}({json.dumps(c['args'], ensure_ascii=False)[:60]})" for c in r["calls"])
                print(f"  {scen['id']:10} #{k + 1} {r['verdict']:13} bước={r['steps']} search={r['searches']} "
                      f"thấy={'có' if r['found'] else 'không'} args-lỗi={r['bad_calls']} prompt={r['prompt_total']:,} "
                      f"lượt {r['turns']}", flush=True)
                print(f"      query: {r['queries']}")
                if calls:
                    print(f"      gọi: {calls}")
                if r["final_text"]:
                    print(f"      trả lời: {one_line(r['final_text'], 160)}")
        save_json(run, "results.json", {"desc": desc, "expose": a.expose, "results": results})
        for r in results:
            rows.append({"desc": desc, "scen": r["scenario"], "trial": r["trial"], "verdict": r["verdict"],
                         "steps": r["steps"], "search": r["searches"], "found": "có" if r["found"] else "không",
                         "bad": r["bad_calls"], "unloaded": len(r["called_unloaded"]),
                         "prompt": f"{r['prompt_total']:,}", "last": f"{r['prompt_last']:,}", "run": run.dir.name,
                         "turns": r["turns"]})
    print()
    print(tokens_table(rows, [("desc", "desc"), ("tình huống", "scen"), ("#", "trial"), ("kết quả", "verdict"),
                              ("bước", "steps"), ("search", "search"), ("thấy đáp án", "found"),
                              ("args lỗi", "bad"), ("gọi khi chưa lấy schema", "unloaded"),
                              ("tổng prompt", "prompt"), ("prompt lượt cuối", "last"), ("lượt", "turns")]))
    print("\nSo cache giữa call_tool và dynamic: python tools/prefix_check.py <run> rồi python tools/usage_report.py <run>.")
    print("Chỉ so các cặp lượt trong cùng một tình huống (cột 'lượt'); chỗ chuyển tình huống lệch là bình thường.")


if __name__ == "__main__":
    main()
