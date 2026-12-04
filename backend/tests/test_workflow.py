import os
from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password
from app.database.seed import seed_initial_data
from app.database.session import Base, get_db
from app.models.models import User
from main import app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    db_file = tmp_path_factory.mktemp("db") / "test_carena.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_initial_data(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_complete_c_arena_workflow(client: TestClient):
    # 1. Register two different users
    r1 = client.post(
        "/api/auth/register",
        json={
            "full_name": "Contributor One",
            "username": "contrib_one",
            "email": "contrib1@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert r1.status_code == 201, r1.text

    r2 = client.post(
        "/api/auth/register",
        json={
            "full_name": "Contestant Two",
            "username": "contestant_two",
            "email": "contestant2@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert r2.status_code == 201, r2.text

    # Duplicate username/email rejected
    r_dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Dup",
            "username": "contrib_one",
            "email": "other@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
        },
    )
    assert r_dup.status_code == 409

    # 2. Log in with both accounts + admin
    login1 = client.post(
        "/api/auth/login",
        json={"username_or_email": "contrib_one", "password": "Password123!"},
    )
    assert login1.status_code == 200
    tok1 = login1.json()["access_token"]

    login2 = client.post(
        "/api/auth/login",
        json={"username_or_email": "contestant2@example.com", "password": "Password123!"},
    )
    assert login2.status_code == 200
    tok2 = login2.json()["access_token"]

    login_admin = client.post(
        "/api/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"},
    )
    assert login_admin.status_code == 200
    tok_admin = login_admin.json()["access_token"]

    # 3 & 4. Reject incomplete question (< 6 test cases)
    bad_q = {
        "title": "Incomplete Problem",
        "problem_statement": "Print double of N.",
        "input_format": "Integer N",
        "output_format": "2*N",
        "constraints": "1 <= N <= 100",
        "sample_input": "5",
        "sample_output": "10",
        "explanation": "5*2=10",
        "difficulty": "Easy",
        "topic": "Arithmetic",
        "test_cases": [
            {"case_number": 1, "input_data": "5\n", "expected_output": "10\n"}
        ],
    }
    assert client.post("/api/questions", json=bad_q, headers=_auth_headers(tok1)).status_code == 422

    # Upload valid question with 6 test cases (TC1-5 hidden 1 mark, TC6 visible 0 marks)
    good_q = {
        "title": "Cube of an Integer",
        "problem_statement": "Given an integer N, print N * N * N.",
        "input_format": "A single integer N.",
        "output_format": "Print N cubed.",
        "constraints": "-100 <= N <= 100",
        "sample_input": "3",
        "sample_output": "27",
        "explanation": "3 * 3 * 3 = 27.",
        "difficulty": "Easy",
        "topic": "Arithmetic",
        "test_cases": [
            {"case_number": 1, "input_data": "2\n", "expected_output": "8\n"},
            {"case_number": 2, "input_data": "-3\n", "expected_output": "-27\n"},
            {"case_number": 3, "input_data": "0\n", "expected_output": "0\n"},
            {"case_number": 4, "input_data": "10\n", "expected_output": "1000\n"},
            {"case_number": 5, "input_data": "-10\n", "expected_output": "-1000\n"},
            {"case_number": 6, "input_data": "3\n", "expected_output": "27\n"},
        ],
    }
    q_res = client.post("/api/questions", json=good_q, headers=_auth_headers(tok1))
    assert q_res.status_code == 201, q_res.text
    q_data = q_res.json()
    q_id = q_data["id"]
    assert q_data["status"] == "draft"
    assert len(q_data["test_cases"]) == 6
    assert all(tc["is_hidden"] and tc["marks"] == 1 for tc in q_data["test_cases"][:5])
    assert (not q_data["test_cases"][5]["is_hidden"]) and q_data["test_cases"][5]["marks"] == 0

    # Cannot publish before validating reference solution
    pub_early = client.post(f"/api/questions/{q_id}/publish", headers=_auth_headers(tok1))
    assert pub_early.status_code == 400

    # 5. Validate reference solution
    ref_code = '#include <stdio.h>\nint main(){int n;scanf("%d",&n);printf("%d\\n",n*n*n);return 0;}'
    val_res = client.post(
        f"/api/questions/{q_id}/validate",
        json={"source_code": ref_code},
        headers=_auth_headers(tok1),
    )
    assert val_res.status_code == 200, val_res.text
    assert val_res.json()["status"] == "Accepted"
    assert val_res.json()["score"] == 5
    assert val_res.json()["tc6_passed"] is True

    # Submit for moderation
    pub_res = client.post(f"/api/questions/{q_id}/publish", headers=_auth_headers(tok1))
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "pending"

    # 6. Ordinary user CANNOT approve their own question
    self_approve = client.post(f"/api/admin/questions/{q_id}/approve", headers=_auth_headers(tok1))
    assert self_approve.status_code == 403

    # Admin approves question
    admin_approve = client.post(f"/api/admin/questions/{q_id}/approve", headers=_auth_headers(tok_admin))
    assert admin_approve.status_code == 200
    assert admin_approve.json()["status"] == "published"

    # 7 & 8. Second user opens question pool & checks privacy of hidden test cases
    pool_res = client.get("/api/questions", headers=_auth_headers(tok2))
    assert pool_res.status_code == 200
    pool_ids = [q["id"] for q in pool_res.json()]
    assert q_id in pool_ids

    q_pub = client.get(f"/api/questions/{q_id}", headers=_auth_headers(tok2))
    assert q_pub.status_code == 200
    q_pub_json = q_pub.json()
    for tc_meta in q_pub_json["test_cases_meta"]:
        if tc_meta["case_number"] <= 5:
            assert tc_meta["is_hidden"] is True
            assert tc_meta["marks"] == 1
            assert tc_meta["input_data"] is None
            assert tc_meta["expected_output"] is None
        else:
            assert tc_meta["is_hidden"] is False
            assert tc_meta["marks"] == 0
            assert tc_meta["input_data"] == "3\n"
            assert tc_meta["expected_output"] == "27\n"

    # 14. Verify TC6 awards ZERO marks even if TC6 passes and TC1-5 fail!
    only_tc6_code = '#include <stdio.h>\nint main(){int n;scanf("%d",&n);if(n==3) printf("27\\n"); else printf("999999\\n"); return 0;}'
    tc6_only_res = client.post(
        "/api/submissions/submit",
        json={"question_id": q_id, "source_code": only_tc6_code},
        headers=_auth_headers(tok2),
    )
    assert tc6_only_res.status_code == 201, tc6_only_res.text
    tc6_json = tc6_only_res.json()
    assert tc6_json["tc6_passed"] is True
    assert tc6_json["score"] == 0
    assert tc6_json["passed_scored_count"] == 0
    assert tc6_json["failed_scored_count"] == 5
    # Hidden test cases must NEVER leak in submission responses
    for c in tc6_json["cases"]:
        if c["case_number"] <= 5:
            assert c["input_data"] is None
            assert c["expected_output"] is None
            assert c["actual_output"] is None

    # Test Compilation Error, Runtime Error, and Time Limit Exceeded
    ce_res = client.post(
        "/api/submissions/run",
        json={"question_id": q_id, "source_code": "int main() { broken_syntax }"},
        headers=_auth_headers(tok2),
    )
    assert ce_res.status_code == 200
    assert ce_res.json()["status"] == "Compilation Error"
    assert ce_res.json()["score"] == 0

    re_res = client.post(
        "/api/submissions/run",
        json={"question_id": q_id, "source_code": "#include <stdio.h>\nint main(){return 1;}"},
        headers=_auth_headers(tok2),
    )
    assert re_res.status_code == 200
    assert re_res.json()["status"] == "Runtime Error"

    tle_res = client.post(
        "/api/submissions/run",
        json={"question_id": q_id, "source_code": "#include <stdio.h>\nint main(){while(1){}return 0;}"},
        headers=_auth_headers(tok2),
    )
    assert tle_res.status_code == 200
    assert tle_res.json()["status"] == "Time Limit Exceeded"
    assert tle_res.json()["score"] == 0

    # 9 & 10. Start randomized test (selects 5 unique published questions)
    start_res = client.post("/api/tests/start", headers=_auth_headers(tok2))
    assert start_res.status_code == 201, start_res.text
    test_data = start_res.json()
    test_id = test_data["id"]
    assert len(test_data["questions"]) == 5
    assert test_data["max_score"] == 25
    q_ids_in_test = [item["question_id"] for item in test_data["questions"]]
    assert len(set(q_ids_in_test)) == 5

    # 11, 12, 13. Submit valid C solutions for known sample questions in the test
    SAMPLE_SOLUTIONS = {
        "Sum and Difference of Two Integers": '#include <stdio.h>\nint main(){int a,b;scanf("%d %d",&a,&b);printf("%d %d\\n",a+b,a-b);return 0;}',
        "Rectangle Area and Perimeter": '#include <stdio.h>\nint main(){long long l,w;scanf("%lld %lld",&l,&w);printf("%lld %lld\\n",l*w,2*(l+w));return 0;}',
        "Leap Year Classifier": '#include <stdio.h>\nint main(){int y;scanf("%d",&y);if(y%400==0||(y%4==0&&y%100!=0))printf("LEAP\\n");else printf("COMMON\\n");return 0;}',
        "Sum of Digits and Digit Count": '#include <stdio.h>\nint main(){long long n;scanf("%lld",&n);if(n==0){printf("0 1\\n");return 0;}long long s=0;int c=0;while(n>0){s+=n%10;c++;n/=10;}printf("%lld %d\\n",s,c);return 0;}',
        "Right-Aligned Star Triangle": '#include <stdio.h>\nint main(){int n;scanf("%d",&n);for(int i=1;i<=n;i++){for(int s=0;s<n-i;s++)putchar(\' \');for(int k=0;k<i;k++)putchar(\'*\');putchar(\'\\n\');}return 0;}',
        "Second Largest Distinct Element": '#include <stdio.h>\nint main(){int n;scanf("%d",&n);int f=-2000000000,s=-2000000000,hf=0,hs=0;for(int i=0;i<n;i++){int x;scanf("%d",&x);if(!hf||x>f){if(hf&&x!=f){s=f;hs=1;}f=x;hf=1;}else if(x!=f&&(!hs||x>s)){s=x;hs=1;}}printf("%d\\n",hs?s:-1);return 0;}',
        "Case-Sensitive Palindrome Checker": '#include <stdio.h>\n#include <string.h>\nint main(){char s[1005];scanf("%1000s",s);int l=0,r=strlen(s)-1,ok=1;while(l<r){if(s[l++]!=s[r--]){ok=0;break;}}printf("%s\\n",ok?"YES":"NO");return 0;}',
        "Next Prime Number": '#include <stdio.h>\nint is_prime(int x){if(x<2)return 0;for(int d=2;(long long)d*d<=x;d++)if(x%d==0)return 0;return 1;}\nint main(){int n;scanf("%d",&n);int p=n+1;while(!is_prime(p))p++;printf("%d\\n",p);return 0;}',
        "Cube of an Integer": ref_code,
    }

    expected_total = 0
    for item in test_data["questions"]:
        title = item["question"]["title"]
        sol = SAMPLE_SOLUTIONS[title]
        sub_r = client.post(
            "/api/submissions/submit",
            json={
                "question_id": item["question_id"],
                "source_code": sol,
                "test_session_id": test_id,
            },
            headers=_auth_headers(tok2),
        )
        assert sub_r.status_code == 201, f"{title}: {sub_r.text}"
        sj = sub_r.json()
        assert sj["status"] == "Accepted", f"{title}: {sj}"
        assert sj["score"] == 5
        assert sj["tc6_passed"] is True
        expected_total += 5

    # Submit duplicate edit on Q1 to ensure no double counting in test score
    first_item = test_data["questions"][0]
    client.post(
        "/api/submissions/submit",
        json={
            "question_id": first_item["question_id"],
            "source_code": SAMPLE_SOLUTIONS[first_item["question"]["title"]],
            "test_session_id": test_id,
        },
        headers=_auth_headers(tok2),
    )

    # 16. Submit final test and verify results
    fin_res = client.post(f"/api/tests/{test_id}/submit", headers=_auth_headers(tok2))
    assert fin_res.status_code == 200
    fin_json = fin_res.json()
    assert fin_json["total_score"] == expected_total == 25
    assert fin_json["percentage"] == 100.0
    assert fin_json["status"] == "completed"
    assert fin_json["total_passed_scored"] == 25
    assert fin_json["total_failed_scored"] == 0

    # 17. Test history and leaderboard
    hist_res = client.get("/api/tests/history", headers=_auth_headers(tok2))
    assert hist_res.status_code == 200
    assert len(hist_res.json()) == 1
    assert hist_res.json()[0]["total_score"] == 25

    lb_res = client.get("/api/leaderboard", headers=_auth_headers(tok2))
    assert lb_res.status_code == 200
    entry = next(e for e in lb_res.json() if e["username"] == "contestant_two")
    assert entry["total_marks_earned"] == 25
    assert entry["tests_attempted"] == 1
    assert entry["average_score"] == 25.0

    # Logout revokes current token
    out_res = client.post("/api/auth/logout", headers=_auth_headers(tok2))
    assert out_res.status_code == 200
    after_out = client.get("/api/auth/me", headers=_auth_headers(tok2))
    assert after_out.status_code == 401


def test_all_seeded_sample_questions_and_versioning_and_reports(client: TestClient):
    login_alice = client.post(
        "/api/auth/login",
        json={"username_or_email": "alice_c", "password": "ArenaPass123!"},
    )
    assert login_alice.status_code == 200
    tok_alice = login_alice.json()["access_token"]

    login_admin = client.post(
        "/api/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"},
    )
    assert login_admin.status_code == 200
    tok_admin = login_admin.json()["access_token"]

    # Verify all 8 seeded sample questions compile and pass 5/5 + TC6
    SAMPLE_SOLUTIONS = {
        "Sum and Difference of Two Integers": '#include <stdio.h>\nint main(){int a,b;scanf("%d %d",&a,&b);printf("%d %d\\n",a+b,a-b);return 0;}',
        "Rectangle Area and Perimeter": '#include <stdio.h>\nint main(){long long l,w;scanf("%lld %lld",&l,&w);printf("%lld %lld\\n",l*w,2*(l+w));return 0;}',
        "Leap Year Classifier": '#include <stdio.h>\nint main(){int y;scanf("%d",&y);if(y%400==0||(y%4==0&&y%100!=0))printf("LEAP\\n");else printf("COMMON\\n");return 0;}',
        "Sum of Digits and Digit Count": '#include <stdio.h>\nint main(){long long n;scanf("%lld",&n);if(n==0){printf("0 1\\n");return 0;}long long s=0;int c=0;while(n>0){s+=n%10;c++;n/=10;}printf("%lld %d\\n",s,c);return 0;}',
        "Right-Aligned Star Triangle": '#include <stdio.h>\nint main(){int n;scanf("%d",&n);for(int i=1;i<=n;i++){for(int s=0;s<n-i;s++)putchar(\' \');for(int k=0;k<i;k++)putchar(\'*\');putchar(\'\\n\');}return 0;}',
        "Second Largest Distinct Element": '#include <stdio.h>\nint main(){int n;scanf("%d",&n);int f=-2000000000,s=-2000000000,hf=0,hs=0;for(int i=0;i<n;i++){int x;scanf("%d",&x);if(!hf||x>f){if(hf&&x!=f){s=f;hs=1;}f=x;hf=1;}else if(x!=f&&(!hs||x>s)){s=x;hs=1;}}printf("%d\\n",hs?s:-1);return 0;}',
        "Case-Sensitive Palindrome Checker": '#include <stdio.h>\n#include <string.h>\nint main(){char s[1005];scanf("%1000s",s);int l=0,r=strlen(s)-1,ok=1;while(l<r){if(s[l++]!=s[r--]){ok=0;break;}}printf("%s\\n",ok?"YES":"NO");return 0;}',
        "Next Prime Number": '#include <stdio.h>\nint is_prime(int x){if(x<2)return 0;for(int d=2;(long long)d*d<=x;d++)if(x%d==0)return 0;return 1;}\nint main(){int n;scanf("%d",&n);int p=n+1;while(!is_prime(p))p++;printf("%d\\n",p);return 0;}',
    }

    pool = client.get("/api/questions", headers=_auth_headers(tok_alice)).json()
    for title, sol in SAMPLE_SOLUTIONS.items():
        q = next(item for item in pool if item["title"] == title)
        res = client.post(
            "/api/submissions/run",
            json={"question_id": q["id"], "source_code": sol},
            headers=_auth_headers(tok_alice),
        )
        assert res.status_code == 200, f"{title}: {res.text}"
        data = res.json()
        assert data["status"] == "Accepted", f"{title}: {data}"
        assert data["score"] == 5
        assert data["tc6_passed"] is True

    # Test versioning: editing a question that has submissions creates v2 without altering historical submission
    cube_q = next(item for item in pool if item["title"] == "Cube of an Integer")
    edit_payload = {
        "title": "Cube of an Integer v2",
        "problem_statement": "Given an integer N, compute N*N*N (v2).",
        "input_format": "Integer N",
        "output_format": "N^3",
        "constraints": "-100 <= N <= 100",
        "sample_input": "2",
        "sample_output": "8",
        "explanation": "2^3 = 8",
        "difficulty": "Easy",
        "topic": "Arithmetic",
        "test_cases": [
            {"case_number": 1, "input_data": "1\n", "expected_output": "1\n"},
            {"case_number": 2, "input_data": "2\n", "expected_output": "8\n"},
            {"case_number": 3, "input_data": "3\n", "expected_output": "27\n"},
            {"case_number": 4, "input_data": "4\n", "expected_output": "64\n"},
            {"case_number": 5, "input_data": "5\n", "expected_output": "125\n"},
            {"case_number": 6, "input_data": "2\n", "expected_output": "8\n"},
        ],
    }
    # Author is contrib_one
    login1 = client.post(
        "/api/auth/login",
        json={"username_or_email": "contrib_one", "password": "Password123!"},
    )
    tok1 = login1.json()["access_token"]
    upd = client.put(
        f"/api/questions/{cube_q['id']}",
        json=edit_payload,
        headers=_auth_headers(tok1),
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["version_number"] == 2

    # Admin reject and report flow
    rej = client.post(
        f"/api/admin/questions/{cube_q['id']}/reject",
        json={"reason": "Needs stronger edge case constraints."},
        headers=_auth_headers(tok_admin),
    )
    assert rej.status_code == 200
    assert rej.json()["status"] == "rejected"

    # Report a published question
    sample_q = next(item for item in pool if item["title"] == "Leap Year Classifier")
    rep = client.post(
        f"/api/questions/{sample_q['id']}/report",
        json={"reason": "Unclear wording", "details": "Test report"},
        headers=_auth_headers(tok_alice),
    )
    assert rep.status_code == 201
    reports = client.get("/api/admin/reports", headers=_auth_headers(tok_admin)).json()
    assert any(r["id"] == rep.json()["id"] for r in reports)
    res_rep = client.post(
        f"/api/admin/reports/{rep.json()['id']}/resolve",
        json={"action": "dismiss"},
        headers=_auth_headers(tok_admin),
    )
    assert res_rep.status_code == 200
    assert res_rep.json()["status"] == "dismissed"


def test_change_password_flow(client: TestClient):
    # Register a fresh user for password change verification
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Password Tester",
            "username": "pw_tester",
            "email": "pwtester@example.com",
            "password": "OldPassword123!",
            "confirm_password": "OldPassword123!",
        },
    )
    assert reg.status_code == 201
    tok = reg.json()["access_token"]

    # Wrong current password fails
    bad = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "WrongPassword!",
            "new_password": "NewPassword456!",
            "confirm_new_password": "NewPassword456!",
        },
        headers=_auth_headers(tok),
    )
    assert bad.status_code == 400

    # Valid password change succeeds
    ok = client.post(
        "/api/auth/change-password",
        json={
            "current_password": "OldPassword123!",
            "new_password": "NewPassword456!",
            "confirm_new_password": "NewPassword456!",
        },
        headers=_auth_headers(tok),
    )
    assert ok.status_code == 200

    # Old password no longer works; new password works
    old_login = client.post(
        "/api/auth/login",
        json={"username_or_email": "pw_tester", "password": "OldPassword123!"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={"username_or_email": "pw_tester", "password": "NewPassword456!"},
    )
    assert new_login.status_code == 200

