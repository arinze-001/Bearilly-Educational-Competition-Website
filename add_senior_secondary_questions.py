
from django.db import transaction

from apps.competition.models import CompetitionCategory
from apps.examinations.models import Question, AnswerOption


CATEGORY_ID = 4
EXPECTED_EXISTING = 5
TARGET_TOTAL = 40

QUESTIONS = [
    {
        "topic": "Algebra",
        "difficulty": "MEDIUM",
        "question": "Solve 2x - 9 = 15. Find x.",
        "options": ["10", "11", "12", "13"],
        "correct": "C",
        "explanation": "Add 9 to both sides to get 2x = 24. Divide by 2 to obtain x = 12.",
    },
    {
        "topic": "Algebra",
        "difficulty": "MEDIUM",
        "question": "Expand (x + 3)(x + 5).",
        "options": ["x² + 8x + 15", "x² + 15x + 8", "x² + 2x + 15", "x² + 8x - 15"],
        "correct": "A",
        "explanation": "Multiply each term: x² + 5x + 3x + 15 = x² + 8x + 15.",
    },
    {
        "topic": "Algebra",
        "difficulty": "MEDIUM",
        "question": "If 5x = 3x + 18, find x.",
        "options": ["6", "7", "8", "9"],
        "correct": "D",
        "explanation": "Subtract 3x from both sides: 2x = 18, so x = 9.",
    },
    {
        "topic": "Algebra",
        "difficulty": "HARD",
        "question": "What are the roots of x² - 9x + 20 = 0?",
        "options": ["2 and 10", "4 and 5", "-4 and -5", "1 and 20"],
        "correct": "B",
        "explanation": "Factorise as (x - 4)(x - 5) = 0. The roots are 4 and 5.",
    },
    {
        "topic": "Algebra",
        "difficulty": "MEDIUM",
        "question": "Simplify (3a²b)(2ab³).",
        "options": ["5a³b⁴", "6a²b³", "6a³b⁴", "6a³b³"],
        "correct": "C",
        "explanation": "Multiply coefficients and add powers of like bases: 3 × 2 = 6, a² × a = a³, and b × b³ = b⁴.",
    },
    {
        "topic": "Algebra",
        "difficulty": "MEDIUM",
        "question": "Make y the subject of the formula 3x + 2y = 14.",
        "options": ["y = 7 - 3x", "y = 7 - 1.5x", "y = 14 - 3x", "y = 7 + 1.5x"],
        "correct": "B",
        "explanation": "2y = 14 - 3x. Divide through by 2 to get y = 7 - 1.5x.",
    },
    {
        "topic": "Algebra",
        "difficulty": "HARD",
        "question": "If x + 1/x = 5, find x² + 1/x².",
        "options": ["20", "21", "23", "25"],
        "correct": "C",
        "explanation": "Square the given expression: x² + 2 + 1/x² = 25. Therefore the required value is 23.",
    },
    {
        "topic": "Geometry",
        "difficulty": "EASY",
        "question": "Find the area of a triangle with base 12 cm and height 7 cm.",
        "options": ["42 cm²", "48 cm²", "84 cm²", "19 cm²"],
        "correct": "A",
        "explanation": "Area = 1/2 × base × height = 1/2 × 12 × 7 = 42 cm².",
    },
    {
        "topic": "Geometry",
        "difficulty": "MEDIUM",
        "question": "Find the circumference of a circle with radius 7 cm. Use π = 22/7.",
        "options": ["22 cm", "44 cm", "154 cm", "49 cm"],
        "correct": "B",
        "explanation": "Circumference = 2πr = 2 × 22/7 × 7 = 44 cm.",
    },
    {
        "topic": "Geometry",
        "difficulty": "MEDIUM",
        "question": "Find the volume of a cuboid measuring 5 cm by 4 cm by 3 cm.",
        "options": ["12 cm³", "20 cm³", "47 cm³", "60 cm³"],
        "correct": "D",
        "explanation": "Volume = length × width × height = 5 × 4 × 3 = 60 cm³.",
    },
    {
        "topic": "Geometry",
        "difficulty": "MEDIUM",
        "question": "The interior angles of a triangle are 2x, 3x and 4x. Find x.",
        "options": ["10°", "15°", "20°", "30°"],
        "correct": "C",
        "explanation": "Angles in a triangle sum to 180°. Thus 9x = 180°, giving x = 20°.",
    },
    {
        "topic": "Geometry",
        "difficulty": "HARD",
        "question": "Find the length of the diagonal of a rectangle with sides 9 cm and 12 cm.",
        "options": ["13 cm", "14 cm", "15 cm", "21 cm"],
        "correct": "C",
        "explanation": "By Pythagoras, diagonal² = 9² + 12² = 225. The diagonal is 15 cm.",
    },
    {
        "topic": "Trigonometry",
        "difficulty": "EASY",
        "question": "What is the value of sin 30°?",
        "options": ["1", "√3/2", "1/2", "0"],
        "correct": "C",
        "explanation": "The standard trigonometric value of sin 30° is 1/2.",
    },
    {
        "topic": "Trigonometry",
        "difficulty": "EASY",
        "question": "What is the value of cos 60°?",
        "options": ["1/2", "√3/2", "1", "0"],
        "correct": "A",
        "explanation": "The standard trigonometric value of cos 60° is 1/2.",
    },
    {
        "topic": "Trigonometry",
        "difficulty": "MEDIUM",
        "question": "In a right-angled triangle, the opposite side is 3 cm and the hypotenuse is 5 cm. Find sin θ.",
        "options": ["3/5", "4/5", "3/4", "5/3"],
        "correct": "A",
        "explanation": "Sine is opposite divided by hypotenuse, so sin θ = 3/5.",
    },
    {
        "topic": "Trigonometry",
        "difficulty": "MEDIUM",
        "question": "If tan θ = 1 and θ is an acute angle, find θ.",
        "options": ["30°", "45°", "60°", "90°"],
        "correct": "B",
        "explanation": "tan 45° = 1, and 45° is acute.",
    },
    {
        "topic": "Calculus",
        "difficulty": "MEDIUM",
        "question": "Differentiate y = x³ with respect to x.",
        "options": ["x²", "2x", "3x²", "3x"],
        "correct": "C",
        "explanation": "Using the power rule, d(xⁿ)/dx = nxⁿ⁻¹. Therefore the derivative is 3x².",
    },
    {
        "topic": "Calculus",
        "difficulty": "MEDIUM",
        "question": "Differentiate y = 5x² + 4x - 7.",
        "options": ["10x + 4", "5x + 4", "10x - 7", "10x² + 4"],
        "correct": "A",
        "explanation": "Differentiate each term: 10x + 4 - 0 = 10x + 4.",
    },
    {
        "topic": "Calculus",
        "difficulty": "MEDIUM",
        "question": "Evaluate the integral of 6x with respect to x.",
        "options": ["6x² + C", "3x² + C", "6 + C", "3x + C"],
        "correct": "B",
        "explanation": "Increase the power by one and divide by the new power: ∫6x dx = 3x² + C.",
    },
    {
        "topic": "Calculus",
        "difficulty": "HARD",
        "question": "Find the gradient of y = x² + 3x at x = 2.",
        "options": ["5", "6", "7", "8"],
        "correct": "C",
        "explanation": "The derivative is 2x + 3. At x = 2, the gradient is 4 + 3 = 7.",
    },
    {
        "topic": "Calculus",
        "difficulty": "MEDIUM",
        "question": "Evaluate the definite integral of 2x from x = 0 to x = 3.",
        "options": ["3", "6", "9", "12"],
        "correct": "C",
        "explanation": "The antiderivative is x². Evaluate 3² - 0² = 9.",
    },
    {
        "topic": "Probability",
        "difficulty": "EASY",
        "question": "A fair coin is tossed once. What is the probability of obtaining a head?",
        "options": ["0", "1/4", "1/2", "1"],
        "correct": "C",
        "explanation": "There are two equally likely outcomes and one is a head, so the probability is 1/2.",
    },
    {
        "topic": "Probability",
        "difficulty": "MEDIUM",
        "question": "A fair die is rolled once. What is the probability of obtaining an even number?",
        "options": ["1/6", "1/3", "1/2", "2/3"],
        "correct": "C",
        "explanation": "The even outcomes are 2, 4 and 6. Thus the probability is 3/6 = 1/2.",
    },
    {
        "topic": "Probability",
        "difficulty": "MEDIUM",
        "question": "A bag contains 3 red and 2 blue balls. One ball is selected at random. Find the probability that it is blue.",
        "options": ["2/5", "3/5", "1/2", "1/5"],
        "correct": "A",
        "explanation": "There are 2 blue balls out of 5 total balls, so the probability is 2/5.",
    },
    {
        "topic": "Statistics",
        "difficulty": "EASY",
        "question": "Find the mean of 4, 6, 8, 10 and 12.",
        "options": ["6", "7", "8", "9"],
        "correct": "C",
        "explanation": "Mean = (4 + 6 + 8 + 10 + 12)/5 = 40/5 = 8.",
    },
    {
        "topic": "Statistics",
        "difficulty": "MEDIUM",
        "question": "Find the median of 3, 7, 2, 9 and 5.",
        "options": ["3", "5", "7", "9"],
        "correct": "B",
        "explanation": "Arrange the values as 2, 3, 5, 7, 9. The middle value is 5.",
    },
    {
        "topic": "Statistics",
        "difficulty": "MEDIUM",
        "question": "Find the mode of 2, 3, 3, 4, 5, 3 and 6.",
        "options": ["2", "3", "4", "6"],
        "correct": "B",
        "explanation": "The mode is the value occurring most frequently. The number 3 occurs three times.",
    },
    {
        "topic": "Sequences",
        "difficulty": "EASY",
        "question": "Find the next term in the sequence 3, 7, 11, 15, ...",
        "options": ["17", "18", "19", "20"],
        "correct": "C",
        "explanation": "The common difference is 4. The next term is 15 + 4 = 19.",
    },
    {
        "topic": "Sequences",
        "difficulty": "MEDIUM",
        "question": "Find the 10th term of the arithmetic sequence 2, 5, 8, 11, ...",
        "options": ["26", "27", "29", "32"],
        "correct": "C",
        "explanation": "The nth term is a + (n - 1)d. Thus T10 = 2 + 9 × 3 = 29.",
    },
    {
        "topic": "Sequences",
        "difficulty": "MEDIUM",
        "question": "Find the sum of the first 5 terms of the sequence 2, 4, 6, 8, ...",
        "options": ["20", "25", "30", "35"],
        "correct": "C",
        "explanation": "The first five terms are 2, 4, 6, 8 and 10. Their sum is 30.",
    },
    {
        "topic": "Sequences",
        "difficulty": "MEDIUM",
        "question": "Find the next term in the geometric sequence 3, 6, 12, 24, ...",
        "options": ["36", "42", "48", "54"],
        "correct": "C",
        "explanation": "Each term is multiplied by 2. The next term is 24 × 2 = 48.",
    },
    {
        "topic": "Coordinate Geometry",
        "difficulty": "EASY",
        "question": "Find the gradient of the line joining (1, 2) and (3, 6).",
        "options": ["1", "2", "3", "4"],
        "correct": "B",
        "explanation": "Gradient = (6 - 2)/(3 - 1) = 4/2 = 2.",
    },
    {
        "topic": "Coordinate Geometry",
        "difficulty": "MEDIUM",
        "question": "Find the midpoint of the line segment joining (2, 4) and (6, 8).",
        "options": ["(3, 5)", "(4, 6)", "(5, 6)", "(8, 12)"],
        "correct": "B",
        "explanation": "Midpoint = ((2 + 6)/2, (4 + 8)/2) = (4, 6).",
    },
    {
        "topic": "Functions",
        "difficulty": "MEDIUM",
        "question": "If f(x) = 2x² - 1, find f(3).",
        "options": ["15", "16", "17", "18"],
        "correct": "C",
        "explanation": "Substitute x = 3: f(3) = 2(9) - 1 = 17.",
    },
    {
        "topic": "Functions",
        "difficulty": "HARD",
        "question": "If f(x) = 3x + 2 and g(x) = x - 4, find f(g(5)).",
        "options": ["3", "5", "7", "11"],
        "correct": "B",
        "explanation": "First g(5) = 1. Then f(1) = 3(1) + 2 = 5.",
    },
]


def validate_question_data():
    if len(QUESTIONS) != TARGET_TOTAL - EXPECTED_EXISTING:
        raise ValueError(
            "The new question list must contain exactly 35 questions."
        )

    valid_difficulties = {
        Question.Difficulty.EASY,
        Question.Difficulty.MEDIUM,
        Question.Difficulty.HARD,
    }

    for index, item in enumerate(QUESTIONS, start=1):
        if len(item["options"]) != 4:
            raise ValueError(
                f"Question {index} must have exactly four options."
            )

        if item["correct"] not in ("A", "B", "C", "D"):
            raise ValueError(
                f"Question {index} has an invalid correct answer."
            )

        if len(set(item["options"])) != 4:
            raise ValueError(
                f"Question {index} contains duplicate options."
            )

        if item["difficulty"] not in valid_difficulties:
            raise ValueError(
                f"Question {index} has an invalid difficulty."
            )

        if not item["question"].strip():
            raise ValueError(
                f"Question {index} has missing question text."
            )

        if not item["explanation"].strip():
            raise ValueError(
                f"Question {index} has missing explanation."
            )


def main():
    validate_question_data()

    with transaction.atomic():

        category = CompetitionCategory.objects.select_for_update().get(
            pk=CATEGORY_ID,
            level=CompetitionCategory.Level.SENIOR_SECONDARY,
        )

        existing_count = Question.objects.filter(
            category=category
        ).count()

        if existing_count != EXPECTED_EXISTING:
            raise ValueError(
                f"Expected exactly 5 existing questions, "
                f"but found {existing_count}. "
                "No questions were added."
            )

        created_questions = []

        for item in QUESTIONS:

            question = Question.objects.create(
                category=category,
                question_text=item["question"],
                explanation=item["explanation"],
                difficulty=item["difficulty"],
                marks=1,
                is_active=True,
            )

            AnswerOption.objects.bulk_create([
                AnswerOption(
                    question=question,
                    option_label=label,
                    option_text=option_text,
                    is_correct=(label == item["correct"]),
                )
                for label, option_text in zip(
                    ("A", "B", "C", "D"),
                    item["options"],
                )
            ])

            created_questions.append(question)

        final_count = Question.objects.filter(
            category=category
        ).count()

        active_count = Question.objects.filter(
            category=category,
            is_active=True,
        ).count()

        if final_count != TARGET_TOTAL:
            raise ValueError(
                f"Unexpected final question count: {final_count}"
            )

        if active_count != TARGET_TOTAL:
            raise ValueError(
                f"Unexpected active question count: {active_count}"
            )

        for question in created_questions:

            options = list(question.options.all())

            if len(options) != 4:
                raise ValueError(
                    f"Question {question.pk} does not have four options."
                )

            correct_count = sum(
                option.is_correct for option in options
            )

            if correct_count != 1:
                raise ValueError(
                    f"Question {question.pk} does not have exactly "
                    "one correct answer."
                )

    print("\nSUCCESS: 35 new questions added.")
    print("CATEGORY:", category)
    print("NEW QUESTIONS:", len(created_questions))
    print("TOTAL QUESTIONS:", final_count)
    print("ACTIVE QUESTIONS:", active_count)
    print("TOTAL EXAMINATION MARKS:", 40)


main()
