from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import random

# ---------------- Selenium setup ----------------

opt = Options()
opt.add_experimental_option("debuggerAddress", "localhost:8989")

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=opt)

wait = WebDriverWait(driver, 15)

# 1) Open CMS using your logged-in Chrome session
driver.get("https://cms.itu.edu.pk/")
print("CMS loaded with your session.")

# 2) Go directly to the evaluation page
driver.get("https://cms.itu.edu.pk/stdattendance/evaluation")
print("Navigated to evaluation page:", driver.current_url)

# 3) Wait for the table
table = wait.until(
    EC.presence_of_element_located((
        By.CSS_SELECTOR,
        "table.table.table-bordered.table-striped.table-hovered"
    ))
)

# 4) Collect (course_code, course_name, link) per row
rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")

course_links = []

for row in rows:
    tds = row.find_elements(By.TAG_NAME, "td")
    if len(tds) < 5:
        continue

    course_code = tds[1].text.strip()
    course_name = tds[2].text.strip()

    link_elems = row.find_elements(
        By.CSS_SELECTOR,
        "a.btn.btn-primary.btn-sm[href*='/stdattendance/evaluationform/']"
    )
    if not link_elems:
        continue

    href = link_elems[0].get_attribute("href")
    course_links.append((course_code, course_name, href))

print(f"\nFound {len(course_links)} course(s) with evaluation links.\n")

# ---------------- Ask preferences per course ----------------

course_prefs = {}  # key: href, value: {'mode': 'fixed'/'random', 'value': int?}

for code, name, href in course_links:
    while True:
        print(f"Course: {code} - {name}")
        choice = input(
            "  Enter rating 1–5 to use for EVERY question, "
            "or type 'r' / 'random' to use random values: "
        ).strip().lower()

        if choice in ("r", "random"):
            course_prefs[href] = {"mode": "random"}
            print(f"  -> Will use RANDOM ratings for {code} - {name}\n")
            break
        elif choice.isdigit() and 1 <= int(choice) <= 5:
            rating = int(choice)
            course_prefs[href] = {"mode": "fixed", "value": rating}
            print(f"  -> Will use FIXED rating {rating} for {code} - {name}\n")
            break
        else:
            print("  !! Invalid input. Please enter 1–5 or 'r'/'random'.\n")

print("\n=== Summary of preferences ===")
for code, name, href in course_links:
    pref = course_prefs.get(href)
    if not pref:
        continue
    if pref["mode"] == "random":
        desc = "random ratings"
    else:
        desc = f"rating {pref['value']} for all questions"
    print(f"{code} - {name}: {desc}")

# ---------------- Fill, submit, and log ----------------

all_logs = []  # list of per-course logs

for code, name, href in course_links:
    pref = course_prefs.get(href)
    if not pref:
        continue

    form_log = {
        "course_code": code,
        "course_name": name,
        "mode": pref["mode"],
        "ratings": {},      # q1 -> val, q2 -> val, ...
        "textareas": [],    # list of text in each textarea
        "submitted": False,
    }

    print(f"\n--- Filling evaluation for {code} - {name} ---")
    driver.get(href)

    # Wait for first radio to appear
    wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[type='radio'][name^='q'][value='1']")
        )
    )

    # Collect all question names (q1..qN)
    radios = driver.find_elements(
        By.CSS_SELECTOR, "input[type='radio'][name^='q']"
    )
    question_names = sorted({r.get_attribute("name") for r in radios})

    print(f"Found {len(question_names)} question(s): {question_names}")

    # ---- Fill MCQs ----
    for q_name in question_names:
        if pref["mode"] == "random":
            chosen_value = str(random.randint(1, 5))
        else:
            chosen_value = str(pref["value"])

        selector = f"input[type='radio'][name='{q_name}'][value='{chosen_value}']"
        radio_to_click = driver.find_element(By.CSS_SELECTOR, selector)

        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", radio_to_click
        )
        try:
            radio_to_click.click()
        except Exception as e:
            print(f"  Normal click failed for {q_name}, using JS click: {e}")
            driver.execute_script("arguments[0].click();", radio_to_click)

        form_log["ratings"][q_name] = int(chosen_value)
        print(f"  Set {q_name} = {chosen_value}")

    print(f"Filled MCQs for {code} - {name}.")

    # ---- Textareas: write 'nothing' ----
    textareas = driver.find_elements(By.CSS_SELECTOR, "textarea.form-control")

    print(f"Found {len(textareas)} textarea(s). Writing 'nothing' in each...")

    for i, ta in enumerate(textareas, start=1):
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", ta
        )
        ta.clear()
        ta.send_keys("nothing")
        form_log["textareas"].append("nothing")
        print(f"  Wrote 'nothing' in textarea {i}")

    # ---- Submit the form ----
    try:
        submit_btn = wait.until(
            EC.element_to_be_clickable((
                By.CSS_SELECTOR,
                "button.btn.btn-primary[type='submit']"
            ))
        )
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", submit_btn
        )
        try:
            submit_btn.click()
        except Exception as e:
            print("  Normal click on submit failed, using JS click:", e)
            driver.execute_script("arguments[0].click();", submit_btn)

        form_log["submitted"] = True
        print(f"Submitted survey for {code} - {name}.")
    except Exception as e:
        print(f"!! Could not find/click submit button for {code} - {name}: {e}")

    all_logs.append(form_log)

    # Optional: go back to evaluation list before next course
    # (safe even if CMS redirects somewhere else after submit)
    driver.get("https://cms.itu.edu.pk/stdattendance/evaluation")

# ---------------- Final log summary ----------------

print("\n================ FINAL LOG ================")
for log in all_logs:
    print(f"\nCourse: {log['course_code']} - {log['course_name']}")
    print(f"  Mode: {log['mode']}")
    print(f"  Submitted: {log['submitted']}")
    print("  Ratings:")
    for q_name, val in sorted(log["ratings"].items()):
        print(f"    {q_name}: {val}")
    print("  Textareas:")
    for i, txt in enumerate(log["textareas"], start=1):
        print(f"    #{i}: {txt}")
print("==========================================")
