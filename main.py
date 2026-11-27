import argparse
import csv
import json
from triager import triage_complaint


def normalize(text: str) -> str:
    return " ".join(text.lower().strip().split())


def equipment_matches(pred: str, exp: str) -> bool:
    p, e = normalize(pred), normalize(exp)
    return p == e or e in p or p in e


def hospital_matches(pred: str, exp: str) -> bool:
    p, e = normalize(pred), normalize(exp)
    return p == e or e in p or p in e


def run_evaluation(prompt_version: str = "v2", output_csv: str = "accuracy.csv"):
    with open("dataset.json", "r", encoding="utf-8") as f:
        samples = json.load(f)

    rows = []
    total_fields = len(samples) * 4
    matched_fields = 0
    exact_record_matches = 0

    print(f"\nRunning evaluation on {len(samples)} samples using Prompt {prompt_version}...\n")

    for sample in samples:
        sid = sample["id"]
        complaint = sample["complaint"]
        exp = sample["expected"]

        res = triage_complaint(complaint, prompt_version=prompt_version)

        if not res["success"]:
            print(f"[{sid:02d}] FAILED validation: {res['error']}")
            rows.append({
                "id": sid,
                "prompt_version": prompt_version,
                "valid_json": False,
                "attempts": res["attempts"],
                "pred_equipment": "ERROR",
                "exp_equipment": exp["equipment"],
                "eq_match": False,
                "pred_urgency": "ERROR",
                "exp_urgency": exp["urgency"],
                "urg_match": False,
                "pred_hospital": "ERROR",
                "exp_hospital": exp["hospital"],
                "hosp_match": False,
                "pred_next_action": "ERROR",
                "exp_next_action": exp["next_action"],
                "action_match": False,
                "record_exact_match": False,
            })
            continue

        pred = res["data"]
        eq_ok = equipment_matches(pred["equipment"], exp["equipment"])
        urg_ok = pred["urgency"] == exp["urgency"]
        hosp_ok = hospital_matches(pred["hospital"], exp["hospital"])
        act_ok = pred["next_action"] == exp["next_action"]

        sample_score = sum([eq_ok, urg_ok, hosp_ok, act_ok])
        matched_fields += sample_score
        all_ok = sample_score == 4
        if all_ok:
            exact_record_matches += 1

        status = "PASS" if all_ok else f"PARTIAL ({sample_score}/4)"
        print(f"[{sid:02d}] {status} | Urgency: {pred['urgency']} | Action: {pred['next_action']}")

        rows.append({
            "id": sid,
            "prompt_version": prompt_version,
            "valid_json": True,
            "attempts": res["attempts"],
            "pred_equipment": pred["equipment"],
            "exp_equipment": exp["equipment"],
            "eq_match": eq_ok,
            "pred_urgency": pred["urgency"],
            "exp_urgency": exp["urgency"],
            "urg_match": urg_ok,
            "pred_hospital": pred["hospital"],
            "exp_hospital": exp["hospital"],
            "hosp_match": hosp_ok,
            "pred_next_action": pred["next_action"],
            "exp_next_action": exp["next_action"],
            "action_match": act_ok,
            "record_exact_match": all_ok,
        })

    field_accuracy = (matched_fields / total_fields) * 100
    record_accuracy = (exact_record_matches / len(samples)) * 100

    fieldnames = list(rows[0].keys())
    with open(output_csv, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        writer.writerow({})
        writer.writerow({
            "id": "OVERALL_FIELD_ACCURACY",
            "prompt_version": f"{field_accuracy:.2f}% ({matched_fields}/{total_fields})",
        })
        writer.writerow({
            "id": "OVERALL_EXACT_RECORD_ACCURACY",
            "prompt_version": f"{record_accuracy:.2f}% ({exact_record_matches}/{len(samples)})",
        })

    print("\n" + "=" * 55)
    print(f"Prompt Version         : {prompt_version}")
    print(f"Field-Level Accuracy   : {field_accuracy:.2f}% ({matched_fields}/{total_fields})")
    print(f"Exact Record Accuracy  : {record_accuracy:.2f}% ({exact_record_matches}/{len(samples)})")
    print(f"Saved report to        : {output_csv}")
    print("=" * 55 + "\n")


def run_interactive(prompt_version: str = "v2"):
    print(f"\n--- Live Equipment Complaint Triager (Prompt {prompt_version}) ---")
    print("Type a complaint and press Enter (or type 'exit' to quit):\n")
    while True:
        text = input("Complaint > ").strip()
        if text.lower() in {"exit", "quit"}:
            break
        if not text:
            continue
        result = triage_complaint(text, prompt_version=prompt_version)
        print(json.dumps(result, indent=2))
        print("-" * 50)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CLI Equipment Complaint Triager")
    parser.add_argument("--mode", choices=["eval", "live", "single"], default="live")
    parser.add_argument("--prompt", choices=["v1", "v2"], default="v2")
    parser.add_argument("--text", type=str, help="Single complaint text for --mode single")
    parser.add_argument("--out", type=str, default="accuracy.csv", help="Output CSV filename")
    args = parser.parse_args()

    if args.mode == "eval":
        run_evaluation(prompt_version=args.prompt, output_csv=args.out)
    elif args.mode == "single":
        if not args.text:
            print("Provide --text '...' when using --mode single")
        else:
            res = triage_complaint(args.text, prompt_version=args.prompt)
            print(json.dumps(res, indent=2))
    else:
        run_interactive(prompt_version=args.prompt)