# Eightfold Submission Guide

Here is exactly what you need to submit for your assignment:

---

## Part 1: Step 1 (Technical Design PDF)
Submit the generated one-page PDF:
*   **File Name:** `ParneetKaur_parneetkaur_Eightfold.pdf`
*   **Location:** `/Users/parneetkaur/Downloads/SHL prep/candidate-transformer/ParneetKaur_parneetkaur_Eightfold.pdf`

---

## Part 2: Step 2 (Code and Demo Video)
You need to submit:
1.  **GitHub Repository Link** (Public)
2.  **Demo Video Link (~2 minutes)**
3.  **Assumptions and Descope Notes** (for the submission text box)

Below are the steps and scripts to make this easy.

---

### A. How to Push the Code to GitHub
Open your terminal and run these commands to push the project to your own public GitHub repo:

```bash
cd "/Users/parneetkaur/Downloads/SHL prep/candidate-transformer"

# Initialize git (if not already done)
git init
git add .
git commit -m "Initial commit: Candidate Data Transformer implementation"

# Create a new public repository on GitHub, then add and push:
# Replace <your-username> and <your-repo-name> with your details:
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

---

### B. 2-Minute Demo Video Script (What to Record)
Use a screen recorder (like Loom, Zoom, QuickTime, or macOS built-in screenshot utility `Cmd+Shift+5`) to record your screen while executing the commands.

#### 🎙️ Voiceover Script & Walkthrough:

1.  **Intro (0:00 - 0:15)**
    > *"Hi, my name is Parneet Kaur. This is a demo of my Multi-Source Candidate Data Transformer for the Eightfold intern assignment. It is built entirely in pure Python 3.11 with zero external dependencies."*

2.  **Show the Project Structure (0:15 - 0:35)**
    *(Open the files in VS Code / Finder)*
    > *"The project is organized cleanly: `src/parsers/` contains parser modules for CSV, ATS JSON, GitHub JSON, and free-text TXT. `src/normalizer.py` handles phone number E.164, YYYY-MM dates, ISO country, and canonical skills normalizations. `src/merger.py` matches and deduplicates candidates, and `src/projection.py` dynamically projects the results according to a configuration file."*

3.  **Run the Tests (0:35 - 0:50)**
    *(Run this command in the terminal on screen)*
    ```bash
    python3 -m unittest discover -s tests -v
    ```
    > *"I have written 39 unit tests covering parser extraction, merge logic, phone/date normalizations, and runtime projection configurations. As you can see, all 39 tests pass successfully in less than a millisecond."*

4.  **Run the Pipeline - Default Config (0:50 - 1:15)**
    *(Run the default run command)*
    ```bash
    python3 main.py --inputs data/recruiter_export.csv data/ats_blob.json data/github_profile.json data/recruiter_notes.txt
    ```
    *(Open `output/default_output.json`)*
    > *"Running the pipeline on all 4 input sources with the default configuration merges the 9 partial records into 3 unique candidates. The output shows full provenance tracing and weighted confidence scores for fields, retaining details like Alice Smith's multiple emails and Bob Jones's Stanford education parsed from free-text notes."*

5.  **Run the Pipeline - Custom Config (1:15 - 1:45)**
    *(Run the custom run command)*
    ```bash
    python3 main.py --inputs data/recruiter_export.csv data/ats_blob.json data/github_profile.json data/recruiter_notes.txt --config data/config_custom.json --output output/custom_output.json
    ```
    *(Open `output/custom_output.json`)*
    > *"Applying a custom projection config mapping, we rename properties like `full_name` to `candidate_name`, filter to a subset of fields, omit missing properties, and drop raw metadata blocks entirely. The engine handles this dynamically at runtime."*

6.  **Outro (1:45 - 2:00)**
    > *"Thank you for your time! The codebase, test suite, and configuration outputs are fully ready for review."*

---

### C. Text to Copy-Paste Into Submission Form

**Assumptions & Descoped Items:**
1.  **Candidate Matching Key:** Candidates are deduplicated and merged by their normalized lowercase full name. If names match, their data is merged.
2.  **No External Libraries:** Implemented using pure Python 3.11 standard library only (`json`, `csv`, `re`, `uuid`, etc.) to guarantee easy running.
3.  **Phone Normalization:** Converted to E.164 using regex. Out-of-region formatting defaults to raw digits.
4.  **Descoped:** Fuzzy name string-distance matching (Levenshtein), OCR scanning of PDF files, and third-party scraping APIs were descoped to maintain a lightweight, zero-dependency implementation.
