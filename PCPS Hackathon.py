"""SkillBridge - Job Portal & Recruitment Management System
Run:  python skillbridge.py     (Python 3.8+, standard library only)
"""
import csv
import json
import os
from collections import Counter

JOBS_FILE = "jobs.csv"
CANDIDATES_FILE = "candidates.json"
APPLICATIONS_FILE = "applications.json"
JOB_FIELDS = ["job_id", "title", "company", "skills", "salary", "experience"]
STATUSES = ["Applied", "Shortlisted", "Interview", "Selected", "Rejected"]

jobs = {}          # job_id -> dict
candidates = {}    # candidate_id -> dict
applications = []  # list of dicts


# ---------- input helpers ----------
def ask(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This field cannot be empty.")


def ask_number(prompt):
    while True:
        try:
            value = float(ask(prompt))
            if 0 <= value < float("inf"):
                return value
        except ValueError:
            pass
        print("Enter a number (0 or more).")


def ask_skills(prompt):
    while True:
        skills = [s.strip().lower() for s in input(prompt).split(",") if s.strip()]
        if skills:
            return list(dict.fromkeys(skills))  # removes repeats, keeps order
        print("Enter at least one skill.")


def table(headers, rows):
    if not rows:
        print("No records found.")
        return
    rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(x) for x in col) for col in zip(headers, *rows)]
    for r in [headers, ["-" * w for w in widths]] + rows:
        print("  ".join(c.ljust(w) for c, w in zip(r, widths)))


# ---------- data storage ----------
def save_data():
    with open(JOBS_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=JOB_FIELDS)
        writer.writeheader()
        for job in jobs.values():
            writer.writerow({**job, "skills": ";".join(job["skills"])})
    for path, data in ((CANDIDATES_FILE, candidates), (APPLICATIONS_FILE, applications)):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)


def load_data():
    try:
        if os.path.exists(JOBS_FILE):
            with open(JOBS_FILE, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    row["skills"] = row["skills"].split(";")
                    row["salary"] = float(row["salary"])
                    row["experience"] = float(row["experience"])
                    jobs[row["job_id"]] = row
        if os.path.exists(CANDIDATES_FILE):
            with open(CANDIDATES_FILE, encoding="utf-8") as f:
                candidates.update(json.load(f))
        if os.path.exists(APPLICATIONS_FILE):
            with open(APPLICATIONS_FILE, encoding="utf-8") as f:
                applications.extend(json.load(f))
    except (OSError, ValueError, KeyError) as error:
        # stop here so that a damaged file is never overwritten
        raise SystemExit(f"Could not load saved data: {error}")


# ---------- A. job management ----------
def show_jobs(job_list):
    table(["Job ID", "Title", "Company", "Skills", "Salary", "Exp (yrs)"],
          [[j["job_id"], j["title"], j["company"], ", ".join(j["skills"]),
            f"{j['salary']:,.0f}", f"{j['experience']:g}"] for j in job_list])


def add_job():
    job_id = ask("Job ID: ").upper()
    if job_id in jobs or any(a["job_id"] == job_id for a in applications):
        print("Job ID already used.")
        return
    jobs[job_id] = {"job_id": job_id, "title": ask("Job title: "),
                    "company": ask("Company: "),
                    "skills": ask_skills("Required skills (comma separated): "),
                    "salary": ask_number("Salary: "),
                    "experience": ask_number("Experience (years): ")}
    save_data()
    print("Job added.")


def display_jobs():
    show_jobs(jobs.values())


def search_jobs():
    key = ask("Title or company: ").lower()
    show_jobs([j for j in jobs.values()
               if key in j["title"].lower() or key in j["company"].lower()])


def update_job():
    job = jobs.get(ask("Job ID: ").upper())
    if not job:
        print("Job not found.")
        return
    print("Press Enter to keep the current value.")
    for field in JOB_FIELDS[1:]:
        current = ", ".join(job[field]) if field == "skills" else job[field]
        while True:
            new = input(f"{field} [{current}]: ").strip()
            if not new:
                break
            try:
                if field == "skills":
                    value = [s.strip().lower() for s in new.split(",") if s.strip()]
                    if not value:
                        raise ValueError
                elif field in ("salary", "experience"):
                    value = float(new)
                    if not 0 <= value < float("inf"):
                        raise ValueError
                else:
                    value = new
                job[field] = value
                break
            except ValueError:
                print("Invalid value.")
    for a in applications:  # keep records consistent
        if a["job_id"] == job["job_id"]:
            a["title"], a["company"] = job["title"], job["company"]
    save_data()
    print("Job updated.")


def delete_job():
    job_id = ask("Job ID of expired vacancy: ").upper()
    if job_id not in jobs:
        print("Job not found.")
    elif input("Delete this job? (y/n): ").lower() == "y":
        del jobs[job_id]
        save_data()
        print("Job deleted. Its application history is kept.")


def salary_range():
    low, high = ask_number("Minimum salary: "), ask_number("Maximum salary: ")
    if low > high:
        low, high = high, low
    show_jobs([j for j in jobs.values() if low <= j["salary"] <= high])


# ---------- B. candidate management ----------
def show_candidates(people):
    table(["ID", "Name", "Qualification", "Skills", "Exp (yrs)"],
          [[c["id"], c["name"], c["qualification"], ", ".join(c["skills"]),
            f"{c['experience']:g}"] for c in people])


def register_candidate():
    cid = ask("Candidate ID: ").upper()
    if cid in candidates:
        print("Candidate ID already exists.")
        return
    candidates[cid] = {"id": cid, "name": ask("Name: "),
                       "qualification": ask("Qualification: "),
                       "skills": ask_skills("Skills (comma separated): "),
                       "experience": ask_number("Experience (years): ")}
    save_data()
    print("Candidate registered.")


def display_candidates():
    show_candidates(candidates.values())


def search_candidates():
    key = ask("Candidate ID or skill: ").lower()
    show_candidates([c for c in candidates.values()
                     if key == c["id"].lower() or key in c["skills"]])


def find_application(cid, job_id):
    return next((a for a in applications
                 if a["candidate_id"] == cid and a["job_id"] == job_id), None)


def apply_job():
    cid = ask("Candidate ID: ").upper()
    if cid not in candidates:
        print("Register the candidate first.")
        return
    show_jobs(jobs.values())
    job_id = ask("Job ID to apply for: ").upper()
    if job_id not in jobs:
        print("Job not found.")
    elif find_application(cid, job_id):
        print("Duplicate: this candidate has already applied for this job.")
    else:
        job = jobs[job_id]
        applications.append({"candidate_id": cid, "job_id": job_id,
                             "title": job["title"], "company": job["company"],
                             "status": "Applied"})
        save_data()
        print("Application submitted.")


def update_status():
    record = find_application(ask("Candidate ID: ").upper(), ask("Job ID: ").upper())
    if not record:
        print("Application not found.")
        return
    print("Current status:", record["status"])
    for number, status in enumerate(STATUSES, 1):
        print(f"  {number}. {status}")
    choice = ask("New status number: ")
    if choice in [str(n) for n in range(1, len(STATUSES) + 1)]:
        record["status"] = STATUSES[int(choice) - 1]
        save_data()
        print("Status updated.")
    else:
        print("Invalid choice.")


def view_applications():
    table(["Candidate", "Job ID", "Title", "Company", "Status"],
          [[a["candidate_id"], a["job_id"], a["title"], a["company"], a["status"]]
           for a in applications])


# ---------- C. analytics ----------
def top_jobs():
    counts = Counter(a["job_id"] for a in applications if a["job_id"] in jobs)
    table(["Job ID", "Title", "Company", "Applications"],
          [[j, jobs[j]["title"], jobs[j]["company"], n]
           for j, n in counts.most_common(3)])


def top_company():
    counts = Counter(a["company"] for a in applications)
    if not counts:
        print("No applications yet.")
        return
    best = max(counts.values())
    names = ", ".join(c for c, n in counts.items() if n == best)
    print(f"{names} ({best} applications)")


def total_applications():
    print("Total applications:", len(applications))


def selection_percentage():
    if not applications:
        print("No applications yet.")
        return
    selected = sum(a["status"] == "Selected" for a in applications)
    print(f"Selected {selected} of {len(applications)}: "
          f"{selected / len(applications) * 100:.2f}%")


def skill_availability():
    skills = {}
    for c in candidates.values():
        for s in c["skills"]:
            skills.setdefault(s, []).append(c["name"])
    table(["Skill", "Count", "Candidates"],
          [[s, len(n), ", ".join(n)] for s, n in sorted(skills.items())])


def jobs_without_applicants():
    applied = {a["job_id"] for a in applications}
    show_jobs([j for i, j in jobs.items() if i not in applied])


# ---------- D. reports ----------
def company_report():
    names = {j["company"] for j in jobs.values()} | {a["company"] for a in applications}
    rows = []
    for company in sorted(names):
        apps = [a for a in applications if a["company"] == company]
        selected = sum(a["status"] == "Selected" for a in apps)
        rate = selected / len(apps) * 100 if apps else 0
        openings = sum(j["company"] == company for j in jobs.values())
        rows.append([company, openings, len(apps), selected, f"{rate:.2f}"])
    headers = ["Company", "Open jobs", "Applications", "Selected", "Selection %"]
    table(headers, rows)
    if rows:
        with open("company_report.csv", "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([headers] + rows)
        print("Saved to company_report.csv")


# ---------- menus ----------
def menu(title, options):
    while True:
        print(f"\n=== {title} ===")
        for number, (label, _) in enumerate(options, 1):
            print(f"{number}. {label}")
        print("0. Back / Exit")
        choice = input("Choice: ").strip()
        if choice == "0":
            return
        if choice in [str(n) for n in range(1, len(options) + 1)]:
            options[int(choice) - 1][1]()
        else:
            print("Invalid choice.")


def job_menu():
    menu("Job Management", [
        ("Add job", add_job), ("Display jobs", display_jobs),
        ("Search jobs", search_jobs), ("Update job", update_job),
        ("Delete expired job", delete_job), ("Jobs in salary range", salary_range)])


def candidate_menu():
    menu("Candidate Management", [
        ("Register candidate", register_candidate),
        ("Display candidates", display_candidates),
        ("Search candidates", search_candidates), ("Apply for job", apply_job),
        ("Update application status", update_status),
        ("View applications", view_applications)])


def analytics_menu():
    menu("Recruitment Analytics", [
        ("Top 3 jobs", top_jobs), ("Company with most applications", top_company),
        ("Total applications", total_applications),
        ("Selection percentage", selection_percentage),
        ("Skill-wise availability", skill_availability),
        ("Jobs with no applicants", jobs_without_applicants)])


def main():
    load_data()  # previous records are loaded automatically
    try:
        menu("SkillBridge", [
            ("Job Management", job_menu), ("Candidate Management", candidate_menu),
            ("Recruitment Analytics", analytics_menu),
            ("Company-wise report", company_report)])
    except (KeyboardInterrupt, EOFError):
        print()
    print("Goodbye!")


if __name__ == "__main__":
    main()
