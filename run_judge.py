import subprocess
import sys
import time
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET

# Competition judge script:
# 1. Iterates over each competitor submission in 'submissions/'.
# 2. Temporarily copies it over the official solution filename (R14a.py).
# 3. Runs the pytest test file and captures per‑test results via JUnit XML.
# 4. Restores the original official file afterward.
# 5. Produces a partial‑credit leaderboard (more tests passed > status > speed).

BASE_DIR = os.path.dirname(os.path.abspath(__file__))          # Absolute directory of this script
OFFICIAL_SOLUTION_FILENAME = os.path.join(BASE_DIR, "R14a.py") # Path we overwrite per competitor
SUBMISSIONS_DIR = os.path.join(BASE_DIR, "submissions")        # Folder containing competitor files

# --- Lightweight configuration for realistic contest judging ---
EXPECTED_PUBLIC_TESTS = 5          # We know test_R14a.py contains 5 tests
DISALLOWED_PATTERNS = ["input("]  # Disallow interactive input usage
CLASSIFICATION_ORDER = {           # For sorting leaderboard
    'Pass': 0,
    'Partial': 1,
    'Fail': 2,
    'CollectionError': 3,
    'Timeout': 4,
}
PERFORMANCE_TEST_NAME = 'test_large_input_performance'
CORRECTNESS_FILTER = f"not {PERFORMANCE_TEST_NAME}"  # pytest -k expression

# Scoring weights (total 100)
WEIGHT_CORRECTNESS = 55    # public correctness tests (excluding performance)
WEIGHT_PERFORMANCE = 20    # performance test
WEIGHT_SEMANTIC = 20       # semantic snapshots n=10,18,20
WEIGHT_HYGIENE = 5         # no disallowed patterns / no obvious print spam

def run_tests(test_file: str):
    """Run pytest and return structured per‑test results.

    We invoke pytest with a JUnit XML output so we can count & list each test
    (pytest's exit code alone only tells us "all passed" vs "some failed").

    Returns dict keys:
      overall_status : 'Pass' | 'Fail' | 'Timeout'
      duration       : float seconds runtime
      tests          : { test_name: { 'status': 'Pass'|'Fail', 'message': str } }
      passed / total : ints for partial credit
      stdout / stderr: raw captured output (for debugging if needed)
    """

    # Create a temporary file to hold the JUnit XML (deleted after parsing)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as tmp:
        junit_path = tmp.name

    # Build pytest command. Using sys.executable ensures same interpreter.
    command = [
        sys.executable, "-m", "pytest", test_file,
        "-q",  # quiet: we still capture full stdout for logs
        f"--junitxml={junit_path}",
        "--disable-warnings",
        "--maxfail=1000"  # don't short‑circuit; we want the full picture
    ]

    start_time = time.monotonic()
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=15)
        duration = time.monotonic() - start_time
    except subprocess.TimeoutExpired:
        # Hard timeout ⇒ treat as zero tests (we didn't finish collection reliably)
        return {
            'overall_status': 'Timeout',
            'duration': 15.0,
            'tests': {},
            'passed': 0,
            'total': 0,
            'stdout': '',
            'stderr': 'Timed out'
        }

    tests_detail: dict[str, dict] = {}
    passed = 0
    total = 0
    try:
        if os.path.exists(junit_path):
            tree = ET.parse(junit_path)
            root = tree.getroot()
            # Iterate over every <testcase> element emitted by pytest
            for case in root.iter('testcase'):
                name = case.get('name') or 'unknown'
                total += 1
                # Explicitly test for failure / error (avoid deprecated truthiness chaining)
                failure_el = case.find('failure')
                if failure_el is None:
                    failure_el = case.find('error')
                if failure_el is None:
                    status = 'Pass'
                    passed += 1
                    msg = ''
                else:
                    status = 'Fail'
                    msg = (failure_el.get('message') or '').strip()
                tests_detail[name] = {'status': status, 'message': msg}

            # Some submissions crash at import time (e.g., input(), syntax error),
            # leading pytest to record a single synthetic error "test". The testsuite
            # attributes still know the intended test count. If that's larger than
            # what we enumerated, adjust total so leaderboard shows 0/5 instead of 0/1.
            suites = [root] if root.tag == 'testsuite' else list(root.iter('testsuite'))
            if suites:
                declared_total = 0
                for s in suites:
                    try:
                        declared_total += int(s.attrib.get('tests', '0'))
                    except ValueError:
                        pass
                # Only bump if we clearly under-counted due to collection/import error.
                if declared_total > total and total <= 1:
                    total = declared_total
    finally:
        # Clean up the temporary XML file
        try:
            if os.path.exists(junit_path):
                os.remove(junit_path)
        except OSError:
            pass

    overall_status = 'Pass' if proc.returncode == 0 else 'Fail'
    return {
        'overall_status': overall_status,
        'duration': duration,
        'tests': tests_detail,
        'passed': passed,
        'total': total,
        'stdout': proc.stdout,
        'stderr': proc.stderr,
    }

def run_tests_filtered(test_file: str, k_expr: str, timeout_sec: int) -> dict:
    """Run pytest with a -k filter (subset of tests)."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as tmp:
        junit_path = tmp.name
    command = [
        sys.executable, '-m', 'pytest', test_file,
        '-q', f'--junitxml={junit_path}', '--disable-warnings', '--maxfail=1000', '-k', k_expr
    ]
    start = time.monotonic()
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=timeout_sec)
        duration = time.monotonic() - start
    except subprocess.TimeoutExpired:
        return {
            'overall_status': 'Timeout',
            'duration': timeout_sec,
            'tests': {}, 'passed': 0, 'total': 0, 'stdout': '', 'stderr': 'Timed out'
        }
    tests_detail = {}
    passed = 0
    total = 0
    try:
        if os.path.exists(junit_path):
            tree = ET.parse(junit_path)
            root = tree.getroot()
            for case in root.iter('testcase'):
                name = case.get('name') or 'unknown'
                total += 1
                failure_el = case.find('failure') or case.find('error')
                if failure_el is None:
                    passed += 1
                    tests_detail[name] = {'status': 'Pass', 'message': ''}
                else:
                    msg = (failure_el.get('message') or '').strip()
                    tests_detail[name] = {'status': 'Fail', 'message': msg}
    finally:
        try:
            if os.path.exists(junit_path):
                os.remove(junit_path)
        except OSError:
            pass
    overall_status = 'Pass' if proc.returncode == 0 else 'Fail'
    return {
        'overall_status': overall_status,
        'duration': duration,
        'tests': tests_detail,
        'passed': passed,
        'total': total,
        'stdout': proc.stdout,
        'stderr': proc.stderr,
    }

def run_all_tests_split(test_file: str) -> dict:
    """Run correctness tests first, then performance test, allowing partial credit if perf times out.

    Returns merged result similar to run_tests plus performance metadata.
    """
    correctness = run_tests_filtered(test_file, CORRECTNESS_FILTER, timeout_sec=10)
    combined = {
        'tests': correctness['tests'].copy(),
        'passed': correctness['passed'],
        'total': correctness['total'],
        'duration': correctness['duration'],
        'stdout': correctness['stdout'],
        'stderr': correctness['stderr'],
        'overall_status': correctness['overall_status'],
        'performance': {}
    }
    # If correctness phase timed out entirely, return early (treat as Timeout)
    if correctness['overall_status'] == 'Timeout':
        combined['overall_status'] = 'Timeout'
        return combined
    # If correctness had failures we still attempt performance? We'll skip to save time.
    run_perf = correctness['passed'] == correctness['total'] and correctness['total'] > 0
    if run_perf:
        perf = run_tests_filtered(test_file, PERFORMANCE_TEST_NAME, timeout_sec=5)
        combined['performance'] = perf
        combined['duration'] += perf['duration']
        # Normalize totals: correctness tests + 1 performance test
        combined['total'] = correctness['total'] + 1
        if perf['overall_status'] == 'Timeout':
            # Partial credit: keep correctness passes
            combined['overall_status'] = 'Fail'  # raw overall (we'll classify later as Partial)
        else:
            # Merge performance test results
            for name, data in perf['tests'].items():
                combined['tests'][name] = data
                if data['status'] == 'Pass':
                    combined['passed'] += 1
            combined['overall_status'] = 'Pass' if combined['passed'] == combined['total'] else 'Fail'
    else:
        # We know expected total tests overall is EXPECTED_PUBLIC_TESTS
        combined['total'] = EXPECTED_PUBLIC_TESTS
    return combined

EXPECTED_N10 = [0.0, 1.0, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 35.0, 48.0]
EXPECTED_N18 = [
    0.0, 1.0, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 35.0,
    48.0, 83.0, 131.0, 214.0, 345.0, 559.0, 904.0,
    1463.0, 2661.6666666666665
]
EXPECTED_N20 = [
    0.0, 1.0, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 35.0,
    48.0, 83.0, 131.0, 214.0, 345.0, 559.0, 904.0,
    1463.0, 2661.6666666666665, 4124.666666666666, 6786.333333333333
]

def semantic_check_sequence(module_path: str) -> dict:
    """Return snapshot validation results for n=10,18,20.

    Returns: {10:{ok:bool,detail:str}, 18:{...}, 20:{...}}
    """
    snapshot_ns = [(10, EXPECTED_N10), (18, EXPECTED_N18), (20, EXPECTED_N20)]
    results = {}
    for n_val, expected in snapshot_ns:
        code = (
            "import json, R14a;"
            f"print(json.dumps(R14a.modified_fibonacci({n_val})))"
        )
        try:
            proc = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=True,
                text=True,
                timeout=2,
                cwd=os.path.dirname(module_path)
            )
        except subprocess.TimeoutExpired:
            results[n_val] = {'ok': False, 'detail': 'timeout'}
            continue
        if proc.returncode != 0:
            results[n_val] = {'ok': False, 'detail': 'import/error'}
            continue
        import json
        try:
            seq = json.loads(proc.stdout.strip())
        except json.JSONDecodeError:
            results[n_val] = {'ok': False, 'detail': 'bad json'}
            continue
        if not isinstance(seq, list) or len(seq) != len(expected):
            results[n_val] = {'ok': False, 'detail': f'len {len(seq)} != {len(expected)}'}
            continue
        mismatch = None
        for a, b in zip(seq, expected):
            if abs(a - b) > 1e-9:
                mismatch = f'{a} != {b}'
                break
        if mismatch:
            results[n_val] = {'ok': False, 'detail': mismatch}
        else:
            results[n_val] = {'ok': True, 'detail': 'ok'}
    return results

def compute_weighted_score(test_result: dict) -> dict:
    """Compute weighted score components and total.

    correctness_tests = all non-performance tests actually executed.
    performance_test = performance phase single test.
    semantic snapshots: proportion passed of n=10,18,20.
    hygiene: no has_input, no recursion note, no print spam in source.
    """
    tests = test_result.get('tests', {})
    correctness_passed = sum(1 for n,d in tests.items() if n != PERFORMANCE_TEST_NAME and d['status']=='Pass')
    correctness_total = sum(1 for n in tests if n != PERFORMANCE_TEST_NAME)
    # Guard against division by zero
    correctness_ratio = (correctness_passed / correctness_total) if correctness_total else 0.0
    correctness_score = correctness_ratio * WEIGHT_CORRECTNESS

    perf_meta = test_result.get('performance') or {}
    perf_pass = 1 if any(d['status']=='Pass' for n,d in perf_meta.get('tests',{}).items()) else 0
    performance_score = perf_pass * WEIGHT_PERFORMANCE

    snaps = test_result.get('semantic_snapshots', {})
    snap_pass = sum(1 for v in snaps.values() if v.get('ok'))
    snap_total = len(snaps) if snaps else 1
    semantic_score = (snap_pass / snap_total) * WEIGHT_SEMANTIC

    pre_flags = test_result.get('pre_flags', {})
    # Hygiene: penalize if input() originally existed or recursion flagged
    hygiene_penalty = 0
    if pre_flags.get('had_input_sanitized'):
        hygiene_penalty += 2.5  # half of hygiene weight
    if pre_flags.get('has_recursion'):
        hygiene_penalty += 2.5
    hygiene_score = max(0.0, WEIGHT_HYGIENE - hygiene_penalty)

    total = correctness_score + performance_score + semantic_score + hygiene_score
    return {
        'correctness': correctness_score,
        'performance': performance_score,
        'semantic': semantic_score,
        'hygiene': hygiene_score,
        'total': round(total, 2)
    }

def pre_scan_submission(path: str) -> dict:
    """Very light static scan to catch patterns that break judging.

    Returns dict with flags: has_input, has_recursion.
    We only act decisively on input(); recursion just gets noted.
    """
    flags = {"has_input": False, "has_recursion": False}
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            code = f.read()
        # Detect input( only on non-comment lines
        for raw_line in code.splitlines():
            stripped = raw_line.lstrip()
            if stripped.startswith('#'):
                continue
            if 'input(' in stripped:
                flags["has_input"] = True
                break
        # Naive recursion detection: function name calling itself (excluding definition line)
        if 'def modified_fibonacci' in code and 'modified_fibonacci(' in code.split('def modified_fibonacci', 1)[-1]:
            # After definition appears again => likely recursion
            flags["has_recursion"] = True
    except OSError:
        pass
    return flags

def classify_result(raw_status: str, passed: int, total: int, pre_flags: dict) -> str:
    """Map raw test outcome + flags into contest classification."""
    if pre_flags.get('has_input'):
        return 'CollectionError'
    if raw_status == 'Timeout':
        return 'Timeout'
    if passed == EXPECTED_PUBLIC_TESTS:
        return 'Pass'
    if passed == 0 and total == EXPECTED_PUBLIC_TESTS:
        return 'Fail'
    if passed == 0 and total < EXPECTED_PUBLIC_TESTS:
        # Import / collection issue but not flagged by pre-scan
        return 'CollectionError'
    if 0 < passed < EXPECTED_PUBLIC_TESTS:
        return 'Partial'
    return 'Fail'

def sanitize_submission(src_path: str) -> tuple[str, bool]:
    """Return path to sanitized copy of submission and a flag indicating changes.

    Currently: comments out any line containing input( (crude but effective).
    Writes a temporary file beside the original with .sanitized suffix.
    """
    changed = False
    try:
        with open(src_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except OSError:
        return src_path, False

    out_lines = []
    for line in lines:
        if 'input(' in line and not line.lstrip().startswith('#'):
            out_lines.append('# SANITIZED: ' + line)
            changed = True
        else:
            out_lines.append(line)

    if not changed:
        return src_path, False

    sanitized_path = src_path + '.sanitized'
    try:
        with open(sanitized_path, 'w', encoding='utf-8') as f:
            f.writelines(out_lines)
        return sanitized_path, True
    except OSError:
        return src_path, False

def judge_all_submissions():
    if not os.path.isdir(SUBMISSIONS_DIR):  # Guard: folder missing
        print(f"Error: Dir '{SUBMISSIONS_DIR}' not found.")
        return
    
    results = {}
    competitor_files = [f for f in os.listdir(SUBMISSIONS_DIR) if f.endswith('.py')]

    if not competitor_files:  # Nothing to do
        print("No competitor .py files found.")
        return

    # Optionally keep a backup of the official solution (if present) so we can restore later.
    official_backup = None
    if os.path.exists(OFFICIAL_SOLUTION_FILENAME):  # Preserve original solution file (if any)
        official_backup = OFFICIAL_SOLUTION_FILENAME + ".backup_original"
        shutil.copy(OFFICIAL_SOLUTION_FILENAME, official_backup)

    test_file_path = os.path.join(BASE_DIR, "test_R14a.py")
    for competitor_file in competitor_files:  # Main judging loop
        print(f"Judging: {competitor_file}")
        competitor_path = os.path.join(SUBMISSIONS_DIR, competitor_file)

        try:
            # Sanitize before judging (e.g., strip input())
            sanitized_path, changed = sanitize_submission(competitor_path)
            shutil.copy(sanitized_path, OFFICIAL_SOLUTION_FILENAME)

            pre_flags = pre_scan_submission(OFFICIAL_SOLUTION_FILENAME)
            if changed:
                # After sanitization, don't treat prior input() as CollectionError
                pre_flags['had_input_sanitized'] = True
                pre_flags['has_input'] = False
            if pre_flags['has_input']:
                # Skip running tests; interactive submission not acceptable.
                test_result = {
                    'overall_status': 'Fail',
                    'duration': 0.0,
                    'tests': {},
                    'passed': 0,
                    'total': 0,
                    'stdout': '',
                    'stderr': 'Disallowed input() detected.'
                }
            else:
                # Execute split tests (correctness then performance)
                test_result = run_all_tests_split(test_file_path)

            # Normalize total test count to EXPECTED_PUBLIC_TESTS for reporting clarity
            if test_result['overall_status'] != 'Timeout':
                if test_result['total'] < EXPECTED_PUBLIC_TESTS:
                    test_result['total'] = EXPECTED_PUBLIC_TESTS

            classification = classify_result(
                test_result.get('overall_status','Fail'),
                test_result.get('passed',0),
                test_result.get('total',0),
                pre_flags
            )
            # Semantic guard: ensure sequence for n=20 matches expected reference.
            snapshots = semantic_check_sequence(OFFICIAL_SOLUTION_FILENAME)
            test_result['semantic_snapshots'] = snapshots
            # Downgrade Pass to Partial if any snapshot fails
            if classification == 'Pass' and not all(v['ok'] for v in snapshots.values()):
                classification = 'Partial'
                failures = [str(k) for k,v in snapshots.items() if not v['ok']]
                print(f"  Semantic snapshots failed at n={','.join(failures)}; downgrading to Partial.")
            # If performance timed out but correctness passed, adjust to Partial not Timeout
            perf_meta = test_result.get('performance') or {}
            if classification in ('Fail','Timeout') and perf_meta.get('overall_status') == 'Timeout' and test_result.get('passed',0) >= (EXPECTED_PUBLIC_TESTS - 1):
                classification = 'Partial'
            test_result['classification'] = classification
            test_result['pre_flags'] = pre_flags
            results[competitor_file] = test_result

            passed = test_result['passed']
            total = test_result['total']
            print(f"Status: {classification} | {passed}/{total} tests passed | Time: {test_result['duration']:.4f}s")
            if test_result.get('performance',{}).get('overall_status') == 'Timeout':
                print("  Performance test timed out (partial credit kept).")
            # Show semantic snapshot summary
            snaps = test_result.get('semantic_snapshots', {})
            if snaps:
                snap_status = ' '.join(f"n{n}:{'✓' if v['ok'] else '✗'}" for n,v in sorted(snaps.items()))
                print(f"  Snapshots: {snap_status}")

            # Compute weighted score
            score_components = compute_weighted_score(test_result)
            test_result['score'] = score_components
            print(f"  Score: {score_components['total']} (C={score_components['correctness']:.1f}, P={score_components['performance']:.1f}, S={score_components['semantic']:.1f}, H={score_components['hygiene']:.1f})")

            if pre_flags['has_recursion'] and classification in ('Fail','Partial'):
                print("  Note: recursion detected; may cause performance issues.")

            # List test names only if we actually had enumerated tests
            if test_result['tests']:
                passed_names = [n for n, d in test_result['tests'].items() if d['status'] == 'Pass']
                failed_names = [n for n, d in test_result['tests'].items() if d['status'] == 'Fail']
                if passed_names:
                    print("  Passed tests:")
                    for name in passed_names:
                        print(f"    - {name}")
                if failed_names:
                    print("  Failed tests:")
                    for name in failed_names:
                        print(f"    - {name}")
            if test_result['classification'] == 'CollectionError' and pre_flags.get('had_input_sanitized'):
                print("  (Sanitized input() lines but still classified; check for other import issues.)")
        finally:
            if os.path.exists(OFFICIAL_SOLUTION_FILENAME):
                os.remove(OFFICIAL_SOLUTION_FILENAME)

    # Restore original official solution if it existed
    if official_backup and os.path.exists(official_backup):
        # Put back the original reference solution so the repo stays clean
        shutil.copy(official_backup, OFFICIAL_SOLUTION_FILENAME)  # Restore original solution
        os.remove(official_backup)

    print("\n\n---  Final Leaderboard  ---")
    def sort_key(item):
        data = item[1]
        cls = data.get('classification','Fail')
        return (
            CLASSIFICATION_ORDER.get(cls, 99),
            -data['passed'],
            data['duration']
        )

    sorted_results = sorted(results.items(), key=sort_key)

    for i, (competitor, data) in enumerate(sorted_results, 1):
        cls = data.get('classification','?')
        print(f"{i}. {competitor:<20} | {cls:<14} | {data['passed']}/{data['total']} passed | {data['duration']:.4f}s")

    print("\n(Ordered by classification, tests passed, then speed. Classification = Pass, Partial, Fail, CollectionError, Timeout.)")

if __name__ == "__main__":
    judge_all_submissions()