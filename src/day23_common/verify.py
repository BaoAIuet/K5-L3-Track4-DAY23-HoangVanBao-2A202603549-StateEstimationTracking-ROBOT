"""Bộ kiểm bài nộp dùng chung (given code). FAIL = lỗi hiện vật / test / tái lập. WARN = chỉ số chưa đạt ngưỡng."""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import json
import math
import subprocess
import sys
from collections import Counter
from importlib import import_module
from pathlib import Path

from .lab import Lab, N_EVAL, N_TUNE, RUNS_COLS, check_mssv, clean, seeds_for, sha12

ROOT = Path(__file__).resolve().parents[2]          # repo root (src/..)


class Report:
    def __init__(self):
        self.fails, self.warns, self.oks = [], [], []

    def ok(self, m):
        self.oks.append(m)
        print(f"  OK    {m}")

    def warn(self, m):
        self.warns.append(m)
        print(f"  WARN  {m}")

    def fail(self, m):
        self.fails.append(m)
        print(f"  FAIL  {m}")


TEXT_SUFFIX = {".py", ".md", ".json", ".txt", ".csv", ".html", ".js", ".css", ""}


def file_sha(p: Path) -> str:
    """sha256 of a file; text files are hashed with LF line endings so a CRLF checkout (Windows) still matches."""
    b = p.read_bytes()
    if p.suffix in TEXT_SUFFIX:
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def check_locked(rep: Report, branch: str, manifest=None):
    man = Path(manifest) if manifest else ROOT / "LOCKED.sha256"
    if not man.exists():
        rep.fail(f"không thấy {man.name}: không kiểm được tệp given (đừng xoá tệp này)")
        return
    lines = [ln for ln in man.read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.startswith("#")]
    if len(lines) < 20:
        rep.fail(f"{man.name} chỉ có {len(lines)} dòng: tệp bị sửa")
        return
    bad = []
    for line in lines:
        digest, rel = line.split(maxsplit=1)
        if not (rel.startswith(f"src/{branch}/") or rel.startswith("src/day23_common/")):
            continue
        p = ROOT / rel
        if not p.exists() or file_sha(p) != digest:
            bad.append(rel)
    if bad:
        rep.fail(f"tệp given bị sửa hoặc thiếu: {', '.join(bad[:6])}{' …' if len(bad) > 6 else ''}")
    else:
        rep.ok("tệp given (runner, tracker, mô phỏng, test, metric) khớp bản gốc")


def run_tests(rep: Report, here: Path):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=here,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    tail = (r.stdout.strip().splitlines() or ["(không có đầu ra)"])[-1]
    if r.returncode == 0:
        rep.ok(f"pytest: {tail}")
    else:
        rep.fail(f"pytest: {tail}. Chạy: python -m pytest -q tests")


def check_order(rep: Report, runs, names):
    if not runs:
        rep.fail("results/runs.csv không có lượt chạy nào")
        return
    for name in names:
        exp = [i for i, r in enumerate(runs) if r["command"] == name and r["outcome"].startswith("ok")]
        pre = [i for i, r in enumerate(runs) if r["command"] == f"predict {name}" and r["outcome"].startswith("ok")]
        if not exp:
            continue
        if not pre or pre[0] > exp[0]:
            rep.fail(f"dự đoán {name} không đứng trước lần chạy {name} đầu tiên trong runs.csv")
        else:
            rep.ok(f"dự đoán {name} ghi trước lần chạy đầu ({len(exp)} lần chạy)")


def close(a, b, tol=1e-4):
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, str) or isinstance(b, str):
        return a == b
    if isinstance(a, float) and math.isnan(a):
        return isinstance(b, float) and math.isnan(b)
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


COUNT_KEYS = {"TP", "FN", "FP", "IDSW", "Frag", "GT", "MT", "PT", "ML", "gt_tracks", "IDTP", "IDFN", "IDFP", "n_tracks"}
ABC_REQUIRED_METRICS = {"HOTA", "DetA", "AssA", "IDF1", "MOTA", "IDSW", "FP"}


def drift_ok(k, a, b):
    """Small numeric drift between machines (BLAS / CPU) that can flip one rare association."""
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return False
    return abs(a - b) <= (2.0 if k in COUNT_KEYS else 0.002 if abs(b) <= 1.5 else 0.01 * abs(b))


def read_csv(path, required=()):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if not fields or "" in fields or len(fields) != len(set(fields)):
            raise ValueError("tiêu đề trống hoặc có cột trùng")
        missing = [name for name in required if name not in fields]
        if missing:
            raise ValueError(f"thiếu cột {', '.join(missing)}")
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"dòng {reader.line_num} sai số cột")
            rows.append(row)
        return fields, rows


def submission_csv(rep, lab, name, required):
    target = lab.res_dir / name
    try:
        return read_csv(target, required)
    except FileNotFoundError:
        rep.fail(f"thiếu results/{name}")
    except (OSError, ValueError, csv.Error) as e:
        rep.fail(f"results/{name} sai định dạng hoặc không đọc được: {e}")
    return None


def check_experiment_csv(rep, lab, name, count, seeds, *, required_metrics=("HOTA",)):
    identity = ("config", "split", "seed", "density")
    loaded = submission_csv(rep, lab, name, (*identity, *required_metrics))
    if loaded is None:
        return
    fields, rows = loaded
    if len(rows) != count:
        rep.fail(f"results/{name} có {len(rows)} dòng, cần {count}")
        return
    metrics = [key for key in fields if key not in (*identity, "NIS_verdict")]
    seed_labels = {split: {str(seed) for seed in values} for split, values in seeds.items()}
    for line, row in enumerate(rows, start=2):
        if (not row["config"] or row["seed"] not in seed_labels.get(row["split"], ())
                or row["density"] not in lab.a.DENSITIES or not row["HOTA"]):
            rep.fail(f"results/{name}, dòng {line}: config, split, seed, density hoặc HOTA không hợp lệ")
            return
        for key in metrics:
            if not row[key]:
                continue
            try:
                finite = math.isfinite(float(row[key]))
            except ValueError:
                finite = False
            if not finite:
                rep.fail(f"results/{name}, dòng {line}: cột {key} phải là số hữu hạn")
                return


def check_diagnose(rep, lab, seeds):
    summary = "diagnose_tuning.csv"
    events = "diagnose_tuning_events.csv"
    groups = submission_csv(rep, lab, summary, ("seed", "split", "density", "id_changes"))
    records = submission_csv(rep, lab, events, ("seed", *lab.a.DIAGNOSE_EVENT_COLUMNS))
    if groups is None or records is None:
        return
    _, rows = groups
    _, details = records
    try:
        if (Counter(int(r["seed"]) for r in rows) != Counter(seeds)
                or any(r["split"] != "tuning" or r["density"] not in lab.a.DENSITIES for r in rows)):
            rep.fail(f"results/{summary} không khớp seed tuning hoặc mật độ")
            return
        expected = Counter({r["seed"]: int(r["id_changes"]) for r in rows})
        if expected != Counter(r["seed"] for r in details):
            rep.fail(f"results/{events} không khớp số lần đổi ID theo seed")
            return
    except ValueError as e:
        rep.fail(f"results/{summary} có giá trị không hợp lệ: {e}")
        return
    rep.ok("đủ hai tệp diagnose, số sự kiện khớp theo seed")


def check_d_submission(rep, lab, res, runs):
    d = res.get("D") or {}
    trials = d.get("tuning_runs") or []
    final = d.get("final")
    densities = len(lab.a.DENSITIES)
    for name, count in (("D_tuning", len(trials) * 2 * densities * N_TUNE), ("D", 2 * densities * N_EVAL)):
        check_experiment_csv(rep, lab, f"{name}.csv", count, res["seeds"])
    if not trials:
        rep.fail("chưa có thí nghiệm D trên tuning")
    if not final:
        rep.fail("D chưa chạy --final (eval một lần cho thay đổi bạn chọn)")
        return
    label = final.get("label")
    matching = [r for r in trials if r.get("label") == label]
    if not matching or matching[-1].get("overrides") != final.get("overrides"):
        rep.fail("D --final không khớp cấu hình đã thử trên tuning")
        return
    if runs is not None:
        logged = [i for i, r in enumerate(runs) if r["command"] == "D --final" and r["outcome"].startswith("ok")]
        tuned = [i for i, r in enumerate(runs) if r["command"] == "D" and r["outcome"].startswith("ok")]
        expected = [f"ok; tuning; {trial['label']}" for trial in trials]
        if [runs[i]["outcome"] for i in tuned] != expected:
            rep.fail("results/runs.csv không khớp danh sách lượt D tuning trong results.json")
        if len(logged) != 1 or not tuned or tuned[-1] >= logged[0] or runs[logged[0]]["outcome"] != f"ok; {label}":
            rep.fail("runs.csv phải ghi một lần D --final thành công sau tuning cùng nhãn")
    config_dir = (lab.here / "configs").resolve()
    config_file = final.get("config_file") or matching[-1].get("config_file")
    # Submissions from the original runner recorded overrides only, without the path.
    candidates = ([lab.here / config_file] if config_file else sorted(config_dir.rglob("*.json")))
    for path in candidates:
        if not path.resolve().is_relative_to(config_dir) or path.suffix.lower() != ".json":
            continue
        try:
            if lab.read_overrides(path) == final["overrides"]:
                rep.ok(f"tệp D khớp tuning và --final: {path.relative_to(lab.here).as_posix()}")
                return
        except (OSError, UnicodeError, SystemExit):
            continue
    rep.fail(f"thiếu hoặc sai tệp JSON cấu hình D đã dùng: {config_file or 'configs/'}")


def compare_csv_rows(path, submitted, computed, diffs, small):
    identity = ("config", "split", "seed", "density")
    if len(submitted) != len(computed):
        diffs.append(f"{path}: số dòng không khớp")
        return
    for row, new in zip(submitted, computed):
        key = "|".join(str(new[k]) for k in identity)
        if any(row.get(k) != str(new[k]) for k in identity):
            diffs.append(f"{path}: thiếu hoặc sai dòng {key}")
            continue
        expected = clean(new)
        for k in dict.fromkeys((*expected, *row)):
            if k in identity:
                continue
            v = expected.get(k)
            cell = row.get(k)
            if cell == ("" if v is None else str(v)):
                continue
            if cell and isinstance(v, (int, float)):
                try:
                    if close(float(cell), v):
                        continue
                except ValueError:
                    pass
            (small if drift_ok(k, cell, v) else diffs).append(f"{path} {key} {k}: nộp {cell} ≠ chạy lại {v}")


def compare_d_means(record, computed, label, diffs, small):
    recorded = record["means"]
    if recorded.keys() != computed.keys():
        diffs.append(f"{label}: thiếu hoặc sai nhóm chỉ số trong results.json")
    for group, new in computed.items():
        stored = recorded.get(group, {})
        if stored.keys() != new.keys():
            diffs.append(f"{label} {group}: thiếu hoặc sai cột chỉ số trong results.json")
        for k, v in new.items():
            if k in stored and not close(v, stored[k]):
                (small if drift_ok(k, v, stored[k]) else diffs).append(
                    f"{label} {group} {k}: nộp {stored[k]} ≠ chạy lại {v}")


def rerun_d(rep, lab, res, final):
    _, tune_rows = read_csv(lab.res_dir / "D_tuning.csv")
    _, eval_rows = read_csv(lab.res_dir / "D.csv")
    trials = res["D"]["tuning_runs"]
    selected = max(i for i, trial in enumerate(trials) if trial["label"] == final["label"])
    latest_base = res["C"]["chosen_config"]
    cache = {}

    def simulate(label, cfg, split):
        key = (label, tuple(sorted(cfg.items())), split)
        if key not in cache:
            rows = []
            means = lab._d_means(res, label, cfg, [split], rows, quiet=True)
            cache[key] = (means, rows)
        return cache[key]

    def simulate_pair(record, split):
        base = record.get("base_config", latest_base)
        base_means, base_rows = simulate("C-chosen", base, split)
        trial_means, trial_rows = simulate(record["label"], {**base, **record["overrides"]}, split)
        return {**base_means, **trial_means}, base_rows + trial_rows

    diffs, small = [], []
    offset, selected_means = 0, {}
    for i, trial in enumerate(trials):
        means, rows = simulate_pair(trial, "tuning")
        block = f"lượt tuning {i + 1} ({trial['label']})"
        compare_d_means(trial, means, block, diffs, small)
        compare_csv_rows(f"D_tuning.csv {block}", tune_rows[offset:offset + len(rows)], rows, diffs, small)
        offset += len(rows)
        if i == selected:
            selected_means = means
    if offset != len(tune_rows):
        diffs.append("D_tuning.csv: số dòng không khớp các lượt tuning")

    eval_means, rows = simulate_pair(final, "eval")
    compare_d_means(final, {**selected_means, **eval_means}, "D --final", diffs, small)
    compare_csv_rows("D.csv", eval_rows, rows, diffs, small)
    if diffs:
        rep.fail(f"D không tái lập được: {diffs[0]}" + (f" (+{len(diffs) - 1} chỗ khác)" if len(diffs) > 1 else ""))
    elif small:
        rep.warn(f"D lệch rất nhỏ khi chạy lại ({len(small)} số, ví dụ {small[0]}): kiểm tra môi trường")
    else:
        rep.ok(f"D tái lập khớp: {len(trials)} lượt tuning và eval cấu hình chốt, normal/dense")


def rerun(rep: Report, lab: Lab, res: dict, names):
    for name in names:
        if name not in res:
            continue
        csv_name = f"{name}.csv"
        loaded = submission_csv(rep, lab, csv_name, ())
        if loaded is None:
            continue
        _, rows = loaded
        stored = res[name]
        out = lab.run_experiment(res, name, quiet=True)
        diffs, small = [], []
        compare_csv_rows(f"results/{csv_name}", rows, out["rows"], diffs, small)
        for split in ("tuning_means", "eval_means"):
            for label, m in stored[split].items():
                new = out[split].get(label)
                if new is None:
                    diffs.append(f"{label}: không còn trong bản chạy lại")
                    continue
                for k, v in m.items():
                    if not close(new.get(k), v):
                        (small if drift_ok(k, new.get(k), v) else diffs).append(f"{label} {k}: nộp {v} ≠ chạy lại {new.get(k)}")
        if out["chosen"] != stored["chosen"]:
            diffs.append(f"cấu hình chọn: nộp {stored['chosen']} ≠ chạy lại {out['chosen']}")
        if diffs:
            rep.fail(f"{name} không tái lập được: {diffs[0]}" + (f" (+{len(diffs) - 1} chỗ khác)" if len(diffs) > 1 else ""))
        elif small:
            rep.warn(f"{name} lệch rất nhỏ khi chạy lại ({len(small)} số, ví dụ {small[0]}): thường do khác máy / thư viện số học; "
                     "ghi platform (python, numpy, hệ điều hành) trong báo cáo")
        else:
            rep.ok(f"{name} tái lập khớp ({len(stored['tuning_means'])} cấu hình)")
    fin = (res.get("D") or {}).get("final")
    if fin and "C" in res:
        try:
            rerun_d(rep, lab, res, fin)
        except Exception as e:  # noqa: BLE001
            rep.fail(f"D không chạy lại được: {type(e).__name__}: {e}")


def main(branch, thresholds: dict, argv=None):
    ap = argparse.ArgumentParser(description=f"Day 23 · bộ kiểm nhánh {branch}")
    ap.add_argument("--mssv", required=True)
    ap.add_argument("--rerun", action="store_true", help="chạy lại A–C, mọi lượt D tuning và D eval đã chốt")
    ap.add_argument("--no-tests", action="store_true")
    ap.add_argument("--manifest", help="(Coach) LOCKED.sha256 của bản phát hành, thay cho tệp trong repo")
    a = ap.parse_args(argv)
    mssv = check_mssv(a.mssv)
    rep = Report()
    print(f"Day 23 · verify · nhánh {branch} · MSSV {mssv}")
    print("1. Code")
    solution = Path("src") / branch / f"{branch}_lab" / "solution.py"
    if not (ROOT / solution).is_file():
        rep.fail(f"thiếu {solution.as_posix()}: khôi phục tệp lời giải từ bản đã lưu")
        return finish(rep)
    try:
        adapter = import_module(f"{branch}_lab.experiments")
    except (ImportError, OSError, SyntaxError) as e:
        rep.fail(f"không nạp được mã nhánh {branch}: {e}")
        return finish(rep)
    lab = Lab(adapter)
    here = lab.here
    names = list(adapter.EXPERIMENTS)
    check_locked(rep, adapter.BRANCH, a.manifest)
    if not a.no_tests:
        run_tests(rep, here)
    smoke = adapter.todo_smoke()
    todo_bad = [k for k, v in smoke.items() if v != "ok"]
    (rep.fail(f"TODO chưa xong: {', '.join(todo_bad)}") if todo_bad else rep.ok(f"{len(smoke)} TODO gọi được"))

    print("2. Kết quả")
    if not lab.res_path.exists():
        rep.fail("thiếu results.json: chạy run_lab.py predict/A/B/C")
        return finish(rep)
    try:
        res = json.loads(lab.res_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        rep.fail(f"results.json sai định dạng hoặc không đọc được: {e}")
        return finish(rep)
    if not isinstance(res, dict):
        rep.fail("results.json phải chứa một đối tượng JSON")
        return finish(rep)
    if res.get("mssv") != mssv or res.get("seeds") != seeds_for(mssv, adapter.BRANCH):
        rep.fail("results.json không khớp MSSV hoặc seed")
        return finish(rep)
    rep.ok("MSSV và seed khớp")
    missing = [n for n in names if n not in res]
    (rep.fail(f"chưa chạy: {', '.join(missing)}") if missing else rep.ok(f"đủ thí nghiệm {', '.join(names)}"))
    for n in names:
        if n not in res:
            continue
        spec = adapter.EXPERIMENTS[n]
        tuning_means = res[n].get("tuning_means", {})
        eval_means = res[n].get("eval_means", {})
        want = len(spec["grid"]) * N_TUNE + len(eval_means) * N_EVAL
        # A metric such as NIS can be absent when there were no matched updates.
        recorded_metrics = {key for means in (tuning_means, eval_means) for values in means.values() for key in values}
        required_metrics = sorted(ABC_REQUIRED_METRICS | recorded_metrics)
        check_experiment_csv(rep, lab, f"{n}.csv", want, res["seeds"], required_metrics=required_metrics)
        if set(tuning_means) != {g[0] for g in spec["grid"]}:
            rep.fail(f"{n}: danh sách cấu hình trong results.json không khớp lưới của runner")
    for n in names + ["D"]:
        p = res.get("predictions", {}).get(n)
        if n in res and (not p or len(p.get("text", "")) < 40 or p.get("sha") != sha12(p.get("text", ""))):
            rep.fail(f"dự đoán {n} thiếu, quá ngắn hoặc bị sửa tay")
    log = submission_csv(rep, lab, "runs.csv", RUNS_COLS)
    runs = None if log is None else log[1]
    if runs is not None:
        check_order(rep, runs, names + ["D"])
        for n in names:
            if n in res and not any(r["command"] == n and r["outcome"].startswith("ok") for r in runs):
                rep.fail(f"runs.csv không có lần chạy {n} nào: tệp bị sửa hoặc thiếu")
    sol = lab.solution_sha()
    stale = [n for n in names if n in res and res[n].get("solution_sha") != sol]
    if stale:
        rep.warn(f"solution.py đã đổi sau khi chạy {', '.join(stale)}: dùng --rerun để chứng minh số vẫn khớp")
    check_d_submission(rep, lab, res, runs)
    check_diagnose(rep, lab, res["seeds"]["tuning"])

    print("3. Ngưỡng (WARN, không phải FAIL)")
    last = next((n for n in reversed(names) if n in res), None)
    if last:
        ev = res[last]["eval_means"].get(res[last]["chosen"], {})
        for k, (op, v) in thresholds.items():
            got = ev.get(k)
            okv = got is not None and (got >= v if op == ">=" else got <= v)
            (rep.ok if okv else rep.warn)(f"{k} eval của cấu hình chọn ở {last} = {got} (ngưỡng {op} {v})")

    print("4. Báo cáo")
    rdir = ROOT / "report" / "individual"
    found = sorted(rdir.glob(f"{mssv}_*.md")) if rdir.exists() else []
    if not found:
        rep.fail(f"thiếu report/individual/{mssv}_HoTen.md")
    else:
        try:
            txt = found[0].read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as e:
            rep.fail(f"không đọc được report/individual/{found[0].name}: {e}")
        else:
            todo_left = txt.count("<!-- điền -->")
            if len(txt.strip()) < 1500:
                rep.fail(f"báo cáo {found[0].name} gần như trống ({len(txt.strip())} ký tự)")
            elif todo_left:
                rep.warn(f"báo cáo còn {todo_left} chỗ '<!-- điền -->'")
            else:
                rep.ok(f"báo cáo {found[0].name}")

    if a.rerun and not rep.fails:
        print("5. Chạy lại (tái lập)")
        rerun(rep, lab, res, names)
    elif a.rerun:
        print("5. Chạy lại (tái lập): sửa các dòng FAIL rồi chạy lại lệnh.")
    else:
        print("5. Bỏ qua chạy lại. Trước khi nộp: python verify.py --mssv MSSV --rerun")
    return finish(rep)


def finish(rep: Report) -> int:
    print(f"\nKết quả: {len(rep.fails)} FAIL · {len(rep.warns)} WARN · {len(rep.oks)} OK")
    if rep.fails:
        print("Sửa mọi dòng FAIL trước khi nộp.")
    return 1 if rep.fails else 0
