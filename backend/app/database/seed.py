from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.models import Question, QuestionVersion, TestCase, User


SAMPLE_QUESTIONS = [
    {
        "title": "Sum and Difference of Two Integers",
        "difficulty": "Easy",
        "topic": "Basic I/O",
        "problem_statement": (
            "Write a C program that reads two integers A and B from standard input and "
            "prints their sum (A + B) and difference (A - B) separated by a single space."
        ),
        "input_format": "A single line containing two space-separated integers A and B.",
        "output_format": "Print two space-separated integers: A + B and A - B.",
        "constraints": "-10^6 <= A, B <= 10^6",
        "sample_input": "10 4",
        "sample_output": "14 6",
        "explanation": "10 + 4 = 14 and 10 - 4 = 6.",
        "test_cases": [
            (1, "15 7\n", "22 8\n"),
            (2, "-5 12\n", "7 -17\n"),
            (3, "0 0\n", "0 0\n"),
            (4, "1000000 -1000000\n", "0 2000000\n"),
            (5, "-42 -8\n", "-50 -34\n"),
            (6, "10 4\n", "14 6\n"),
        ],
    },
    {
        "title": "Rectangle Area and Perimeter",
        "difficulty": "Easy",
        "topic": "Arithmetic",
        "problem_statement": (
            "Given the integer length L and width W of a rectangle, compute and print "
            "its area and perimeter."
        ),
        "input_format": "Two space-separated positive integers L and W.",
        "output_format": "Two space-separated integers: Area followed by Perimeter.",
        "constraints": "1 <= L, W <= 10^4",
        "sample_input": "5 3",
        "sample_output": "15 16",
        "explanation": "Area = 5 * 3 = 15. Perimeter = 2 * (5 + 3) = 16.",
        "test_cases": [
            (1, "10 4\n", "40 28\n"),
            (2, "1 1\n", "1 4\n"),
            (3, "1000 250\n", "250000 2500\n"),
            (4, "7 9\n", "63 32\n"),
            (5, "10000 10000\n", "100000000 40000\n"),
            (6, "5 3\n", "15 16\n"),
        ],
    },
    {
        "title": "Leap Year Classifier",
        "difficulty": "Easy",
        "topic": "Conditionals",
        "problem_statement": (
            "Determine whether a given Gregorian calendar year Y is a leap year. "
            "A year is a leap year if it is divisible by 400, or divisible by 4 and not divisible by 100."
        ),
        "input_format": "A single integer Y representing the year.",
        "output_format": 'Print "LEAP" if Y is a leap year, otherwise print "COMMON".',
        "constraints": "1 <= Y <= 9999",
        "sample_input": "2024",
        "sample_output": "LEAP",
        "explanation": "2024 is divisible by 4 and not by 100, so it is a leap year.",
        "test_cases": [
            (1, "2000\n", "LEAP\n"),
            (2, "1900\n", "COMMON\n"),
            (3, "2023\n", "COMMON\n"),
            (4, "2400\n", "LEAP\n"),
            (5, "2100\n", "COMMON\n"),
            (6, "2024\n", "LEAP\n"),
        ],
    },
    {
        "title": "Sum of Digits and Digit Count",
        "difficulty": "Easy",
        "topic": "Loops",
        "problem_statement": (
            "Given a non-negative integer N, calculate the sum of its decimal digits "
            "and the total number of digits in N."
        ),
        "input_format": "A single non-negative integer N.",
        "output_format": "Print two space-separated integers: digit_sum and digit_count.",
        "constraints": "0 <= N <= 10^9",
        "sample_input": "4095",
        "sample_output": "18 4",
        "explanation": "4 + 0 + 9 + 5 = 18 and 4095 has 4 digits.",
        "test_cases": [
            (1, "0\n", "0 1\n"),
            (2, "99999\n", "45 5\n"),
            (3, "1000000000\n", "1 10\n"),
            (4, "7\n", "7 1\n"),
            (5, "123456\n", "21 6\n"),
            (6, "4095\n", "18 4\n"),
        ],
    },
    {
        "title": "Right-Aligned Star Triangle",
        "difficulty": "Medium",
        "topic": "Patterns",
        "problem_statement": (
            "Given an integer N, print a right-aligned triangle of asterisks (*) with N rows. "
            "Row i (1-indexed) contains (N - i) spaces followed by i asterisks."
        ),
        "input_format": "A single integer N.",
        "output_format": "N lines forming the right-aligned star triangle.",
        "constraints": "1 <= N <= 20",
        "sample_input": "4",
        "sample_output": "   *\n  **\n ***\n****",
        "explanation": "Row 1 has 3 spaces and 1 star, ..., Row 4 has 0 spaces and 4 stars.",
        "test_cases": [
            (1, "1\n", "*\n"),
            (2, "2\n", " *\n**\n"),
            (3, "3\n", "  *\n **\n***\n"),
            (4, "5\n", "    *\n   **\n  ***\n ****\n*****\n"),
            (5, "6\n", "     *\n    **\n   ***\n  ****\n *****\n******\n"),
            (6, "4\n", "   *\n  **\n ***\n****\n"),
        ],
    },
    {
        "title": "Second Largest Distinct Element",
        "difficulty": "Medium",
        "topic": "Arrays",
        "problem_statement": (
            "Given an array of N integers, find the second largest distinct integer in the array. "
            "If all elements are equal (no second largest distinct integer exists), print -1."
        ),
        "input_format": "First line contains integer N. Second line contains N space-separated integers.",
        "output_format": "Print a single integer: the second largest distinct value, or -1.",
        "constraints": "2 <= N <= 1000, -10^6 <= arr[i] <= 10^6",
        "sample_input": "5\n10 20 20 8 15",
        "sample_output": "15",
        "explanation": "Distinct values are 20, 15, 10, 8. The second largest is 15.",
        "test_cases": [
            (1, "4\n5 5 5 5\n", "-1\n"),
            (2, "5\n-10 -20 -3 -3 -1\n", "-3\n"),
            (3, "2\n100 50\n", "50\n"),
            (4, "6\n1 2 3 4 5 6\n", "5\n"),
            (5, "4\n-5 -5 0 -5\n", "-5\n"),
            (6, "5\n10 20 20 8 15\n", "15\n"),
        ],
    },
    {
        "title": "Case-Sensitive Palindrome Checker",
        "difficulty": "Easy",
        "topic": "Strings",
        "problem_statement": (
            "Read a single non-empty word S (no whitespace) and check whether it reads the same "
            "forwards and backwards."
        ),
        "input_format": "A single string S consisting of printable ASCII characters without spaces.",
        "output_format": 'Print "YES" if S is a palindrome, otherwise print "NO".',
        "constraints": "1 <= |S| <= 1000",
        "sample_input": "radar",
        "sample_output": "YES",
        "explanation": '"radar" reversed is "radar".',
        "test_cases": [
            (1, "a\n", "YES\n"),
            (2, "abba\n", "YES\n"),
            (3, "Arena\n", "NO\n"),
            (4, "Racecar\n", "NO\n"),
            (5, "1234321\n", "YES\n"),
            (6, "radar\n", "YES\n"),
        ],
    },
    {
        "title": "Next Prime Number",
        "difficulty": "Medium",
        "topic": "Functions",
        "problem_statement": (
            "Write a helper function `int is_prime(int x)` in C and use it to find the smallest "
            "prime number strictly greater than a given integer N."
        ),
        "input_format": "A single integer N.",
        "output_format": "Print the smallest prime integer P such that P > N.",
        "constraints": "0 <= N <= 10^5",
        "sample_input": "14",
        "sample_output": "17",
        "explanation": "15 and 16 are composite; 17 is the first prime greater than 14.",
        "test_cases": [
            (1, "0\n", "2\n"),
            (2, "2\n", "3\n"),
            (3, "19\n", "23\n"),
            (4, "97\n", "101\n"),
            (5, "99991\n", "100003\n"),
            (6, "14\n", "17\n"),
        ],
    },
]


def seed_initial_data(db: Session) -> dict:
    """Create initial demo accounts and 8 published beginner C questions if database is empty."""
    existing_users = db.query(User).count()
    if existing_users > 0:
        return {"seeded": False, "message": "Database already contains data."}

    now = datetime.now(timezone.utc)

    admin = User(
        full_name="Arena Moderator",
        username="admin",
        email="admin@carena.dev",
        password_hash=hash_password("AdminPass123!"),
        role="admin",
    )
    alice = User(
        full_name="Alice Carter",
        username="alice_c",
        email="alice@carena.dev",
        password_hash=hash_password("ArenaPass123!"),
        role="user",
    )
    bob = User(
        full_name="Bob Mercer",
        username="bob_dev",
        email="bob@carena.dev",
        password_hash=hash_password("ArenaPass123!"),
        role="user",
    )
    db.add_all([admin, alice, bob])
    db.flush()

    authors = [alice, bob]
    for idx, q_data in enumerate(SAMPLE_QUESTIONS):
        author = authors[idx % len(authors)]
        q = Question(
            author_id=author.id,
            title=q_data["title"],
            difficulty=q_data["difficulty"],
            topic=q_data["topic"],
            status="published",
            current_version=1,
            is_validated_by_author=True,
            created_at=now,
            updated_at=now,
            published_at=now,
        )
        db.add(q)
        db.flush()

        qv = QuestionVersion(
            question_id=q.id,
            version_number=1,
            title=q_data["title"],
            problem_statement=q_data["problem_statement"],
            input_format=q_data["input_format"],
            output_format=q_data["output_format"],
            constraints=q_data["constraints"],
            sample_input=q_data["sample_input"],
            sample_output=q_data["sample_output"],
            explanation=q_data["explanation"],
            difficulty=q_data["difficulty"],
            topic=q_data["topic"],
            created_at=now,
        )
        db.add(qv)
        db.flush()

        for case_num, inp, exp_out in q_data["test_cases"]:
            is_hidden = case_num <= 5
            marks = 1 if is_hidden else 0
            db.add(
                TestCase(
                    question_version_id=qv.id,
                    case_number=case_num,
                    input_data=inp,
                    expected_output=exp_out,
                    is_hidden=is_hidden,
                    marks=marks,
                )
            )

    db.commit()
    return {
        "seeded": True,
        "users_created": 3,
        "questions_created": len(SAMPLE_QUESTIONS),
    }
